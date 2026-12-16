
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
  ShoppingBag,
  Sun,
  ArrowLeftRight,
} from "lucide-react";

const ANALYSIS_RETENTION_DAYS = 30;
const ANALYSIS_RETENTION_MS = ANALYSIS_RETENTION_DAYS * 24 * 60 * 60 * 1000;

function isWithinRetention(dateValue, now = Date.now()) {
  if (!dateValue) return false;
  const parsed = new Date(dateValue).getTime();
  if (Number.isNaN(parsed)) return false;
  return now - parsed <= ANALYSIS_RETENTION_MS;
}

function pruneLocalAnalysisHistory() {
  const savedHistory = JSON.parse(
    localStorage.getItem("analysisHistory") || "[]"
  );
  if (!Array.isArray(savedHistory)) return [];
  const now = Date.now();
  const retained = savedHistory.filter((item) =>
    isWithinRetention(item?.date || item?.created_at, now)
  );
  if (retained.length !== savedHistory.length) {
    localStorage.setItem("analysisHistory", JSON.stringify(retained));
  }
  return retained;
}

function Dashboard({ onAnalyze, onProfile, onEditProfile, onOpenHistory, onShop, onRoutine, onCompare, routineCount = 0 }) {
  const profile = JSON.parse(
    localStorage.getItem("skinProfile") || "{}"
  );

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [deletingId, setDeletingId] = useState(null);
  const [confirmDeleteKey, setConfirmDeleteKey] = useState(null);
  const [historyError, setHistoryError] = useState("");
  const [showAllHistory, setShowAllHistory] = useState(false);

  const getHistoryKey = (item, fallbackIndex = 0) =>
    item?.id !== undefined && item?.id !== null
      ? `${item.source || "item"}-${String(item.id)}`
      : `${item?.source || "local"}-${item?.date || item?.created_at || "unknown"}-${item?.productName || "product"}-${fallbackIndex}`;

  useEffect(() => {
    let isMounted = true;

    async function loadHistory() {
      try {
        if (!supabase) {
          const retainedHistory = pruneLocalAnalysisHistory().map((item, idx) => ({
            ...item,
            id: item.id ?? `local-${item.date || item.created_at || idx}-${idx}`,
            source: "local",
          }));
          if (isMounted) {
            setHistory(retainedHistory);
          }
          return;
        }

        const {
          data: { user },
          error: userError,
        } = await supabase.auth.getUser();

        if (userError) throw userError;

        // Signed-in users: delete analyses older than 30 days, then load remaining history.
        if (user) {
          const cutoffIso = new Date(
            Date.now() - ANALYSIS_RETENTION_MS
          ).toISOString();

          const { error: cleanupError } = await supabase
            .from("analysis_history")
            .delete()
            .eq("user_id", user.id)
            .lt("created_at", cutoffIso);

          if (cleanupError) {
            console.error("Could not prune expired analysis history:", cleanupError);
          }

          const { data, error } = await supabase
            .from("analysis_history")
            .select("id, product_name, category, ingredients, concerns, analysis_result, created_at")
            .eq("user_id", user.id)
            .gte("created_at", cutoffIso)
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
                source: "supabase",
              }))
            );
          }
        } else {
          // Guest users: keep using browser storage and prune entries older than 30 days.
          const retainedHistory = pruneLocalAnalysisHistory().map((item, idx) => ({
            ...item,
            id: item.id ?? `local-${item.date || item.created_at || idx}-${idx}`,
            source: "local",
          }));

          if (isMounted) {
            setHistory(retainedHistory);
          }
        }
      } catch (error) {
        console.error("Could not load analysis history:", error);

        // If Supabase cannot be reached, show local history (pruned to 30 days) as a fallback.
        try {
          const retainedHistory = pruneLocalAnalysisHistory().map((item, idx) => ({
            ...item,
            id: item.id ?? `local-${item.date || item.created_at || idx}-${idx}`,
            source: "local",
          }));

          if (isMounted) {
            setHistory(retainedHistory);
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

  function removeFromLocalHistory(item) {
    const savedHistory = JSON.parse(
      localStorage.getItem("analysisHistory") || "[]"
    );
    if (!Array.isArray(savedHistory)) return;
    const updatedHistory = savedHistory.filter((savedItem) => {
      if (item.id !== undefined && item.id !== null && savedItem?.id !== undefined && savedItem?.id !== null) {
        return String(savedItem.id) !== String(item.id);
      }
      return !(
        (savedItem?.date || savedItem?.created_at) === item.date &&
        (savedItem?.productName || savedItem?.product_name) === item.productName
      );
    });
    localStorage.setItem("analysisHistory", JSON.stringify(updatedHistory));
  }

  async function handleDeleteHistory(item, itemKey) {
    setHistoryError("");
    setDeletingId(itemKey);

    try {
      let user = null;
      if (supabase && item.source !== "local") {
        const {
          data: { user: authUser },
          error: userError,
        } = await supabase.auth.getUser();

        if (userError) throw userError;
        user = authUser;
      }

      if (user && supabase && item.source !== "local") {
        const { data: deletedRows, error } = await supabase
          .from("analysis_history")
          .delete()
          .eq("id", item.id)
          .eq("user_id", user.id)
          .select("id");

        if (error) throw error;
        if (!deletedRows || deletedRows.length === 0) {
          throw new Error(
            "Database permission prevented deletion (no matching row was deleted). Check Supabase DELETE policy on analysis_history."
          );
        }
      } else {
        removeFromLocalHistory(item);
      }

      setHistory((currentHistory) =>
        currentHistory.filter((savedItem, idx) => getHistoryKey(savedItem, idx) !== itemKey)
      );
      setConfirmDeleteKey(null);
    } catch (error) {
      console.error("Could not delete analysis history:", error);
      setHistoryError(
        error?.message || "Could not delete this analysis. Please try again."
      );
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <main className="min-h-screen text-[#263e30]">

      {/* Navigation */}
      <header className="sticky top-0 z-40 border-b border-white/60 bg-[#fffefa]/60 backdrop-blur-2xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">

          <div className="flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#244b38] text-white shadow-sm">
              <Leaf size={23} />
            </span>
            <div>
              <h1 className="text-lg font-bold">SkinSafe AI</h1>
              <p className="text-[10px] uppercase tracking-[0.2em] text-[#819080]">
                Ingredient intelligence
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {onRoutine && (
              <button
                onClick={onRoutine}
                className="glass-surface-soft flex items-center gap-2 rounded-full px-4 py-2.5 text-sm font-semibold text-[#244b38] transition hover:bg-white/80"
              >
                <Sun size={15} />
                <span>My Routine{routineCount > 0 ? ` (${routineCount})` : ""}</span>
              </button>
            )}
            {onShop && (
              <button
                onClick={onShop}
                className="glass-surface-soft flex items-center gap-2 rounded-full px-4 py-2.5 text-sm font-semibold text-[#244b38] transition hover:bg-white/80"
              >
                <ShoppingBag size={15} />
                <span>Shop</span>
              </button>
            )}
            <button
              onClick={onEditProfile}
              className="glass-surface-soft flex items-center gap-2 rounded-full px-4 py-2.5 text-sm font-semibold text-[#45634a] transition hover:bg-white/80"
            >
              <Pencil size={15} />
              <span className="hidden sm:inline">Edit Profile</span>
            </button>
          </div>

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
        <section className="relative mb-9 grid overflow-hidden rounded-[2rem] border border-white/20 bg-gradient-to-br from-[#183b2d] via-[#1f4736] to-[#244b38] shadow-xl md:grid-cols-2">

          <div className="pointer-events-none absolute -left-12 -top-12 h-56 w-56 rounded-full bg-[#a8c69f]/20 blur-3xl" />

          <div className="relative flex flex-col justify-center p-7 text-white sm:p-10 lg:p-12">

            <span className="glass-dark mb-5 flex w-fit items-center gap-2 rounded-full px-4 py-2 text-xs font-medium text-[#dce8d7]">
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
              className="mt-7 flex w-fit items-center gap-3 rounded-full bg-[#e4ebdc]/90 px-6 py-4 font-semibold text-[#244b38] shadow-lg backdrop-blur-md transition hover:bg-white"
            >
              <ScanLine size={19} />
              Analyze Product
              <ArrowRight size={17} />
            </button>

          </div>

          <div className="relative min-h-[260px] md:min-h-[390px]">
            <img
              src="/images/Natural Skincare Ingredients Still Life-3.png"
              alt="Natural skincare ingredients"
              className="absolute inset-0 h-full w-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-r from-[#244b38]/40 to-transparent" />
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
              onClick={onProfile}
              className="glass-surface group rounded-3xl p-6 text-left transition hover:-translate-y-1 hover:shadow-xl"
            >
              <span className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#f1eadd]/80 text-[#927453] backdrop-blur-md">
                <UserRound size={23} />
              </span>
              <h4 className="font-semibold text-lg">Build My Skin Profile</h4>
              <p className="mt-2 text-sm leading-6 text-[#7a877b]">
                View your skin type, sensitivity and saved preferences.
              </p>
              <span className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-[#476b4d]">
                Build My Skin Profile <ArrowRight size={16} />
              </span>
            </button>

            <button
              onClick={onCompare}
              className="glass-surface group rounded-3xl p-6 text-left transition hover:-translate-y-1 hover:shadow-xl"
            >
              <span className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e8eee4]/80 text-[#244b38] backdrop-blur-md">
                <ArrowLeftRight size={23} />
              </span>
              <h4 className="font-semibold text-lg">Compare Products</h4>
              <p className="mt-2 text-sm leading-6 text-[#7a877b]">
                Search two products and compare safety, actives, price and Gemini insights.
              </p>
              <span className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-[#476b4d]">
                Compare Products <ArrowRight size={16} />
              </span>
            </button>

            <div className="glass-surface rounded-3xl p-6 sm:col-span-2 lg:col-span-1">
              <span className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e8eee4]/80 text-[#476b4d] backdrop-blur-md">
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
        <section className="glass-surface mb-10 rounded-[2rem] p-6 sm:p-8">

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
              className="glass-surface-soft rounded-full p-3 text-[#476b4d] transition hover:bg-white/80"
              aria-label="Edit skin profile"
            >
              <Pencil size={17} />
            </button>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

            <div className="glass-surface-soft rounded-2xl p-5">
              <Droplets className="mb-3 text-[#58745a]" size={22} />
              <p className="text-sm text-[#849084]">Skin type</p>
              <p className="mt-1 font-semibold">
                {profile.skinType || "Not provided"}
              </p>
            </div>

            <div className="glass-surface-soft rounded-2xl p-5">
              <Heart className="mb-3 text-[#58745a]" size={22} />
              <p className="text-sm text-[#849084]">Sensitivity</p>
              <p className="mt-1 font-semibold">
                {profile.sensitivity || "Not provided"}
              </p>
            </div>

            <div className="glass-surface-soft rounded-2xl p-5">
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
                    className="rounded-full border border-white/60 bg-[#e8eee4]/75 px-4 py-2 text-xs font-medium text-[#476b4d] backdrop-blur-md"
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
              <p className="mt-1 text-xs text-[#849084]">
                Saved analyses are automatically deleted after 30 days.
              </p>
            </div>
            <Clock className="text-[#789075]" size={23} />
          </div>

          {historyError && (
            <div className="mb-4 flex items-center justify-between gap-3 rounded-2xl border border-[#e3c6c0] bg-[#fdf3f1] px-4 py-3 text-sm text-[#8a4136]">
              <span>{historyError}</span>
              <button
                type="button"
                onClick={() => setHistoryError("")}
                className="shrink-0 text-xs font-semibold underline"
              >
                Dismiss
              </button>
            </div>
          )}

          {historyLoading ? (
            <div className="glass-surface rounded-3xl px-6 py-8 text-center text-sm text-[#849084]">
              Loading your analysis history...
            </div>
          ) : history.length > 0 ? (
            <div className="space-y-3">
              {(showAllHistory ? history : history.slice(0, 4)).map((item, idx) => {
                const itemKey = getHistoryKey(item, idx);
                const isConfirming = confirmDeleteKey === itemKey;
                const isDeleting = deletingId === itemKey;

                return (
                <div
                  key={itemKey}
                  className="glass-surface flex flex-wrap items-center gap-2 rounded-2xl p-3 transition hover:border-[#9eaf98] hover:shadow-md"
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

                  {isConfirming ? (
                    <div className="flex shrink-0 items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => handleDeleteHistory(item, itemKey)}
                        disabled={isDeleting}
                        className="rounded-lg bg-[#9b3d32] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-[#7d2e25] disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {isDeleting ? "Deleting..." : "Confirm"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmDeleteKey(null)}
                        disabled={isDeleting}
                        className="rounded-lg border border-[#d6ddd1] bg-white px-2.5 py-1.5 text-xs font-medium text-[#526452] transition hover:bg-[#f3f5ef] disabled:opacity-50"
                      >
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <button
                      type="button"
                      onClick={() => {
                        setHistoryError("");
                        setConfirmDeleteKey(itemKey);
                      }}
                      disabled={isDeleting}
                      className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-[#9b6259] transition hover:bg-[#f8ece9] disabled:cursor-not-allowed disabled:opacity-50"
                      aria-label={`Delete analysis for ${item.productName || "Unnamed Product"}`}
                      title="Delete analysis"
                    >
                      <Trash2 size={18} />
                    </button>
                  )}
                </div>
                );
              })}

              {history.length > 4 && (
                <div className="pt-1 text-center">
                  <button
                    type="button"
                    onClick={() => setShowAllHistory((prev) => !prev)}
                    className="glass-surface-soft rounded-full px-4 py-2 text-xs font-semibold text-[#476b4d] transition hover:bg-white/80"
                  >
                    {showAllHistory
                      ? "Show fewer analyses"
                      : `View all ${history.length} analyses`}
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="glass-surface rounded-3xl border-dashed border-[#cbd6c5] px-6 py-10 text-center">
              <FlaskConical className="mx-auto mb-4 text-[#789075]" size={32} />
              <h4 className="font-semibold">Your history starts here</h4>
              <p className="mx-auto mt-2 max-w-sm text-sm leading-6 text-[#849084]">
                Your previous product analyses will appear here.
                Use Analyze Product above to check your first skincare product.
              </p>
            </div>
          )}
        </section>

        {/* Bottom Information */}
        <section className="glass-surface rounded-3xl bg-[#e8eee4]/60 p-6 sm:p-8">
          <div className="flex items-start gap-4">
            <span className="glass-surface-soft rounded-2xl p-3 text-[#476b4d]">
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
      <footer className="border-t border-white/60 bg-[#fffefa]/60 px-5 py-6 backdrop-blur-xl">
        <p className="text-center text-xs text-[#849084]">
          © 2026 SkinSafe AI · Skincare ingredient intelligence
        </p>
      </footer>

    </main>
  );
}

export default Dashboard;
