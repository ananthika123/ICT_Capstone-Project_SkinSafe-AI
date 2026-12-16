import { lazy, Suspense, useState, useEffect } from "react";
import { supabase } from "../lib/supabase";
import {
  ArrowLeftRight,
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

import SkinChatbot from "./components/SkinChatbot";
import { CompareTray } from "./components/ProductCompareModal";
import { normalizeProductItem } from "./utils/productNormalize";

const Auth = lazy(() => import("./Auth"));
const SkinProfile = lazy(() => import("./components/SkinProfile"));
const Dashboard = lazy(() => import("./components/Dashboard"));
const AnalyzeProduct = lazy(() => import("./components/AnalyzeProduct"));
const AnalysisResults = lazy(() => import("./components/AnalysisResults"));
const Shop = lazy(() => import("./components/Shop"));
const MyRoutine = lazy(() => import("./components/MyRoutine"));
const ComparePage = lazy(() => import("./components/ComparePage"));
const ProductCompareModal = lazy(() => import("./components/ProductCompareModal"));

function FeatureCard({ icon, eyebrow, title, description }) {
  return (
    <article className="glass-surface group rounded-3xl p-6 transition duration-300 hover:-translate-y-1 hover:shadow-xl">
      <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e7eee4]/80 text-[#355c45] backdrop-blur-md transition group-hover:bg-[#244b38] group-hover:text-white">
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
    <article className="glass-surface relative rounded-3xl p-6">
      <span className="mb-5 inline-flex h-11 w-11 items-center justify-center rounded-full bg-[#244b38] text-sm font-semibold text-white shadow-sm">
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
  const [showShop, setShowShop] = useState(false);
  const [showRoutine, setShowRoutine] = useState(false);
  const [showComparePage, setShowComparePage] = useState(false);
  const [shopReturnToDashboard, setShopReturnToDashboard] = useState(false);
  const [routineReturnToDashboard, setRoutineReturnToDashboard] = useState(false);
  const [compareReturnToDashboard, setCompareReturnToDashboard] = useState(false);
  const [currentProduct, setCurrentProduct] = useState(null);
  const [profileReturnToDashboard, setProfileReturnToDashboard] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [showAuth, setShowAuth] = useState(false);
  const [user, setUser] = useState(null);
  const [routineNotice, setRoutineNotice] = useState("");
  const [routine, setRoutine] = useState(() => {
    try {
      const parsed = JSON.parse(localStorage.getItem("skinSafeRoutine") || "null");
      if (parsed && Array.isArray(parsed.am) && Array.isArray(parsed.pm)) {
        return parsed;
      }
    } catch {
      // Fallback to empty routine shelves
    }
    return { am: [], pm: [] };
  });
  const [compareList, setCompareList] = useState([]);
  const [compareModalOpen, setCompareModalOpen] = useState(false);
  const [savedSkinProfile, setSavedSkinProfile] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("skinProfile") || "null");
    } catch {
      return null;
    }
  });

  // Load the signed-in user's profile from Supabase and keep a small
  // local cache for existing components that still read localStorage.
  const loadSkinProfile = async (currentUser) => {
    if (!supabase || !currentUser?.id) return null;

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
    if (!supabase) {
      return undefined;
    }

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
    if (supabase) {
      const { error } = await supabase.auth.signOut();
      if (error) {
        console.error("Logout error:", error);
        alert("Unable to log out. Please try again.");
        return;
      }
    }
    setUser(null);
    goHome();
  };

  const openProfile = () => {
    setShowProfile(true);
    setShowDashboard(false);
    setShowAnalyze(false);
    setShowResults(false);
    setShowShop(false);
    setShowRoutine(false);
    setShowComparePage(false);
    setProfileReturnToDashboard(false);
    setMobileMenuOpen(false);
  };

  const openEditProfile = () => {
    setShowProfile(true);
    setShowDashboard(false);
    setShowAnalyze(false);
    setShowResults(false);
    setShowShop(false);
    setShowRoutine(false);
    setShowComparePage(false);
    setProfileReturnToDashboard(true);
  };

  const goHome = () => {
    setShowProfile(false);
    setShowDashboard(false);
    setShowAnalyze(false);
    setShowResults(false);
    setShowShop(false);
    setShowRoutine(false);
    setShowComparePage(false);
    setCurrentProduct(null);
    setMobileMenuOpen(false);
  };

  const goDashboard = () => {
    setShowProfile(false);
    setShowDashboard(true);
    setShowAnalyze(false);
    setShowResults(false);
    setShowShop(false);
    setShowRoutine(false);
    setShowComparePage(false);
  };

  const openShop = (fromDashboard = false) => {
    setShopReturnToDashboard(Boolean(fromDashboard));
    setShowShop(true);
    setShowDashboard(false);
    setShowProfile(false);
    setShowAnalyze(false);
    setShowResults(false);
    setShowRoutine(false);
    setShowComparePage(false);
    setMobileMenuOpen(false);
  };

  const openRoutine = (fromDashboard = false) => {
    setRoutineReturnToDashboard(Boolean(fromDashboard));
    setShowRoutine(true);
    setShowDashboard(false);
    setShowProfile(false);
    setShowAnalyze(false);
    setShowResults(false);
    setShowShop(false);
    setShowComparePage(false);
    setMobileMenuOpen(false);
  };

  const openComparePage = (fromDashboard = false) => {
    setCompareReturnToDashboard(Boolean(fromDashboard));
    setShowComparePage(true);
    setShowDashboard(false);
    setShowProfile(false);
    setShowAnalyze(false);
    setShowResults(false);
    setShowShop(false);
    setShowRoutine(false);
    setMobileMenuOpen(false);
  };

  const persistRoutine = (nextRoutine) => {
    setRoutine(nextRoutine);
    try {
      localStorage.setItem("skinSafeRoutine", JSON.stringify(nextRoutine));
    } catch {
      // Ignore quota errors
    }
  };

  const showToast = (msg) => {
    setRoutineNotice(msg);
    setTimeout(() => setRoutineNotice((prev) => (prev === msg ? "" : prev)), 2600);
  };

  const handleAddToRoutine = (rawProduct, slot = "AM") => {
    const key = slot === "PM" ? "pm" : "am";
    const item = normalizeProductItem(rawProduct);
    const exists = (routine[key] || []).some(
      (p) => String(p.product_id) === String(item.product_id)
    );
    if (exists) {
      showToast(`${item.product_name} is already in your ${slot} routine.`);
      return;
    }
    const next = {
      ...routine,
      [key]: [...(routine[key] || []), item],
    };
    persistRoutine(next);
    showToast(`Added ${item.product_name} to ${slot} routine.`);
  };

  const handleMoveRoutineProduct = (rawProduct, toSlot) => {
    const fromKey = toSlot === "PM" ? "am" : "pm";
    const toKey = toSlot === "PM" ? "pm" : "am";
    const item = normalizeProductItem(rawProduct);
    const remainingFrom = (routine[fromKey] || []).filter(
      (p) => String(p.product_id) !== String(item.product_id)
    );
    const alreadyInTarget = (routine[toKey] || []).some(
      (p) => String(p.product_id) === String(item.product_id)
    );
    persistRoutine({
      ...routine,
      [fromKey]: remainingFrom,
      [toKey]: alreadyInTarget ? routine[toKey] : [...(routine[toKey] || []), item],
    });
  };

  const handleRemoveRoutineProduct = (rawProduct, slot) => {
    const key = slot === "PM" ? "pm" : "am";
    const pid = String(rawProduct?.product_id || rawProduct?.id || "");
    persistRoutine({
      ...routine,
      [key]: (routine[key] || []).filter((p) => String(p.product_id) !== pid),
    });
  };

  const handleClearRoutine = () => {
    persistRoutine({ am: [], pm: [] });
  };

  const handleToggleCompare = (rawProduct) => {
    const item = normalizeProductItem(rawProduct);
    setCompareList((prev) => {
      const exists = prev.some((p) => String(p.product_id) === String(item.product_id));
      if (exists) {
        return prev.filter((p) => String(p.product_id) !== String(item.product_id));
      }
      if (prev.length >= 2) {
        return [prev[1], item];
      }
      return [...prev, item];
    });
  };

  const handleRemoveCompare = (rawProduct) => {
    const pid = String(rawProduct?.product_id || rawProduct?.id || "");
    setCompareList((prev) => prev.filter((p) => String(p.product_id) !== pid));
  };

  const handleClearCompare = () => {
    setCompareList([]);
    setCompareModalOpen(false);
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
          productData.category &&
          productData.category !== "Not specified" &&
          productData.category !== "Any category"
            ? productData.category
            : null,
        fragrance_free: Boolean(productData.fragranceFree),
        max_budget: productData.maxBudget ? Number(productData.maxBudget) : null,
        top_n: 9,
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

      if (user && supabase) {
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
        // Guest users continue to use browser storage (pruned to last 30 days).
        const cutoff = Date.now() - 30 * 24 * 60 * 60 * 1000;
        let existingHistory = [];
        try {
          existingHistory = JSON.parse(localStorage.getItem("analysisHistory") || "[]");
          if (!Array.isArray(existingHistory)) existingHistory = [];
          existingHistory = existingHistory.filter((item) => {
            const ts = new Date(item?.date || item?.created_at || "").getTime();
            return !Number.isNaN(ts) && ts >= cutoff;
          });
        } catch {
          existingHistory = [];
        }

        try {
          localStorage.setItem(
            "analysisHistory",
            JSON.stringify([newAnalysis, ...existingHistory].slice(0, 10))
          );
        } catch {
          // Trim older history items if browser localStorage quota is full
          try {
            localStorage.setItem(
              "analysisHistory",
              JSON.stringify([newAnalysis].concat(existingHistory.slice(0, 2)))
            );
          } catch {
            // Keep results flowing even if browser storage is full
          }
        }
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

  const renderActivePage = () => {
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
          onAddToRoutine={handleAddToRoutine}
          onOpenRoutine={() => openRoutine(true)}
          onCompareToggle={handleToggleCompare}
          compareList={compareList}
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

    if (showRoutine) {
      return (
        <MyRoutine
          profile={savedSkinProfile || undefined}
          routine={routine}
          onAddProduct={handleAddToRoutine}
          onMoveProduct={handleMoveRoutineProduct}
          onRemoveProduct={handleRemoveRoutineProduct}
          onClearRoutine={handleClearRoutine}
          onBack={routineReturnToDashboard ? goDashboard : goHome}
          onCompareToggle={handleToggleCompare}
          compareList={compareList}
        />
      );
    }

    if (showComparePage) {
      return (
        <ComparePage
          profile={savedSkinProfile || undefined}
          initialProducts={compareList}
          onBack={compareReturnToDashboard ? goDashboard : goHome}
          onAddToRoutine={handleAddToRoutine}
        />
      );
    }

    if (showShop) {
      return (
        <Shop
          profile={savedSkinProfile || undefined}
          onBack={shopReturnToDashboard ? goDashboard : goHome}
          onAnalyze={handleProductAnalyze}
          onAddToRoutine={handleAddToRoutine}
          onCompareToggle={handleToggleCompare}
          compareList={compareList}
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
          onShop={() => openShop(true)}
          onRoutine={() => openRoutine(true)}
          onCompare={() => openComparePage(true)}
          routineCount={(routine?.am?.length || 0) + (routine?.pm?.length || 0)}
        />
      );
    }

    return (
      <main className="min-h-screen text-[#20382b]">
      {/* Navigation */}
      <header className="sticky top-0 z-50 border-b border-white/60 bg-[#f6f3eb]/65 backdrop-blur-2xl">
        <nav className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 lg:px-8">
          <button onClick={goHome} className="flex items-center gap-3 text-left">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#244b38] text-[#e8f0df] shadow-sm">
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
            <button onClick={() => openShop(false)} className="text-sm font-semibold text-[#244b38] hover:text-[#173827]">
              Shop
            </button>
            <button onClick={() => openRoutine(false)} className="text-sm font-semibold text-[#244b38] hover:text-[#173827]">
              My Routine
            </button>
            {user ? (
              <button onClick={handleLogout} className="glass-surface-soft rounded-full px-5 py-2.5 text-sm font-semibold text-[#244b38] transition hover:bg-white/80">
                Log out
              </button>
            ) : (
              <button onClick={() => setShowAuth(true)} className="glass-surface-soft rounded-full px-5 py-2.5 text-sm font-semibold text-[#244b38] transition hover:bg-white/80">
                Log in / Sign up
              </button>
            )}
          </div>

          <button
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="glass-surface-soft rounded-xl p-2 md:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? <X size={21} /> : <Menu size={21} />}
          </button>
        </nav>
        {mobileMenuOpen && (
          <div className="border-t border-white/60 bg-[#f6f3eb]/85 px-5 py-4 backdrop-blur-xl md:hidden">
            <div className="flex flex-col gap-4">
              <a onClick={() => setMobileMenuOpen(false)} href="#discover">Discover</a>
              <a onClick={() => setMobileMenuOpen(false)} href="#features">What we do</a>
              <a onClick={() => setMobileMenuOpen(false)} href="#how">How it works</a>
              <button onClick={() => openShop(false)} className="text-left font-semibold text-[#244b38]">Shop</button>
              <button onClick={() => openRoutine(false)} className="text-left font-semibold text-[#244b38]">My Routine</button>
              {user ? (
                <button onClick={handleLogout} className="glass-surface-soft rounded-xl px-4 py-3 text-left font-medium text-[#244b38]">Log out</button>
              ) : (
                <button onClick={() => { setMobileMenuOpen(false); setShowAuth(true); }} className="glass-surface-soft rounded-xl px-4 py-3 text-left font-medium text-[#244b38]">Log in / Sign up</button>
              )}
            </div>
          </div>
        )}
      </header>

      {/* New hero: full-width editorial style, scanner-led */}
      <section id="discover" className="relative overflow-hidden bg-gradient-to-br from-[#183b2d] via-[#1f4736] to-[#244b38] px-5 py-14 text-white sm:py-20 lg:px-8">
        <div className="pointer-events-none absolute -right-28 -top-36 h-[28rem] w-[28rem] rounded-full border border-[#66806d]/30" />
        <div className="pointer-events-none absolute -right-12 -top-20 h-[22rem] w-[22rem] rounded-full border border-[#66806d]/30" />
        <div className="pointer-events-none absolute -left-20 bottom-6 h-80 w-80 rounded-full bg-[#a8c69f]/15 blur-3xl" />
        <div className="pointer-events-none absolute right-10 top-28 h-72 w-72 rounded-full bg-[#88a17b]/25 blur-3xl" />
        <div className="relative mx-auto grid max-w-7xl gap-12 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
          <div>
            <div className="glass-dark mb-7 inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-medium tracking-wide text-[#dce9d8]">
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
            <div className="mt-8 flex flex-col flex-wrap gap-3 sm:flex-row">
              <button onClick={openAnalyze} className="inline-flex items-center justify-center gap-2 rounded-full bg-[#e2ead8]/90 px-6 py-4 font-semibold text-[#183b2d] shadow-lg backdrop-blur-md transition hover:bg-white">
                <ScanLine size={19} /> Analyze Product <ArrowRight size={17} />
              </button>
              <button onClick={openProfile} className="glass-dark inline-flex items-center justify-center gap-2 rounded-full px-6 py-4 font-medium text-white transition hover:bg-white/20">
                Build My Skin Profile
              </button>
              <button onClick={() => openComparePage(false)} className="glass-dark inline-flex items-center justify-center gap-2 rounded-full px-6 py-4 font-medium text-white transition hover:bg-white/20">
                <ArrowLeftRight size={18} /> Compare Products
              </button>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-3 text-sm text-[#d3dfd3]">
              <span className="flex items-center gap-2"><CheckCircle2 size={16} className="text-[#c9d9b9]" /> Personal profile</span>
              <span className="flex items-center gap-2"><CheckCircle2 size={16} className="text-[#c9d9b9]" /> Ingredient matching</span>
              <span className="flex items-center gap-2"><CheckCircle2 size={16} className="text-[#c9d9b9]" /> Product insights</span>
            </div>
          </div>

          {/* Feature-rich scanner panel */}
          <div className="relative mx-auto w-full max-w-xl">
            <div className="glass-dark rounded-[2rem] p-4 text-white sm:p-6">
              <div className="flex items-center justify-between border-b border-white/15 pb-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#c4d6bd]">SkinSafe product check</p>
                  <h2 className="mt-1 text-xl font-semibold">Ingredient scanner</h2>
                </div>
                <span className="rounded-full border border-white/20 bg-white/15 px-3 py-1.5 text-xs font-semibold text-[#e2ead8] backdrop-blur-md">AI assisted</span>
              </div>
              <div className="group mt-5 block w-full overflow-hidden rounded-3xl border border-white/20 bg-white/10 text-left backdrop-blur-md">
                <img
                  src="/images/Futuristic Skincare Ingredient Analysis-4.png"
                  alt="SkinSafe AI product ingredient scanning illustration"
                  className="h-48 w-full object-cover sm:h-56"
                />
                <div className="p-5 text-center">
                  <span className="text-lg font-semibold text-white">Check a skincare product</span>
                  <span className="mt-2 block text-sm leading-6 text-[#d3dfd3]">Upload a product photo or enter ingredients to begin your analysis.</span>
                </div>
              </div>
              <div className="mt-4 grid grid-cols-3 gap-2">
                <div className="rounded-2xl border border-white/15 bg-white/10 p-3 text-center backdrop-blur-md">
                  <ShieldCheck className="mx-auto mb-2 text-[#c9d9b9]" size={20} />
                  <span className="text-xs font-medium text-[#e8f0df]">Allergy checks</span>
                </div>
                <div className="rounded-2xl border border-white/15 bg-white/10 p-3 text-center backdrop-blur-md">
                  <Microscope className="mx-auto mb-2 text-[#c9d9b9]" size={20} />
                  <span className="text-xs font-medium text-[#e8f0df]">Ingredient info</span>
                </div>
                <div className="rounded-2xl border border-white/15 bg-white/10 p-3 text-center backdrop-blur-md">
                  <Stars className="mx-auto mb-2 text-[#c9d9b9]" size={20} />
                  <span className="text-xs font-medium text-[#e8f0df]">Skin matching</span>
                </div>
              </div>
            </div>
            <div className="glass-dark mt-4 flex items-start gap-3 rounded-2xl p-3.5 text-white sm:p-4">
              <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/15 text-[#c9d9b9]">
                <CircleAlert size={18} />
              </span>
              <div className="min-w-0">
                <p className="text-sm font-semibold">Personalized insights</p>
                <p className="mt-1 text-xs leading-5 text-[#d3dfd3]">
                  Analysis can be compared with your saved skin profile and preferences.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Trust / purpose strip */}
      <section className="px-5 py-8 lg:px-8">
        <div className="glass-surface mx-auto grid max-w-7xl gap-4 rounded-3xl p-6 sm:grid-cols-3 sm:p-8">
          <div className="flex items-center gap-3"><ShieldCheck className="text-[#476b4d]" size={23} /><span className="font-medium">Ingredient awareness</span></div>
          <div className="flex items-center gap-3"><UserRound className="text-[#476b4d]" size={23} /><span className="font-medium">Profile-based insights</span></div>
          <div className="flex items-center gap-3"><Heart className="text-[#476b4d]" size={23} /><span className="font-medium">Your preferences matter</span></div>
        </div>
      </section>

      {/* Visual discovery sections */}
      <section className="px-5 py-14 lg:px-8 lg:py-20">
        <div className="mx-auto grid max-w-7xl gap-8 lg:grid-cols-2">
          <article className="glass-surface overflow-hidden rounded-[2rem]">
            <img
              src="/images/Six Faces of Healthy Skin-2.png"
              alt="Different skin appearances and skin concern examples"
              className="h-64 w-full object-cover sm:h-80"
            />
            <div className="p-6 sm:p-8">
              <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#71856e]">Start with your skin</p>
              <h2 className="font-serif text-3xl text-[#213a2d] sm:text-4xl">Explore your skin concerns</h2>
              <p className="mt-3 leading-7 text-[#69756a]">Choose concerns such as acne, dryness, oiliness, pigmentation, redness, or sensitivity when you analyze a product.</p>
            </div>
          </article>

          <article className="glass-surface overflow-hidden rounded-[2rem]">
            <img
              src="/images/Natural Skincare Ingredients Still Life-3.png"
              alt="Skincare ingredient textures and botanical ingredients"
              className="h-64 w-full object-cover sm:h-80"
            />
            <div className="p-6 sm:p-8">
              <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#71856e]">Ingredient intelligence</p>
              <h2 className="font-serif text-3xl text-[#213a2d] sm:text-4xl">Know what is in your skincare</h2>
              <p className="mt-3 leading-7 text-[#69756a]">Explore ingredient names, commonly described functions, compatibility information, and ingredients that may need manual review.</p>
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
            <article className="glass-surface overflow-hidden rounded-3xl">
              <img src="/images/Four Skin Concerns Guide.png" alt="Guide to four common skin concerns" loading="lazy" className="h-52 w-full object-cover" />
              <div className="p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#71856e]">Skin awareness</p>
                <h3 className="mt-2 text-lg font-semibold text-[#213a2d]">Understand skin concerns</h3>
                <p className="mt-2 text-sm leading-6 text-[#69756a]">Learn about common skin concerns before creating your profile.</p>
              </div>
            </article>
            <article className="glass-surface overflow-hidden rounded-3xl">
              <img src="/images/Glowing Skincare Serum Moment.png" alt="Skincare serum product inspiration" loading="lazy" className="h-52 w-full object-cover" />
              <div className="p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#71856e]">Product inspiration</p>
                <h3 className="mt-2 text-lg font-semibold text-[#213a2d]">Explore skincare products</h3>
                <p className="mt-2 text-sm leading-6 text-[#69756a]">Check product ingredients and compare them with your skin preferences.</p>
              </div>
            </article>
            <article className="glass-surface overflow-hidden rounded-3xl">
              <img src="/images/Skincare Ingredients Still Life Infographic.png" alt="Skincare ingredients infographic" loading="lazy" className="h-52 w-full object-cover" />
              <div className="p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#71856e]">Ingredient guide</p>
                <h3 className="mt-2 text-lg font-semibold text-[#213a2d]">Learn about ingredients</h3>
                <p className="mt-2 text-sm leading-6 text-[#69756a]">Get familiar with common skincare ingredients and their uses.</p>
              </div>
            </article>
            <article className="glass-surface overflow-hidden rounded-3xl">
              <img src="/images/Warm Botanical Skincare Still Life.png" alt="Botanical skincare products and ingredients" loading="lazy" className="h-52 w-full object-cover" />
              <div className="p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#71856e]">Botanical skincare</p>
                <h3 className="mt-2 text-lg font-semibold text-[#213a2d]">A closer look at skincare</h3>
                <p className="mt-2 text-sm leading-6 text-[#69756a]">Explore a calm, botanical view of everyday skincare products.</p>
              </div>
            </article>
          </div>
        </div>
      </section>

      {/* AI skin analysis visual */}
      <section className="px-5 pb-14 lg:px-8 lg:pb-20">
        <div className="glass-surface mx-auto grid max-w-7xl overflow-hidden rounded-[2rem] md:grid-cols-2">
          <div className="flex flex-col justify-center p-7 sm:p-10 lg:p-14">
            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-[#58745a]">Designed around your profile</p>
            <h2 className="font-serif text-3xl leading-tight text-[#213a2d] sm:text-5xl">A clearer view of your skincare choices.</h2>
            <p className="mt-5 leading-7 text-[#5f6e60]">SkinSafe AI connects product ingredient information with your saved skin preferences and selected concerns to provide useful, understandable insights.</p>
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
      <section id="how" className="border-y border-white/50 bg-[#e9eee5]/55 px-5 py-16 backdrop-blur-md lg:px-8 lg:py-24">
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
        <div className="relative mx-auto max-w-7xl overflow-hidden rounded-[2rem] bg-gradient-to-br from-[#1e4231] to-[#244b38] p-8 text-white shadow-xl sm:p-12">
          <div className="pointer-events-none absolute -right-12 -top-12 h-56 w-56 rounded-full bg-[#a8c69f]/20 blur-3xl" />
          <div className="glass-dark relative rounded-2xl p-6 sm:p-8">
            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-[#c6d8bf]">Start with your skin</p>
            <h2 className="max-w-2xl text-3xl font-semibold sm:text-5xl">Make your next skincare choice with more clarity.</h2>
            <p className="mt-4 max-w-xl leading-7 text-[#d4e1d4]">Use the profile builder or ingredient scanner at the top of the page to get personalized insights with SkinSafe AI.</p>
          </div>
        </div>
      </section>

      {/* About / disclaimer */}
      <section id="about" className="px-5 pb-16 lg:px-8">
        <div className="mx-auto grid max-w-7xl gap-6 md:grid-cols-2">
          <div className="glass-surface rounded-3xl p-7">
            <div className="mb-4 flex items-center gap-3"><Leaf className="text-[#476b4d]" size={24} /><h2 className="text-xl font-semibold">About SkinSafe AI</h2></div>
            <p className="leading-7 text-[#69756a]">SkinSafe AI is a skincare ingredient-awareness project designed to make product ingredient information easier to understand and consider alongside a user's skin profile and preferences.</p>
          </div>
          <div className="rounded-3xl border border-white/60 bg-[#f1e8d8]/65 p-7 backdrop-blur-xl shadow-sm">
            <div className="mb-4 flex items-center gap-3"><ShieldCheck className="text-[#6d604b]" size={24} /><h2 className="text-xl font-semibold text-[#40392f]">A helpful note</h2></div>
            <p className="leading-7 text-[#6b6254]">SkinSafe AI provides informational ingredient insights. It is not a medical diagnosis, does not guarantee a product is safe for an individual, and cannot predict personal reactions. If you have allergies or a skin condition, consult a qualified healthcare professional.</p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/60 bg-[#f1eee6]/70 px-5 py-8 backdrop-blur-xl lg:px-8">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <button onClick={goHome} className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#244b38] text-white"><Leaf size={18} /></span>
            <span className="font-bold">SkinSafe AI</span>
          </button>
          <p className="text-sm text-[#778075]">Skincare ingredient awareness · © 2026 SkinSafe AI</p>
        </div>
      </footer>
    </main>
    );
  };

  return (
    <>
      <Suspense
        fallback={
          <div className="flex min-h-screen items-center justify-center text-sm font-medium text-[#355c45]">
            Loading SkinSafe AI...
          </div>
        }
      >
        {renderActivePage()}
      </Suspense>
      {routineNotice && (
        <div className="fixed left-1/2 top-5 z-50 -translate-x-1/2 rounded-full bg-[#244b38] px-4 py-2 text-xs font-semibold text-white shadow-lg">
          {routineNotice}
        </div>
      )}
      <CompareTray
        products={compareList}
        onRemove={handleRemoveCompare}
        onClear={handleClearCompare}
        onOpenCompare={() => setCompareModalOpen(true)}
      />
      {compareModalOpen && (
        <Suspense fallback={null}>
          <ProductCompareModal
            open={compareModalOpen}
            products={compareList}
            profile={savedSkinProfile || undefined}
            onClose={() => setCompareModalOpen(false)}
            onAddToRoutine={handleAddToRoutine}
          />
        </Suspense>
      )}
      <SkinChatbot
        skinProfile={savedSkinProfile}
        analysisContext={showResults ? currentProduct : null}
      />
    </>
  );
}
