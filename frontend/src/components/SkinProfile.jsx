
import { useEffect, useState } from "react";
import { supabase } from "../../lib/supabase";
import {
  ArrowLeft,
  UserRound,
  Droplets,
  Heart,
  ShieldCheck,
  Sparkles,
  Check,
  Leaf,
} from "lucide-react";

const skinTypes = [
  { name: "Oily", description: "Shiny skin and excess oil", icon: "💧" },
  { name: "Dry", description: "Tightness and dry patches", icon: "🌿" },
  { name: "Combination", description: "Oily and dry areas", icon: "✨" },
  { name: "Normal", description: "Balanced skin", icon: "🌸" },
  { name: "Sensitive", description: "Easily irritated skin", icon: "🌼" },
  { name: "Not sure", description: "Help me understand my skin", icon: "🤍" },
];

const skinConcerns = [
  "Acne",
  "Dryness",
  "Oiliness",
  "Pigmentation",
  "Redness",
  "Dark spots",
  "Uneven skin tone",
  "Fine lines",
  "Skin barrier",
  "Sensitivity",
];

function SkinProfile({ onBack, onSave }) {
  const [formData, setFormData] = useState({
    name: "",
    skinType: "",
    sensitivity: "",
    allergies: "",
    avoidIngredients: "",
    concerns: [],
  });

  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  // Load the signed-in user's skin profile from Supabase.
  useEffect(() => {
    let active = true;

    const loadProfile = async () => {
      setLoading(true);
      setError("");

      if (!supabase) {
        try {
          const cached = JSON.parse(localStorage.getItem("skinProfile") || "null");
          if (cached && active) {
            setFormData({
              name: cached.name || "",
              skinType: cached.skinType || "",
              sensitivity: cached.sensitivity || "",
              allergies: cached.allergies || "",
              avoidIngredients: cached.avoidIngredients || "",
              concerns: Array.isArray(cached.concerns) ? cached.concerns : [],
            });
          }
        } catch {
          // Ignore invalid cached profile
        }
        if (active) setLoading(false);
        return;
      }

      const { data: authData, error: authError } = await supabase.auth.getUser();

      if (authError || !authData?.user) {
        if (active) {
          setError("Please log in to view and save your skin profile.");
          setLoading(false);
        }
        return;
      }

      const user = authData.user;

      const [{ data: profileData, error: profileError }, { data: skinData, error: skinError }] =
        await Promise.all([
          supabase
            .from("profiles")
            .select("full_name")
            .eq("id", user.id)
            .maybeSingle(),
          supabase
            .from("skin_profiles")
            .select("skin_type, sensitivity, concerns, allergies, avoid_ingredients")
            .eq("user_id", user.id)
            .maybeSingle(),
        ]);

      if (!active) return;

      if (profileError || skinError) {
        setError(
          profileError?.message ||
          skinError?.message ||
          "Could not load your profile."
        );
      } else {
        const allergyList = Array.isArray(skinData?.allergies)
          ? skinData.allergies
          : [];
        const avoidList = Array.isArray(skinData?.avoid_ingredients)
          ? skinData.avoid_ingredients
          : [];

        setFormData({
          name: profileData?.full_name || user.user_metadata?.full_name || "",
          skinType: skinData?.skin_type || "",
          sensitivity: skinData?.sensitivity || "",
          allergies: allergyList.join(", "),
          avoidIngredients: avoidList.join(", "),
          concerns: Array.isArray(skinData?.concerns) ? skinData.concerns : [],
        });
      }

      setLoading(false);
    };

    loadProfile();

    return () => {
      active = false;
    };
  }, []);

  const updateField = (name, value) => {
    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
    setSaved(false);
  };

  const toggleConcern = (concern) => {
    const updated = formData.concerns.includes(concern)
      ? formData.concerns.filter((item) => item !== concern)
      : [...formData.concerns, concern];

    updateField("concerns", updated);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    setError("");
    setMessage("");

    try {
      if (!supabase) {
        localStorage.setItem("skinProfile", JSON.stringify(formData));
        setSaved(true);
        setMessage("Your skin profile has been saved locally!");
        if (onSave) {
          onSave(formData);
        }
        return;
      }

      const { data: authData, error: authError } = await supabase.auth.getUser();

      if (authError || !authData?.user) {
        throw new Error("Please log in before saving your skin profile.");
      }

      const user = authData.user;
      const allergyList = formData.allergies
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);
      const avoidList = formData.avoidIngredients
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);

      const { error: nameError } = await supabase
        .from("profiles")
        .upsert(
          {
            id: user.id,
            full_name: formData.name.trim(),
          },
          { onConflict: "id" }
        );

      if (nameError) throw nameError;

      const { error: skinError } = await supabase
        .from("skin_profiles")
        .upsert(
          {
            user_id: user.id,
            skin_type: formData.skinType,
            sensitivity: formData.sensitivity,
            concerns: formData.concerns,
            allergies: allergyList,
            avoid_ingredients: avoidList,
            updated_at: new Date().toISOString(),
          },
          { onConflict: "user_id" }
        );

      if (skinError) throw skinError;

      setSaved(true);
      setMessage("Your skin profile has been saved successfully!");

      if (onSave) {
        onSave(formData);
      }
    } catch (saveError) {
      setError(saveError.message || "Could not save your skin profile.");
    } finally {
      setSaving(false);
    }
  };

  const inputStyle =
    "w-full rounded-2xl border border-white/75 bg-white/70 px-4 py-3.5 text-[#344b3a] backdrop-blur-md outline-none transition focus:border-[#789477] focus:ring-2 focus:ring-[#789477]/15";

  return (
    <main className="min-h-screen px-4 py-8 sm:px-6 sm:py-12">
      <div className="mx-auto max-w-4xl">

        {/* Header */}
        <button
          onClick={onBack}
          className="mb-7 flex items-center gap-2 text-sm font-semibold text-[#58745a] hover:text-[#244b38]"
        >
          <ArrowLeft size={18} />
          Back
        </button>

        <div className="mb-8 overflow-hidden rounded-[2rem] border border-white/20 bg-gradient-to-br from-[#183b2d] via-[#1f4736] to-[#244b38] p-7 text-white shadow-xl sm:p-10">
          <div className="flex items-center gap-3">
            <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/10">
              <Leaf size={25} />
            </span>
            <span className="text-sm font-semibold tracking-wide text-[#d7e4d0]">
              SKINSAFE AI
            </span>
          </div>

          <p className="mt-8 text-xs font-semibold uppercase tracking-[0.2em] text-[#c7d8bd]">
            Your personal skincare journey
          </p>

          <h1 className="mt-3 font-serif text-4xl sm:text-5xl">
            Get to know your skin.
          </h1>

          <p className="mt-4 max-w-xl text-sm leading-7 text-[#dce6d9] sm:text-base">
            Tell us about your skin, preferences and concerns.
            We'll use this information to personalize your ingredient insights.
          </p>
        </div>

        {loading ? (
          <div className="glass-surface rounded-2xl p-6 text-center text-[#58745a]">
            Loading your saved skin profile...
          </div>
        ) : (
        <form onSubmit={handleSubmit} className="space-y-6">
          {error && (
            <p className="rounded-xl bg-red-50 p-4 text-sm text-red-700">{error}</p>
          )}

          {/* Name */}
          <section className="glass-surface rounded-[2rem] p-6 sm:p-8">
            <div className="mb-5 flex items-center gap-3">
              <span className="rounded-xl bg-[#e8eee4] p-3 text-[#476b4d]">
                <UserRound size={21} />
              </span>
              <div>
                <h2 className="font-semibold text-[#263e30]">About you</h2>
                <p className="text-sm text-[#849084]">Let's start with your name.</p>
              </div>
            </div>

            <label className="mb-2 block text-sm font-semibold text-[#465749]">
              Your name *
            </label>
            <input
              name="name"
              value={formData.name}
              onChange={(e) => updateField("name", e.target.value)}
              placeholder="Enter your name"
              required
              className={inputStyle}
            />
          </section>

          {/* Skin Type */}
          <section className="glass-surface rounded-[2rem] p-6 sm:p-8">
            <div className="mb-6 flex items-center gap-3">
              <span className="rounded-xl bg-[#e8eee4] p-3 text-[#476b4d]">
                <Droplets size={21} />
              </span>
              <div>
                <h2 className="font-semibold text-[#263e30]">What's your skin type?</h2>
                <p className="text-sm text-[#849084]">Choose the option that describes your skin.</p>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {skinTypes.map((type) => (
                <button
                  key={type.name}
                  type="button"
                  onClick={() => updateField("skinType", type.name)}
                  className={`rounded-2xl border p-4 text-left transition ${
                    formData.skinType === type.name
                      ? "border-[#587a5b] bg-[#eaf0e5] ring-2 ring-[#789477]/20"
                      : "border-[#e9e7de] bg-white hover:border-[#9aaf91]"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-2xl">{type.icon}</span>
                    {formData.skinType === type.name && (
                      <Check size={18} className="text-[#355c45]" />
                    )}
                  </div>
                  <h3 className="mt-3 font-semibold text-[#344b3a]">
                    {type.name}
                  </h3>
                  <p className="mt-1 text-xs text-[#829084]">
                    {type.description}
                  </p>
                </button>
              ))}
            </div>

            <input
              type="text"
              value={formData.skinType}
              required
              onChange={() => {}}
              tabIndex={-1}
              aria-hidden="true"
              className="pointer-events-none absolute h-px w-px opacity-0"
            />
          </section>

          {/* Concerns */}
          <section className="glass-surface rounded-[2rem] p-6 sm:p-8">
            <div className="mb-5 flex items-center gap-3">
              <span className="rounded-xl bg-[#e8eee4] p-3 text-[#476b4d]">
                <Heart size={21} />
              </span>
              <div>
                <h2 className="font-semibold text-[#263e30]">Your skin concerns</h2>
                <p className="text-sm text-[#849084]">Select all that apply.</p>
              </div>
            </div>

            <div className="flex flex-wrap gap-3">
              {skinConcerns.map((concern) => {
                const selected = formData.concerns.includes(concern);

                return (
                  <button
                    key={concern}
                    type="button"
                    onClick={() => toggleConcern(concern)}
                    className={`rounded-full border px-4 py-2.5 text-sm font-medium transition ${
                      selected
                        ? "border-[#587a5b] bg-[#dfeadd] text-[#355c45]"
                        : "border-[#e6e5dc] bg-white text-[#667466] hover:border-[#9aaf91]"
                    }`}
                  >
                    {selected && <Check size={14} className="mr-1 inline" />}
                    {concern}
                  </button>
                );
              })}
            </div>
          </section>

          {/* Sensitivity */}
          <section className="glass-surface rounded-[2rem] p-6 sm:p-8">
            <div className="mb-5 flex items-center gap-3">
              <span className="rounded-xl bg-[#e8eee4] p-3 text-[#476b4d]">
                <ShieldCheck size={21} />
              </span>
              <div>
                <h2 className="font-semibold text-[#263e30]">Skin sensitivity</h2>
                <p className="text-sm text-[#849084]">
                  Does your skin react easily to skincare products?
                </p>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-3">
              {["Yes", "No", "Not sure"].map((option) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => updateField("sensitivity", option)}
                  className={`rounded-2xl border p-3 text-sm font-semibold transition ${
                    formData.sensitivity === option
                      ? "border-[#587a5b] bg-[#eaf0e5] text-[#355c45]"
                      : "border-[#e9e7de] bg-white text-[#667466]"
                  }`}
                >
                  {option}
                </button>
              ))}
            </div>

            <input
              type="text"
              value={formData.sensitivity}
              required
              onChange={() => {}}
              tabIndex={-1}
              aria-hidden="true"
              className="pointer-events-none absolute h-px w-px opacity-0"
            />
          </section>

          {/* Allergies & Avoid List */}
          <section className="glass-surface rounded-[2rem] p-6 sm:p-8">
            <div className="mb-5 flex items-center gap-3">
              <span className="rounded-xl bg-[#f2e9dc] p-3 text-[#927453]">
                <Sparkles size={21} />
              </span>
              <div>
                <h2 className="font-semibold text-[#263e30]">Allergies & ingredients to avoid</h2>
                <p className="text-sm text-[#849084]">Your preferences matter.</p>
              </div>
            </div>

            <div className="space-y-4">
              <div>
                <label className="mb-2 block text-sm font-semibold text-[#465749]">
                  Known Allergies
                </label>
                <textarea
                  name="allergies"
                  value={formData.allergies}
                  onChange={(e) => updateField("allergies", e.target.value)}
                  placeholder="Example: Fragrance, essential oils, linalool..."
                  rows={3}
                  className={inputStyle + " resize-none"}
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-semibold text-[#465749]">
                  Personal Avoid List
                </label>
                <textarea
                  name="avoidIngredients"
                  value={formData.avoidIngredients}
                  onChange={(e) => updateField("avoidIngredients", e.target.value)}
                  placeholder="Example: Alcohol, parabens, sulfates..."
                  rows={3}
                  className={inputStyle + " resize-none"}
                />
              </div>
            </div>

            <p className="mt-2 text-xs leading-5 text-[#8a9488]">
              Enter ingredients separated by commas. Products containing these
              will be flagged in analysis and excluded from recommendations.
            </p>
          </section>

          {/* Save */}
          <div className="rounded-[2rem] bg-[#e8eee4] p-6 text-center sm:p-8">
            <Sparkles className="mx-auto mb-3 text-[#58745a]" size={26} />
            <h2 className="text-xl font-semibold text-[#263e30]">
              Your skin, your preferences.
            </h2>
            <p className="mt-2 text-sm text-[#728073]">
              Save your profile to continue to your personalized dashboard.
            </p>

            <button
              type="submit"
              className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#244b38] px-7 py-4 font-semibold text-white transition hover:bg-[#173827] sm:w-auto"
            >
              {saving ? "Saving..." : "Save My Skin Profile"}
              <Check size={18} />
            </button>

            {saved && (
              <p className="mt-4 text-sm font-semibold text-[#355c45]">
                {message}
              </p>
            )}
          </div>

        </form>
        )}
      </div>
    </main>
  );
}

export default SkinProfile;