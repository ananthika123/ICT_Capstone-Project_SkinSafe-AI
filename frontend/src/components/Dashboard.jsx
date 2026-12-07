
import { useEffect, useState } from "react";
import { supabase } from "../../lib/supabase";
import {
  ArrowRight,
  ScanLine,
  UserRound,
  ShieldCheck,
  FlaskConical,
  Heart,
  Clock,
  Sparkles,
  Leaf,
  Droplets,
  History,
  Pencil,
  Trash2,
} from "lucide-react";

function Dashboard({ onAnalyze, onProfile, onEditProfile, onOpenHistory }) {
  const profile = JSON.parse(
    localStorage.getItem("skinProfile") || "{}"
  );

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [deletingId, setDeletingId] = useState(null);

  useEffect(() => {
    let isMounted = true;

    async function loadHistory() {
      try {
        const {
          data: { user },
          error: userError,
        } = await supabase.auth.getUser();

        if (userError) throw userError;

        // Signed-in users: load only their own history from Supabase.
        if (user) {
          const { data, error } = await supabase
            .from("analysis_history")
            .select("id, product_name, category, ingredients, concerns, analysis_result, created_at")
            .eq("user_id", user.id)
            .order("created_at", { ascending: false });

          if (error) throw error;

          if (isMounted) {
            setHistory(
              (data || []).map((item) => ({
                id: item.id,
                productName: item.product_name,
                category: item.category,
                ingredients: item.ingredients || [],
                concerns: item.concerns || [],
                analysisResult: item.analysis_result || {},
                date: item.created_at,
              }))
            );
          }
        } else {
          // Guest users: keep using browser storage.
          const savedHistory = JSON.parse(
            localStorage.getItem("analysisHistory") || "[]"
          );

          if (isMounted) {
            setHistory(Array.isArray(savedHistory) ? savedHistory : []);
          }
        }
      } catch (error) {
        console.error("Could not load analysis history:", error);

        // If Supabase cannot be reached, show local history as a fallback.
        try {
          const savedHistory = JSON.parse(
            localStorage.getItem("analysisHistory") || "[]"
          );

          if (isMounted) {
            setHistory(Array.isArray(savedHistory) ? savedHistory : []);
          }
        } catch {
          if (isMounted) setHistory([]);
        }
      } finally {
        if (isMounted) setHistoryLoading(false);
      }
    }

    loadHistory();

    return () => {
      isMounted = false;
    };
  }, []);

  const concerns = profile.concerns || [];

  async function handleDeleteHistory(item) {
    const productName = item.productName || "this analysis";
    const confirmed = window.confirm(
      `Are you sure you want to delete the analysis for ${productName}? This cannot be undone.`
    );

    if (!confirmed) return;

    setDeletingId(item.id);

    try {
      const {
        data: { user },
        error: userError,
      } = await supabase.auth.getUser();

      if (userError) throw userError;

      if (user) {
        const { error } = await supabase
          .from("analysis_history")
          .delete()
          .eq("id", item.id)
          .eq("user_id", user.id);

        if (error) throw error;
      } else {
        const savedHistory = JSON.parse(
          localStorage.getItem("analysisHistory") || "[]"
        );
        const updatedHistory = savedHistory.filter(
          (savedItem) => savedItem.id !== item.id
        );
        localStorage.setItem("analysisHistory", JSON.stringify(updatedHistory));
      }

      setHistory((currentHistory) =>
        currentHistory.filter((savedItem) => savedItem.id !== item.id)
      );
    } catch (error) {
      console.error("Could not delete analysis history:", error);
      window.alert("Could not delete this analysis. Please try again.");
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <main className="min-h-screen bg-[#f5f3eb] text-[#263e30]">

      {/* Navigation */}
      <header className="sticky top-0 z-40 border-b border-[#e5e5da] bg-[#fffefa]/95 backdrop-blur-lg">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">

          <div className="flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#244b38] text-white">
              <Leaf size={23} />
            </span>
            <div>
              <h1 className="text-lg font-bold">SkinSafe AI</h1>
              <p className="text-[10px] uppercase tracking-[0.2em] text-[#819080]">
                Ingredient intelligence
              </p>
            </div>
          </div>

          <button
            onClick={onEditProfile}
            className="flex items-center gap-2 rounded-full border border-[#dce4d8] px-4 py-2.5 text-sm font-semibold text-[#45634a] transition hover:bg-[#edf2e9]"
          >
            <Pencil size={15} />
            <span className="hidden sm:inline">Edit Profile</span>
          </button>

        </div>
      </header>

      <div className="mx-auto max-w-7xl px-5 py-8 sm:py-12">

        {/* Welcome */}
        <section className="mb-9">
          <p className="mb-2 text-sm font-semibold uppercase tracking-[0.18em] text-[#789075]">
            Your personal skincare space
          </p>

          <h2 className="font-serif text-3xl sm:text-5xl">
            Hello, {profile.name || "there"}!
            <span className="ml-2">🌿</span>
          </h2>

          <p className="mt-3 max-w-xl leading-7 text-[#748074]">
            Understand your skincare ingredients and make more informed
            choices with your personal skin profile.
          </p>
        </section>

        {/* Main Analysis Banner */}
        <section className="mb-9 grid overflow-hidden rounded-[2rem] bg-[#244b38] md:grid-cols-2">

          <div className="flex flex-col justify-center p-7 text-white sm:p-10 lg:p-12">

            <span className="mb-5 flex w-fit items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 text-xs font-medium text-[#dce8d7]">
              <Sparkles size={15} />
              PERSONALIZED SKINCARE
            </span>

            <h3 className="font-serif text-3xl leading-tight sm:text-5xl">
              Know what's inside your skincare.
            </h3>

            <p className="mt-5 max-w-lg text-sm leading-7 text-[#d5e1d4] sm:text-base">
              Check product ingredients, identify potential conflicts
              with your saved preferences and discover personalized
              product suggestions.
            </p>

            <button
              onClick={onAnalyze}
              className="mt-7 flex w-fit items-center gap-3 rounded-full bg-[#e4ebdc] px-6 py-4 font-semibold text-[#244b38] transition hover:bg-white"
            >
              <ScanLine size={19} />
              Analyze a product
              <ArrowRight size={17} />
            </button>

          </div>

          <div className="relative min-h-[260px] md:min-h-[390px]">
            <img
              src="/images/Natural Skincare Ingredients Still Life-3.png"
              alt="Natural skincare ingredients"
              className="absolute inset-0 h-full w-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-r from-[#244b38]/30 to-transparent" />
          </div>

        </section>

        {/* Quick Actions */}
        <section className="mb-10">
          <div className="mb-5">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#819078]">
              Your skincare tools
            </p>
            <h3 className="mt-2 font-serif text-2xl sm:text-3xl">
              Explore SkinSafe AI
            </h3>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

            <button
              onClick={onAnalyze}
              className="group rounded-3xl border border-[#e6e5da] bg-[#fffefa] p-6 text-left transition hover:-translate-y-1 hover:shadow-lg"
            >
              <span className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e8eee4] text-[#476b4d]">
                <ScanLine size={23} />
              </span>
              <h4 className="font-semibold text-lg">Product Scanner</h4>
              <p className="mt-2 text-sm leading-6 text-[#7a877b]">
                Upload a product image or enter its ingredients for analysis.
              </p>
              <span className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-[#476b4d]">
                Start scanning <ArrowRight size={16} />
              </span>
            </button>

            <button
              onClick={onProfile}
              className="group rounded-3xl border border-[#e6e5da] bg-[#fffefa] p-6 text-left transition hover:-translate-y-1 hover:shadow-lg"
            >
              <span className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#f1eadd] text-[#927453]">
                <UserRound size={23} />
              </span>
              <h4 className="font-semibold text-lg">My Skin Profile</h4>
              <p className="mt-2 text-sm leading-6 text-[#7a877b]">
                View your skin type, sensitivity and saved preferences.
              </p>
              <span className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-[#476b4d]">
                View profile <ArrowRight size={16} />
              </span>
            </button>

            <div className="rounded-3xl border border-[#e6e5da] bg-[#fffefa] p-6">
              <span className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e8eee4] text-[#476b4d]">
                <History size={23} />
              </span>
              <h4 className="font-semibold text-lg">Analysis History</h4>
              <p className="mt-2 text-sm leading-6 text-[#7a877b]">
                Keep track of your previously analysed skincare products.
              </p>
              <p className="mt-5 text-sm font-semibold text-[#476b4d]">
                {historyLoading ? "Loading history..." : `${history.length} analyses saved`}
              </p>
            </div>

          </div>
        </section>

        {/* Skin Profile Summary */}
        <section className="mb-10 rounded-[2rem] border border-[#e6e5da] bg-[#fffefa] p-6 sm:p-8">

          <div className="mb-6 flex items-center justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#819078]">
                Personal information
              </p>
              <h3 className="mt-2 font-serif text-2xl">
                Your skin at a glance
              </h3>
            </div>

            <button
              onClick={onEditProfile}
              className="rounded-full bg-[#e8eee4] p-3 text-[#476b4d] hover:bg-[#dce8d7]"
              aria-label="Edit skin profile"
            >
              <Pencil size={17} />
            </button>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

            <div className="rounded-2xl bg-[#f5f6ef] p-5">
              <Droplets className="mb-3 text-[#58745a]" size={22} />
              <p className="text-sm text-[#849084]">Skin type</p>
              <p className="mt-1 font-semibold">
                {profile.skinType || "Not provided"}
              </p>
            </div>

            <div className="rounded-2xl bg-[#f5f6ef] p-5">
              <Heart className="mb-3 text-[#58745a]" size={22} />
              <p className="text-sm text-[#849084]">Sensitivity</p>
              <p className="mt-1 font-semibold">
                {profile.sensitivity || "Not provided"}
              </p>
            </div>

            <div className="rounded-2xl bg-[#f5f6ef] p-5">
              <ShieldCheck className="mb-3 text-[#58745a]" size={22} />
              <p className="text-sm text-[#849084]">Allergies / Avoid</p>
              <p className="mt-1 break-words font-semibold">
                {profile.allergies || "Not specified"}
              </p>
            </div>

          </div>

          <div className="mt-5">
            <p className="mb-3 text-sm font-semibold text-[#526452]">
              Selected skin concerns
            </p>

            <div className="flex flex-wrap gap-2">
              {concerns.length > 0 ? (
                concerns.map((concern) => (
                  <span
                    key={concern}
                    className="rounded-full bg-[#e8eee4] px-4 py-2 text-xs font-medium text-[#476b4d]"
                  >
                    {concern}
                  </span>
                ))
              ) : (
                <span className="text-sm text-[#849084]">
                  No concerns selected yet.
                </span>
              )}
            </div>
          </div>

        </section>

        {/* Recent Analysis */}
        <section className="mb-10">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#819078]">
                Your activity
              </p>
              <h3 className="mt-2 font-serif text-2xl">
                Recent analyses
              </h3>
            </div>
            <Clock className="text-[#789075]" size={23} />
          </div>

          {historyLoading ? (
            <div className="rounded-3xl border border-[#e6e5da] bg-[#fffefa] px-6 py-8 text-center text-sm text-[#849084]">
              Loading your analysis history...
            </div>
          ) : history.length > 0 ? (
            <div className="space-y-3">
              {history.slice(0, 4).map((item) => (
                <div
                  key={item.id}
                  className="flex items-center gap-2 rounded-2xl border border-[#e6e5da] bg-[#fffefa] p-3 transition hover:border-[#9eaf98] hover:shadow-sm"
                >
                  <button
                    type="button"
                    onClick={() => onOpenHistory?.(item)}
                    className="flex min-w-0 flex-1 items-center justify-between gap-4 rounded-xl p-1 text-left focus:outline-none focus:ring-2 focus:ring-[#789075]"
                    aria-label={`View saved analysis for ${item.productName || "Unnamed Product"}`}
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#e8eee4] text-[#476b4d]">
                        <FlaskConical size={20} />
                      </span>
                      <div className="min-w-0">
                        <p className="truncate font-semibold">
                          {item.productName || "Unnamed Product"}
                        </p>
                        <p className="mt-1 text-xs text-[#849084]">
                          {item.category || "Skincare product"} · View analysis
                        </p>
                      </div>
                    </div>
                    <span className="shrink-0 text-xs text-[#849084]">
                      {item.date
                        ? new Date(item.date).toLocaleDateString()
                        : ""}
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleDeleteHistory(item)}
                    disabled={deletingId === item.id}
                    className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-[#9b6259] transition hover:bg-[#f8ece9] disabled:cursor-not-allowed disabled:opacity-50"
                    aria-label={`Delete analysis for ${item.productName || "Unnamed Product"}`}
                    title="Delete analysis"
                  >
                    <Trash2 size={18} />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-3xl border border-dashed border-[#cbd6c5] bg-[#fffefa] px-6 py-10 text-center">
              <FlaskConical className="mx-auto mb-4 text-[#789075]" size={32} />
              <h4 className="font-semibold">Your history starts here</h4>
              <p className="mx-auto mt-2 max-w-sm text-sm leading-6 text-[#849084]">
                Your previous product analyses will appear here.
                Start by analysing your first skincare product.
              </p>
              <button
                onClick={onAnalyze}
                className="mt-5 rounded-full bg-[#244b38] px-6 py-3 text-sm font-semibold text-white hover:bg-[#173827]"
              >
                Analyze your first product
              </button>
            </div>
          )}
        </section>

        {/* Bottom Information */}
        <section className="rounded-3xl bg-[#e8eee4] p-6 sm:p-8">
          <div className="flex items-start gap-4">
            <span className="rounded-2xl bg-white p-3 text-[#476b4d]">
              <ShieldCheck size={24} />
            </span>
            <div>
              <h3 className="font-semibold">Make informed skincare choices</h3>
              <p className="mt-2 text-sm leading-6 text-[#728073]">
                SkinSafe AI provides ingredient information and profile-based
                insights. It does not replace professional medical advice
                or guarantee that a product will be safe for you.
              </p>
            </div>
          </div>
        </section>

      </div>

      {/* Footer */}
      <footer className="border-t border-[#e5e5da] bg-[#fffefa] px-5 py-6">
        <p className="text-center text-xs text-[#849084]">
          © 2026 SkinSafe AI · Skincare ingredient intelligence
        </p>
      </footer>

    </main>
  );
}

export default Dashboard;
