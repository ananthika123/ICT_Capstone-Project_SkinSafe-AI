import { useState, useEffect } from "react";
import { supabase } from "../lib/supabase";
import Auth from "./Auth";
import {
  ArrowRight,
  Sparkles,
  ShieldCheck,
  Leaf,
  UserRound,
  Menu,
  X,
  FlaskConical,
  Heart,
  ScanLine,
  CheckCircle2,
  CircleAlert,
  Microscope,
  Stars,
} from "lucide-react";

import SkinProfile from "./components/SkinProfile";
import Dashboard from "./components/Dashboard";
import AnalyzeProduct from "./components/AnalyzeProduct";
import AnalysisResults from "./components/AnalysisResults";

function FeatureCard({ icon, eyebrow, title, description }) {
  return (
    <article className="group rounded-3xl border border-[#e8e3d8] bg-[#fffefa] p-6 transition duration-300 hover:-translate-y-1 hover:shadow-xl">
      <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e7eee4] text-[#355c45] transition group-hover:bg-[#244b38] group-hover:text-white">
        {icon}
      </div>
      <p className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-[#71856e]">{eyebrow}</p>
      <h3 className="mb-2 text-xl font-semibold text-[#213a2d]">{title}</h3>
      <p className="text-sm leading-6 text-[#69756a]">{description}</p>
    </article>
  );
}

function StepCard({ number, title, description }) {
  return (
    <article className="relative rounded-3xl border border-[#e6e3da] bg-white p-6">
      <span className="mb-5 inline-flex h-11 w-11 items-center justify-center rounded-full bg-[#244b38] text-sm font-semibold text-white">
        {number}
      </span>
      <h3 className="mb-2 text-lg font-semibold text-[#233d30]">{title}</h3>
      <p className="text-sm leading-6 text-[#6c776d]">{description}</p>
    </article>
  );
}

export default function App() {
  const [showProfile, setShowProfile] = useState(false);
  const [showDashboard, setShowDashboard] = useState(false);
  const [showAnalyze, setShowAnalyze] = useState(false);
  const [showResults, setShowResults] = useState(false);
  const [currentProduct, setCurrentProduct] = useState(null);
  const [profileReturnToDashboard, setProfileReturnToDashboard] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [showAuth, setShowAuth] = useState(false);
  const [user, setUser] = useState(null);
  const [savedSkinProfile, setSavedSkinProfile] = useState(null);

  // Load the signed-in user's profile from Supabase and keep a small
  // local cache for existing components that still read localStorage.
  const loadSkinProfile = async (currentUser) => {
    if (!currentUser?.id) return null;

    const [{ data: profileData, error: profileError }, { data: skinData, error: skinError }] =
      await Promise.all([
        supabase
          .from("profiles")
          .select("full_name")
          .eq("id", currentUser.id)
          .maybeSingle(),
        supabase
          .from("skin_profiles")
          .select("skin_type, sensitivity, concerns, allergies, avoid_ingredients")
          .eq("user_id", currentUser.id)
          .maybeSingle(),
      ]);

    if (profileError) throw profileError;
    if (skinError) throw skinError;

    const profile = {
      name: profileData?.full_name || currentUser.user_metadata?.full_name || "",
      skinType: skinData?.skin_type || "",
      sensitivity: skinData?.sensitivity || "",
      concerns: skinData?.concerns || [],
      allergies: Array.isArray(skinData?.allergies)
        ? skinData.allergies.join(", ")
        : "",
      avoidIngredients: Array.isArray(skinData?.avoid_ingredients)
        ? skinData.avoid_ingredients.join(", ")
        : "",
    };

    setSavedSkinProfile(profile);
    localStorage.setItem("skinProfile", JSON.stringify(profile));
    return profile;
  };

  useEffect(() => {
    let mounted = true;
    supabase.auth.getSession().then(({ data, error }) => {
      if (error) console.error("Session check error:", error);
      if (mounted) {
        const currentUser = data?.session?.user ?? null;
        setUser(currentUser);
        if (currentUser) {
          loadSkinProfile(currentUser).catch((profileError) => {
            console.error("Unable to load skin profile:", profileError);
          });
        } else {
          setSavedSkinProfile(null);
        }
      }
    });

    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      const currentUser = session?.user ?? null;
      setUser(currentUser);
      if (currentUser) {
        loadSkinProfile(currentUser).catch((profileError) => {
          console.error("Unable to load skin profile:", profileError);
        });
      } else {
        setSavedSkinProfile(null);
        localStorage.removeItem("skinProfile");
      }
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, []);

  const handleLogout = async () => {
    const { error } = await supabase.auth.signOut();
    if (error) {
      console.error("Logout error:", error);
      alert("Unable to log out. Please try again.");
      return;
    }
    setUser(null);
    goHome();
  };

  const openProfile = () => {
    setShowProfile(true);
    setShowDashboard(false);
    setShowAnalyze(false);
    setShowResults(false);
    setProfileReturnToDashboard(false);
    setMobileMenuOpen(false);
  };

  const openEditProfile = () => {
    setShowProfile(true);
    setShowDashboard(false);
    setShowAnalyze(false);
    setShowResults(false);
    setProfileReturnToDashboard(true);
  };

  const goHome = () => {
    setShowProfile(false);
    setShowDashboard(false);
    setShowAnalyze(false);
    setShowResults(false);
    setCurrentProduct(null);
    setMobileMenuOpen(false);
  };

  const goDashboard = () => {
    setShowProfile(false);
    setShowDashboard(true);
    setShowAnalyze(false);
    setShowResults(false);
  };

  const handleProfileSave = async (formData) => {
    // SkinProfile already saves to Supabase. Refresh the saved data so the
    // Dashboard and Product Analysis use the latest database values.
    try {
      if (user) {
        await loadSkinProfile(user);
      } else if (formData) {
        localStorage.setItem("skinProfile", JSON.stringify(formData));
        setSavedSkinProfile(formData);
      }
    } catch (error) {
      console.error("Unable to refresh saved skin profile:", error);
      alert("Your profile may have been saved, but we could not reload it. Please refresh and try again.");
      return;
    }

    setShowProfile(false);
    setShowDashboard(true);
    setShowAnalyze(false);
    setShowResults(false);
  };

  const openAnalyze = () => {
    setShowDashboard(false);
    setShowProfile(false);
    setShowAnalyze(true);
    setShowResults(false);
  };

  const backToDashboard = () => {
    setShowAnalyze(false);
    setShowResults(false);
    setShowDashboard(true);
    setShowProfile(false);
  };

  const handleProductAnalyze = async (productData) => {
    try {
      // Prefer the authenticated user's latest Supabase profile.
      // Keep localStorage as a fallback for guest mode.
      let savedProfile = savedSkinProfile ||
        JSON.parse(localStorage.getItem("skinProfile") || "{}");

      if (user) {
        savedProfile = await loadSkinProfile(user) || savedProfile;
      }

      const toList = (value) => {
        if (Array.isArray(value)) return value.map((item) => String(item).trim()).filter(Boolean);
        return String(value || "")
          .split(/[,;\n]+/)
          .map((item) => item.trim())
          .filter(Boolean);
      };

      const allergyList = toList(savedProfile.allergies);
      const avoidList = toList(savedProfile.avoidIngredients);

      const requestData = {
        ingredients: Array.isArray(productData.ingredients) ? productData.ingredients : [],
        skin_type: (savedProfile.skinType || "Not sure").toLowerCase(),
        concerns: [...new Set([
          ...toList(savedProfile.concerns),
          ...toList(productData.concerns),
        ])],
        allergies: allergyList,
        avoid_ingredients: avoidList,
        sensitive: savedProfile.sensitivity === "Yes",
        category:
          productData.category && productData.category !== "Not specified"
            ? productData.category
            : null,
        fragrance_free: Boolean(productData.fragranceFree),
        max_budget: productData.maxBudget ? Number(productData.maxBudget) : null,
        top_n: 8,
      };

      console.log("Sending data to backend:", requestData);

      const response = await fetch("http://127.0.0.1:8000/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestData),
      });

      if (!response.ok) throw new Error("Backend analysis failed");

      const analysisResult = await response.json();
      console.log("Backend analysis result:", analysisResult);

      const newAnalysis = {
        id: Date.now(),
        productName:
          productData.productName ||
          productData.product_name ||
          productData.name ||
          "Unnamed Product",
        category: productData.category || "Not specified",
        ingredients: productData.ingredients || [],
        concerns: productData.concerns || [],
        analysisResult,
        date: new Date().toISOString(),
      };

      if (user) {
        // Save signed-in users' analyses in Supabase.
        const { error: historyError } = await supabase
          .from("analysis_history")
          .insert({
            user_id: user.id,
            product_name: newAnalysis.productName,
            category: newAnalysis.category,
            ingredients: newAnalysis.ingredients,
            concerns: newAnalysis.concerns,
            analysis_result: analysisResult,
          });

        if (historyError) {
          console.error("Unable to save analysis history to Supabase:", historyError);
          alert("The product was analyzed, but its history could not be saved. Please try again later.");
        }
      } else {
        // Guest users continue to use browser storage.
        let existingHistory = [];
        try {
          existingHistory = JSON.parse(localStorage.getItem("analysisHistory") || "[]");
          if (!Array.isArray(existingHistory)) existingHistory = [];
        } catch {
          existingHistory = [];
        }

        localStorage.setItem(
          "analysisHistory",
          JSON.stringify([newAnalysis, ...existingHistory])
        );
      }

      setCurrentProduct({ ...productData, analysisResult });
      setShowResults(true);
      setShowAnalyze(false);
      setShowDashboard(false);
      setShowProfile(false);
    } catch (error) {
      console.error("Analysis error:", error);
      alert("Unable to analyze the product. Please make sure the backend server is running.");
    }
  };

  const handleOpenHistory = (savedItem) => {
    // Reopen the saved result directly; do not call the analysis API again.
    setCurrentProduct({
      productName: savedItem.productName || savedItem.product_name || "Unnamed Product",
      category: savedItem.category || "Not specified",
      ingredients: savedItem.ingredients || [],
      concerns: savedItem.concerns || [],
      analysisResult:
        savedItem.analysisResult || savedItem.analysis_result || {},
      date: savedItem.date || savedItem.created_at || null,
    });
    setShowResults(true);
    setShowAnalyze(false);
    setShowDashboard(false);
    setShowProfile(false);
  };

  const backFromResults = () => {
    setShowResults(false);
    setShowAnalyze(true);
    setShowDashboard(false);
    setShowProfile(false);
  };

  if (showAuth) {
    return (
      <Auth
        onAuthSuccess={(loggedInUser) => {
          setUser(loggedInUser);
          setShowAuth(false);
          goDashboard();
        }}
        onGuest={() => setShowAuth(false)}
      />
    );
  }

  if (showResults) {
    return (
      <AnalysisResults
        productData={currentProduct}
        profile={savedSkinProfile || undefined}
        onBack={backFromResults}
        onBackToDashboard={backToDashboard}
      />
    );
  }

  if (showAnalyze) {
    return <AnalyzeProduct onBack={backToDashboard} onAnalyze={handleProductAnalyze} />;
  }

  if (showProfile) {
    return (
      <SkinProfile
        onBack={profileReturnToDashboard ? goDashboard : goHome}
        onSave={handleProfileSave}
      />
    );
  }

  if (showDashboard) {
    return (
      <Dashboard
        onAnalyze={openAnalyze}
        onProfile={openProfile}
        onEditProfile={openEditProfile}
        onOpenHistory={handleOpenHistory}
      />
    );
  }

  return (
    <main className="min-h-screen bg-[#f6f3eb] text-[#20382b]">
      {/* Navigation */}
      <header className="sticky top-0 z-50 border-b border-[#dce2d8] bg-[#f6f3eb]/95 backdrop-blur-xl">
        <nav className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 lg:px-8">
          <button onClick={goHome} className="flex items-center gap-3 text-left">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#244b38] text-[#e8f0df]">
              <Leaf size={22} />
            </span>
            <span>
              <span className="block text-lg font-bold tracking-tight">SkinSafe AI</span>
              <span className="block text-[10px] uppercase tracking-[0.2em] text-[#758273]">Ingredient intelligence</span>
            </span>
          </button>

          <div className="hidden items-center gap-8 md:flex">
            <a href="#discover" className="text-sm text-[#526457] hover:text-[#244b38]">Discover</a>
            <a href="#features" className="text-sm text-[#526457] hover:text-[#244b38]">What we do</a>
            <a href="#how" className="text-sm text-[#526457] hover:text-[#244b38]">How it works</a>
            {user ? (
              <button onClick={handleLogout} className="rounded-full border border-[#cbd6c8] px-5 py-3 text-sm font-semibold text-[#244b38] hover:bg-[#e7eee4]">
                Log out
              </button>
            ) : (
              <button onClick={() => setShowAuth(true)} className="rounded-full border border-[#cbd6c8] px-5 py-3 text-sm font-semibold text-[#244b38] hover:bg-[#e7eee4]">
                Log in / Sign up
              </button>
            )}
            <button onClick={openProfile} className="rounded-full bg-[#244b38] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#173827]">
              Build my skin profile <ArrowRight size={16} className="ml-2 inline" />
            </button>
          </div>

          <button
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="rounded-xl border border-[#dce2d8] p-2 md:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? <X size={21} /> : <Menu size={21} />}
          </button>
        </nav>
        {mobileMenuOpen && (
          <div className="border-t border-[#dce2d8] px-5 py-4 md:hidden">
            <div className="flex flex-col gap-4">
              <a onClick={() => setMobileMenuOpen(false)} href="#discover">Discover</a>
              <a onClick={() => setMobileMenuOpen(false)} href="#features">What we do</a>
              <a onClick={() => setMobileMenuOpen(false)} href="#how">How it works</a>
              {user ? (
                <button onClick={handleLogout} className="rounded-xl border border-[#cbd6c8] px-4 py-3 text-left font-medium text-[#244b38]">Log out</button>
              ) : (
                <button onClick={() => { setMobileMenuOpen(false); setShowAuth(true); }} className="rounded-xl border border-[#cbd6c8] px-4 py-3 text-left font-medium text-[#244b38]">Log in / Sign up</button>
              )}
              <button onClick={openProfile} className="rounded-xl bg-[#244b38] px-4 py-3 text-left font-medium text-white">Build my skin profile</button>
            </div>
          </div>
        )}
      </header>

      {/* New hero: full-width editorial style, scanner-led */}
      <section id="discover" className="relative overflow-hidden bg-[#183b2d] px-5 py-14 text-white sm:py-20 lg:px-8">
        <div className="pointer-events-none absolute -right-28 -top-36 h-[28rem] w-[28rem] rounded-full border border-[#66806d]/30" />
        <div className="pointer-events-none absolute -right-12 -top-20 h-[22rem] w-[22rem] rounded-full border border-[#66806d]/30" />
        <div className="pointer-events-none absolute right-10 top-28 h-72 w-72 rounded-full bg-[#88a17b]/20 blur-3xl" />
        <div className="relative mx-auto grid max-w-7xl gap-12 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
          <div>
            <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/5 px-4 py-2 text-xs font-medium tracking-wide text-[#dce9d8]">
              <Sparkles size={15} /> YOUR PERSONAL INGREDIENT GUIDE
            </div>
            <p className="mb-4 text-sm font-medium uppercase tracking-[0.22em] text-[#c4d6bd]">Skincare clarity starts here</p>
            <h1 className="max-w-3xl text-4xl font-semibold leading-[1.12] tracking-tight sm:text-6xl lg:text-7xl">
              Read your skincare.
              <span className="mt-2 block font-serif italic text-[#c9d9b9]">Know your skin.</span>
            </h1>
            <p className="mt-6 max-w-xl text-base leading-7 text-[#d3dfd3] sm:text-lg">
              Ingredient information made easier to understand. Check products against your skin profile, concerns, and ingredients you prefer to avoid.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <button onClick={openAnalyze} className="inline-flex items-center justify-center gap-2 rounded-full bg-[#e2ead8] px-7 py-4 font-semibold text-[#183b2d] transition hover:bg-white">
                <ScanLine size={19} /> Analyze a product <ArrowRight size={17} />
              </button>
              <button onClick={openProfile} className="inline-flex items-center justify-center gap-2 rounded-full border border-white/25 px-7 py-4 font-medium text-white transition hover:bg-white/10">
                Create skin profile
              </button>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-3 text-sm text-[#d3dfd3]">
              <span className="flex items-center gap-2"><CheckCircle2 size={16} className="text-[#c9d9b9}" /> Personal profile</span>
              <span className="flex items-center gap-2"><CheckCircle2 size={16} className="text-[#c9d9b9]" /> Ingredient matching</span>
              <span className="flex items-center gap-2"><CheckCircle2 size={16} className="text-[#c9d9b9]" /> Product insights</span>
            </div>
          </div>

          {/* Feature-rich scanner panel instead of the old dashboard mockup */}
          <div className="relative mx-auto w-full max-w-xl">
            <div className="rounded-[2rem] border border-white/15 bg-[#f3f1e9] p-4 text-[#20382b] shadow-2xl sm:p-6">
              <div className="flex items-center justify-between border-b border-[#d9dfd4] pb-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#758273]">SkinSafe product check</p>
                  <h2 className="mt-1 text-xl font-semibold">Ingredient scanner</h2>
                </div>
                <span className="rounded-full bg-[#dce8d7] px-3 py-1.5 text-xs font-semibold text-[#355c45]">AI assisted</span>
              </div>
              <button onClick={openAnalyze} className="group mt-5 block w-full overflow-hidden rounded-3xl border border-[#d8e0d3] bg-white text-left transition hover:shadow-lg">
                <img
                  src="/images/Futuristic Skincare Ingredient Analysis-4.png"
                  alt="SkinSafe AI product ingredient scanning illustration"
                  className="h-48 w-full object-cover sm:h-56"
                />
                <div className="p-5 text-center">
                  <span className="text-lg font-semibold">Check a skincare product</span>
                  <span className="mt-2 block text-sm leading-6 text-[#637163]">Upload a product photo or enter ingredients to begin your analysis.</span>
                  <span className="mt-5 inline-flex items-center gap-2 rounded-full bg-[#244b38] px-5 py-2.5 text-sm font-semibold text-white">Start scanning <ArrowRight size={16} /></span>
                </div>
              </button>
              <div className="mt-4 grid grid-cols-3 gap-2">
                <div className="rounded-2xl bg-white p-3 text-center">
                  <ShieldCheck className="mx-auto mb-2 text-[#4b6c4e]" size={20} />
                  <span className="text-xs font-medium">Allergy checks</span>
                </div>
                <div className="rounded-2xl bg-white p-3 text-center">
                  <Microscope className="mx-auto mb-2 text-[#4b6c4e]" size={20} />
                  <span className="text-xs font-medium">Ingredient info</span>
                </div>
                <div className="rounded-2xl bg-white p-3 text-center">
                  <Stars className="mx-auto mb-2 text-[#4b6c4e]" size={20} />
                  <span className="text-xs font-medium">Skin matching</span>
                </div>
              </div>
            </div>
            <div className="mt-4 flex items-start gap-3 rounded-2xl border border-[#d5dfd0] bg-[#e5eddf] p-3.5 text-[#244b38] sm:p-4">
              <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/80">
                <CircleAlert size={18} />
              </span>
              <div className="min-w-0">
                <p className="text-sm font-semibold">Personalized insights</p>
                <p className="mt-1 text-xs leading-5 text-[#526854]">
                  Analysis can be compared with your saved skin profile and preferences.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Trust / purpose strip */}
      <section className="px-5 py-8 lg:px-8">
        <div className="mx-auto grid max-w-7xl gap-4 rounded-3xl border border-[#e5e1d7] bg-[#fffefa] p-6 sm:grid-cols-3 sm:p-8">
          <div className="flex items-center gap-3"><ShieldCheck className="text-[#476b4d]" size={23} /><span className="font-medium">Ingredient awareness</span></div>
          <div className="flex items-center gap-3"><UserRound className="text-[#476b4d]" size={23} /><span className="font-medium">Profile-based insights</span></div>
          <div className="flex items-center gap-3"><Heart className="text-[#476b4d]" size={23} /><span className="font-medium">Your preferences matter</span></div>
        </div>
      </section>

      {/* Visual discovery sections */}
      <section className="px-5 py-14 lg:px-8 lg:py-20">
        <div className="mx-auto grid max-w-7xl gap-8 lg:grid-cols-2">
          <article className="overflow-hidden rounded-[2rem] border border-[#e4e5da] bg-[#fffefa] shadow-sm">
            <img
              src="/images/Six Faces of Healthy Skin-2.png"
              alt="Different skin appearances and skin concern examples"
              className="h-64 w-full object-cover sm:h-80"
            />
            <div className="p-6 sm:p-8">
              <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#71856e]">Start with your skin</p>
              <h2 className="font-serif text-3xl text-[#213a2d] sm:text-4xl">Explore your skin concerns</h2>
              <p className="mt-3 leading-7 text-[#69756a]">Choose concerns such as acne, dryness, oiliness, pigmentation, redness, or sensitivity when you analyze a product.</p>
              <button onClick={openProfile} className="mt-5 inline-flex items-center gap-2 font-semibold text-[#355c45]">Create your skin profile <ArrowRight size={16} /></button>
            </div>
          </article>

          <article className="overflow-hidden rounded-[2rem] border border-[#e4e5da] bg-[#fffefa] shadow-sm">
            <img
              src="/images/Natural Skincare Ingredients Still Life-3.png"
              alt="Skincare ingredient textures and botanical ingredients"
              className="h-64 w-full object-cover sm:h-80"
            />
            <div className="p-6 sm:p-8">
              <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#71856e]">Ingredient intelligence</p>
              <h2 className="font-serif text-3xl text-[#213a2d] sm:text-4xl">Know what is in your skincare</h2>
              <p className="mt-3 leading-7 text-[#69756a]">Explore ingredient names, commonly described functions, compatibility information, and ingredients that may need manual review.</p>
              <button onClick={openAnalyze} className="mt-5 inline-flex items-center gap-2 font-semibold text-[#355c45]">Analyze a product <ArrowRight size={16} /></button>
            </div>
          </article>
        </div>
      </section>

      {/* More skincare visuals: the four additional images */}
      <section className="px-5 pb-14 lg:px-8 lg:pb-20">
        <div className="mx-auto max-w-7xl">
          <div className="mb-8 max-w-2xl">
            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-[#71856e]">Explore more</p>
            <h2 className="font-serif text-3xl text-[#213a2d] sm:text-4xl">A little more about your skin.</h2>
            <p className="mt-3 leading-7 text-[#69756a]">Discover common skin concerns, skincare ingredients, and product inspiration in one place.</p>
          </div>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            <article className="overflow-hidden rounded-3xl border border-[#e4e5da] bg-[#fffefa] shadow-sm">
              <img src="/images/Four Skin Concerns Guide.png" alt="Guide to four common skin concerns" loading="lazy" className="h-52 w-full object-cover" />
              <div className="p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#71856e]">Skin awareness</p>
                <h3 className="mt-2 text-lg font-semibold text-[#213a2d]">Understand skin concerns</h3>
                <p className="mt-2 text-sm leading-6 text-[#69756a]">Learn about common skin concerns before creating your profile.</p>
                <button onClick={openProfile} className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-[#355c45]">Build my profile <ArrowRight size={15} /></button>
              </div>
            </article>
            <article className="overflow-hidden rounded-3xl border border-[#e4e5da] bg-[#fffefa] shadow-sm">
              <img src="/images/Glowing Skincare Serum Moment.png" alt="Skincare serum product inspiration" loading="lazy" className="h-52 w-full object-cover" />
              <div className="p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#71856e]">Product inspiration</p>
                <h3 className="mt-2 text-lg font-semibold text-[#213a2d]">Explore skincare products</h3>
                <p className="mt-2 text-sm leading-6 text-[#69756a]">Check product ingredients and compare them with your skin preferences.</p>
                <button onClick={openAnalyze} className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-[#355c45]">Analyze a product <ArrowRight size={15} /></button>
              </div>
            </article>
            <article className="overflow-hidden rounded-3xl border border-[#e4e5da] bg-[#fffefa] shadow-sm">
              <img src="/images/Skincare Ingredients Still Life Infographic.png" alt="Skincare ingredients infographic" loading="lazy" className="h-52 w-full object-cover" />
              <div className="p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#71856e]">Ingredient guide</p>
                <h3 className="mt-2 text-lg font-semibold text-[#213a2d]">Learn about ingredients</h3>
                <p className="mt-2 text-sm leading-6 text-[#69756a]">Get familiar with common skincare ingredients and their uses.</p>
                <button onClick={openAnalyze} className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-[#355c45]">Explore analysis <ArrowRight size={15} /></button>
              </div>
            </article>
            <article className="overflow-hidden rounded-3xl border border-[#e4e5da] bg-[#fffefa] shadow-sm">
              <img src="/images/Warm Botanical Skincare Still Life.png" alt="Botanical skincare products and ingredients" loading="lazy" className="h-52 w-full object-cover" />
              <div className="p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#71856e]">Botanical skincare</p>
                <h3 className="mt-2 text-lg font-semibold text-[#213a2d]">A closer look at skincare</h3>
                <p className="mt-2 text-sm leading-6 text-[#69756a]">Explore a calm, botanical view of everyday skincare products.</p>
                <button onClick={openAnalyze} className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-[#355c45]">Check a product <ArrowRight size={15} /></button>
              </div>
            </article>
          </div>
        </div>
      </section>

      {/* AI skin analysis visual */}
      <section className="px-5 pb-14 lg:px-8 lg:pb-20">
        <div className="mx-auto grid max-w-7xl overflow-hidden rounded-[2rem] bg-[#e8eee4] md:grid-cols-2">
          <div className="flex flex-col justify-center p-7 sm:p-10 lg:p-14">
            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-[#58745a]">Designed around your profile</p>
            <h2 className="font-serif text-3xl leading-tight text-[#213a2d] sm:text-5xl">A clearer view of your skincare choices.</h2>
            <p className="mt-5 leading-7 text-[#5f6e60]">SkinSafe AI connects product ingredient information with your saved skin preferences and selected concerns to provide useful, understandable insights.</p>
            <button onClick={openAnalyze} className="mt-7 inline-flex w-fit items-center gap-2 rounded-full bg-[#244b38] px-6 py-3 font-semibold text-white hover:bg-[#173827]">Try product analysis <ArrowRight size={17} /></button>
          </div>
          <img
            src="/images/AI Skincare Analysis with Botanical Beauty-1.png"
            alt="AI skincare analysis concept with a natural beauty aesthetic"
            className="h-full min-h-[280px] w-full object-cover"
          />
        </div>
      </section>

      {/* Features */}
      <section id="features" className="px-5 py-16 lg:px-8 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <div className="mb-12 max-w-2xl">
            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-[#71856e]">Inside SkinSafe AI</p>
            <h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">Less guessing.<br /><span className="font-serif italic text-[#58745a]">More understanding.</span></h2>
            <p className="mt-5 max-w-xl leading-7 text-[#69756a]">Simple, useful skincare insights to help you make more informed choices about the products you use.</p>
          </div>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            <FeatureCard icon={<UserRound size={23} />} eyebrow="Personalization" title="Your skin profile" description="Save your skin type, sensitivity, concerns, and ingredients you want to avoid." />
            <FeatureCard icon={<FlaskConical size={23} />} eyebrow="Ingredient knowledge" title="Understand the label" description="Explore ingredient matches, their known functions, and when information needs review." />
            <FeatureCard icon={<ShieldCheck size={23} />} eyebrow="Awareness" title="Allergy & avoid-list checks" description="Flag ingredients that match your saved allergies or personal avoid-list." />
            <FeatureCard icon={<Heart size={23} />} eyebrow="Your concerns" title="Skin-focused analysis" description="Consider concerns such as acne, dryness, oiliness, redness, and sensitivity." />
            <FeatureCard icon={<ScanLine size={23} />} eyebrow="Product review" title="Photo or ingredient input" description="Start with a product photo and enter the ingredient list while automatic text extraction is being integrated." />
            <FeatureCard icon={<Stars size={23} />} eyebrow="Personalized matching" title="Recommendations" description="See sample product suggestions scored against your profile and selected concerns." />
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="bg-[#e9eee5] px-5 py-16 lg:px-8 lg:py-24">
        <div className="mx-auto max-w-7xl">
          <div className="mb-12 max-w-2xl">
            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-[#71856e]">A simple process</p>
            <h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">Your skincare check,<br /><span className="font-serif italic text-[#58745a]">step by step.</span></h2>
          </div>
          <div className="grid gap-5 md:grid-cols-3">
            <StepCard number="01" title="Tell us about your skin" description="Set up your skin type, sensitivity, concerns, and ingredients you avoid." />
            <StepCard number="02" title="Choose a product to check" description="Upload a photo and provide its ingredients for the current analysis workflow." />
            <StepCard number="03" title="Review your insights" description="Explore ingredient matches, potential conflicts, manual-review items, and recommendations." />
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-5 py-16 lg:px-8 lg:py-24">
        <div className="mx-auto max-w-7xl overflow-hidden rounded-[2rem] bg-[#244b38] p-8 text-white sm:p-12">
          <div className="grid gap-8 md:grid-cols-[1fr_auto] md:items-center">
            <div>
              <p className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-[#c6d8bf]">Start with your skin</p>
              <h2 className="max-w-2xl text-3xl font-semibold sm:text-5xl">Make your next skincare choice with more clarity.</h2>
              <p className="mt-4 max-w-xl leading-7 text-[#d4e1d4]">Create your profile and start exploring ingredient information with SkinSafe AI.</p>
            </div>
            <button onClick={openProfile} className="inline-flex items-center justify-center gap-2 rounded-full bg-[#e2ead8] px-7 py-4 font-semibold text-[#183b2d] transition hover:bg-white">Create my profile <ArrowRight size={17} /></button>
          </div>
        </div>
      </section>

      {/* About / disclaimer */}
      <section id="about" className="px-5 pb-16 lg:px-8">
        <div className="mx-auto grid max-w-7xl gap-6 md:grid-cols-2">
          <div className="rounded-3xl border border-[#e5e1d7] bg-white p-7">
            <div className="mb-4 flex items-center gap-3"><Leaf className="text-[#476b4d]" size={24} /><h2 className="text-xl font-semibold">About SkinSafe AI</h2></div>
            <p className="leading-7 text-[#69756a]">SkinSafe AI is a skincare ingredient-awareness project designed to make product ingredient information easier to understand and consider alongside a user's skin profile and preferences.</p>
          </div>
          <div className="rounded-3xl border border-[#e5d8c2] bg-[#f1e8d8] p-7">
            <div className="mb-4 flex items-center gap-3"><ShieldCheck className="text-[#6d604b]" size={24} /><h2 className="text-xl font-semibold text-[#40392f]">A helpful note</h2></div>
            <p className="leading-7 text-[#6b6254]">SkinSafe AI provides informational ingredient insights. It is not a medical diagnosis, does not guarantee a product is safe for an individual, and cannot predict personal reactions. If you have allergies or a skin condition, consult a qualified healthcare professional.</p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-[#dce2d8] bg-[#f1eee6] px-5 py-8 lg:px-8">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <button onClick={goHome} className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#244b38] text-white"><Leaf size={18} /></span>
            <span className="font-bold">SkinSafe AI</span>
          </button>
          <p className="text-sm text-[#778075]">Skincare ingredient awareness · © 2026 SkinSafe AI</p>
          <button onClick={openProfile} className="inline-flex items-center gap-1 text-sm font-semibold text-[#355c45]">Get started <ArrowRight size={15} /></button>
        </div>
      </footer>
    </main>
  );
}
