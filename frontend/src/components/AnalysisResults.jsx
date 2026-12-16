import { useEffect, useMemo, useState } from "react";
import {
  ArrowLeft,
  AlertTriangle,
  CheckCircle2,
  FlaskConical,
  Heart,
  ShieldCheck,
  Sparkles,
  UserRound,
  Info,
  Camera,
  CircleHelp,
  ExternalLink,
  ArrowLeftRight,
  Sun,
  Moon,
} from "lucide-react";
import { buildOnlineStoreLinks } from "../utils/storeLinks";
import ProductImageBox from "./ProductImageBox";

const cn = (...classes) => classes.filter(Boolean).join(" ");

function asArray(value) {
  return Array.isArray(value) ? value : [];
}


function getAnalysisPayload(productData) {
  return productData?.analysisResult || productData?.analysis_result || productData?.result || {};
}


function getIngredientList(payload) {
  return asArray(
    payload?.ingredient_analysis ||
      payload?.ingredients_analysis ||
      payload?.analysis ||
      payload?.ingredient_results ||
      payload?.results
  );
}


function getRecommendations(payload) {
  return asArray(
    payload?.recommendations ||
      payload?.recommended_products ||
      payload?.product_recommendations
  );
}


function getWarnings(payload, ingredients) {
  const backendWarnings = asArray(payload?.warnings || payload?.warning_list || payload?.alerts);
  const derived = [];

  ingredients.forEach((item) => {
    const name = item?.matched_name || item?.matchedName || item?.ingredient || item?.input || item?.name || "Unknown ingredient";
    const status = String(item?.status || item?.match_status || "").toLowerCase();
    const manualReview = item?.manual_review === true || item?.manualReview === true || status === "unknown" || status.includes("review");
    const allergyConflict = item?.allergy_conflict === true || item?.allergyConflict === true;
    const avoidConflict = item?.avoid_list_conflict === true || item?.avoidListConflict === true;
    const harmfulSubstance = item?.harmful_substance === true;

    const conflictReasons = asArray(item?.conflict_reasons);
    const harmfulReasons = asArray(item?.harmful_reasons);
    const reasonSuffix = conflictReasons.length > 0 ? ` (${conflictReasons.join("; ")})` : "";

    if (allergyConflict) derived.push({ type: "allergy", ingredient: name, message: `${name} matches an allergy in your profile.${reasonSuffix}` });
    if (avoidConflict && !allergyConflict) derived.push({ type: "avoid", ingredient: name, message: `${name} matches an ingredient you chose to avoid.${reasonSuffix}` });
    if (harmfulSubstance) derived.push({ type: "harmful", ingredient: name, message: `${name} is flagged as a potentially harmful substance${harmfulReasons.length > 0 ? ` (${harmfulReasons.join("; ")})` : ""}. Safer alternatives are recommended below.` });
    if (manualReview) derived.push({ type: "review", ingredient: name, message: `${name} could not be confidently identified. Please review it manually.` });
  });

  const merged = [...backendWarnings, ...derived];
  const seen = new Set();
  return merged.filter((warning) => {
    const key = typeof warning === "string" ? warning : `${warning.type || warning.category}-${warning.ingredient || warning.name}-${warning.message || warning.description}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

function Badge({ children, tone = "neutral" }) {
  const tones = {
    neutral: "bg-stone-100 text-stone-600",
    good: "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-100",
    warning: "bg-amber-50 text-amber-700 ring-1 ring-amber-100",
    danger: "bg-rose-50 text-rose-700 ring-1 ring-rose-100",
    brand: "bg-[#edf2e8] text-[#526b46]",
  };
  return <span className={cn("inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium", tones[tone] || tones.neutral)}>{children}</span>;
}


function StatCard({ icon: Icon, label, value, detail, tone = "brand" }) {
  const iconTone = tone === "danger" ? "bg-rose-50/80 text-rose-600" : tone === "warning" ? "bg-amber-50/80 text-amber-600" : tone === "good" ? "bg-emerald-50/80 text-emerald-600" : "bg-[#edf2e8]/80 text-[#607650]";
  return (
    <div className="glass-surface rounded-2xl p-4 sm:p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm text-stone-500">{label}</p>
          <p className="mt-1 text-2xl font-semibold tracking-tight text-stone-800">{value}</p>
          {detail && <p className="mt-1 text-xs text-stone-500">{detail}</p>}
        </div>
        <div className={cn("rounded-xl p-2.5", iconTone)}><Icon size={20} /></div>
      </div>
    </div>
  );
}

function IngredientCard({ item }) {
  const inputName = item?.input || item?.input_name || item?.original_name || item?.ingredient || item?.name || "Ingredient";
  const matchedName = item?.matched_name || item?.matchedName || item?.canonical_name || item?.match || null;
  const confidence = item?.confidence;
  const status = String(item?.status || item?.match_status || "").toLowerCase();
  const allergyConflict = item?.allergy_conflict === true || item?.allergyConflict === true;
  const avoidConflict = item?.avoid_list_conflict === true || item?.avoidListConflict === true;
  const harmfulSubstance = item?.harmful_substance === true;
  const manualReview = item?.manual_review === true || item?.manualReview === true || status === "unknown" || status.includes("review");
  const functions = asArray(item?.functions || item?.ingredient_functions || item?.function);
  const concerns = asArray(item?.concerns || item?.related_concerns);
  const personalizedNotes = asArray(item?.personalized_notes);
  const conflictReasons = asArray(item?.conflict_reasons);
  const harmfulReasons = asArray(item?.harmful_reasons);
  const message = item?.message || item?.notes || "";
  const tone = allergyConflict || harmfulSubstance ? "danger" : avoidConflict ? "warning" : manualReview ? "warning" : matchedName ? "good" : "neutral";
  const label = allergyConflict ? "Allergy conflict" : avoidConflict ? "Avoid-list match" : harmfulSubstance ? "Harmful substance" : manualReview ? "Needs review" : matchedName ? "Matched" : "Not identified";

  return (
    <article className="glass-surface rounded-2xl p-4 sm:p-5 transition hover:shadow-md">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <h3 className="font-semibold text-stone-800">{inputName}</h3>
          {matchedName && matchedName.toLowerCase() !== inputName.toLowerCase() && <p className="mt-1 text-sm text-stone-500">Identified as <span className="font-medium text-stone-700">{matchedName}</span></p>}
        </div>
        <Badge tone={tone}>{label}</Badge>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        {functions.map((fn, i) => <Badge key={`${fn}-${i}`} tone="brand">{String(fn)}</Badge>)}
        {concerns.map((concern, i) => <Badge key={`${concern}-${i}`}>{String(concern)}</Badge>)}
      </div>

      {(allergyConflict || avoidConflict || harmfulSubstance || manualReview) && (
        <div className={cn("mt-3 rounded-xl p-3 text-sm", allergyConflict || harmfulSubstance ? "bg-rose-50 text-rose-700" : manualReview ? "bg-amber-50 text-amber-700" : "bg-orange-50 text-orange-700")}>
          <div className="flex gap-2">
            <AlertTriangle size={16} className="mt-0.5 shrink-0" />
            <div>
              <p>
                {allergyConflict
                  ? "This ingredient matches an allergy entered in your skin profile."
                  : avoidConflict
                    ? "This ingredient is included in your personal avoid-list."
                    : harmfulSubstance
                      ? "This ingredient is flagged as a potentially harmful cosmetic substance. Safer replacement products are recommended below."
                      : "This ingredient needs manual checking because the system could not confidently identify it."}
              </p>
              {(conflictReasons.length > 0 || harmfulReasons.length > 0) && (
                <p className="mt-1 text-xs font-medium">
                  {[...conflictReasons, ...harmfulReasons].join(" · ")}
                </p>
              )}
            </div>
          </div>
        </div>
      )}
      {message && !allergyConflict && !harmfulSubstance && !manualReview && <p className="mt-3 text-sm leading-6 text-stone-600">{String(message)}</p>}
      {personalizedNotes.length > 0 && (
        <ul className="mt-2 list-disc space-y-1 pl-5 text-xs leading-5 text-stone-600">
          {personalizedNotes.map((note, idx) => (
            <li key={`${note}-${idx}`}>{String(note)}</li>
          ))}
        </ul>
      )}
    </article>
  );
}

function formatList(values) {
  const unique = [];
  values.forEach((value) => {
    const text = typeof value === "string" ? value.trim() : "";
    if (text && !unique.some((item) => item.toLowerCase() === text.toLowerCase())) {
      unique.push(text);
    }
  });
  return unique;
}

function getBenefitText(functionName) {
  const name = String(functionName || "").toLowerCase();
  if (name.includes("moist") || name.includes("humect") || name.includes("emollient")) return "Helps moisturize and soften the skin";
  if (name.includes("exfol") || name.includes("bha") || name.includes("aha")) return "Helps remove buildup and improve the look of uneven texture";
  if (name.includes("bright") || name.includes("antioxid") || name.includes("skin conditioning")) return "Helps support brighter-looking and conditioned skin";
  if (name.includes("barrier") || name.includes("repair")) return "Helps support the skin moisture barrier";
  if (name.includes("clean")) return "Helps cleanse the skin";
  if (name.includes("spf") || name.includes("uv") || name.includes("sunscreen")) return "Provides UV protection";
  if (name.includes("preserv")) return "Helps maintain product freshness";
  if (name.includes("solvent") || name.includes("base")) return "Supports product formulation and ingredient distribution";
  return `Supports its ${String(functionName || "listed role")} role`;
}

function RecommendationCard({
  product,
  index,
  onCompareToggle,
  isCompared,
  onAddToRoutine,
}) {
  const title = product?.product_name || product?.productName || product?.name || product?.title || `Recommended product ${index + 1}`;
  const brand = product?.brand;
  const price = product?.price;
  const priceUsd = product?.price_usd;
  const priceSource = product?.price_source;
  const rawImageUrl = product?.image_url || product?.imageUrl;
  const rawUrl = product?.product_url || product?.url;
  const productUrl = /^https?:\/\//i.test(String(rawUrl || "")) ? rawUrl : "";
  const storeLinks = buildOnlineStoreLinks(title, brand);
  const detailsUrl = productUrl || storeLinks[0]?.href || "";
  const secondaryStores = productUrl ? storeLinks : storeLinks.slice(1);
  const score = product?.score;
  const reasons = asArray(product?.reasons || product?.match_reasons || product?.reason);
  const aiNote = product?.ai_note;
  const routineTip = product?.routine_tip;
  const sharedIngredients = asArray(product?.shared_ingredients);
  const keyIngredients = asArray(product?.ingredients);
  const warnings = asArray(product?.warnings);
  const productType = product?.category || product?.type;
  const dataSource = product?.source === "openbeautyfacts-india"
    ? "India Catalog"
    : product?.source === "openbeautyfacts-all"
      ? "Product Catalog"
      : "";

  return (
    <article className="glass-surface flex h-full flex-col overflow-hidden rounded-2xl transition hover:-translate-y-0.5 hover:shadow-lg">
      <div className="relative flex h-44 w-full items-center justify-center overflow-hidden border-b border-white/60 bg-white/40 p-3 backdrop-blur-md">
        <ProductImageBox
          src={rawImageUrl}
          alt={title}
          categoryLabel={productType}
          showLabel
        />
        {score !== undefined && (
          <div className="absolute right-2.5 top-2.5">
            <Badge tone="good">Match {score}</Badge>
          </div>
        )}
      </div>

      <div className="flex flex-1 flex-col p-4">
        <div className="min-w-0">
          <div className="mb-1.5 flex flex-wrap items-center gap-1.5">
            {productType && <Badge tone="brand">{productType}</Badge>}
            {typeof price === "number" ? (
              <Badge tone="good">
                ₹{price}{typeof priceUsd === "number" ? ` (~$${priceUsd})` : ""}
              </Badge>
            ) : (
              <Badge tone="neutral">Price unavailable</Badge>
            )}
          </div>
          <h3 className="line-clamp-2 font-semibold leading-snug text-stone-800">{title}</h3>
          {brand && <p className="mt-0.5 text-xs font-medium text-stone-500">{brand}</p>}
          {(priceSource || dataSource) && (
            <p className="mt-1 text-[11px] text-stone-400">
              {[priceSource ? `Price via ${priceSource}` : "", dataSource].filter(Boolean).join(" · ")}
            </p>
          )}
        </div>

        {reasons.length > 0 && (
          <div className="mt-3">
            <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-stone-500">Why it matches</p>
            <div className="flex flex-wrap gap-1.5">
              {reasons.slice(0, 4).map((reason, i) => (
                <Badge key={`${reason}-${i}`} tone="brand">{String(reason)}</Badge>
              ))}
            </div>
          </div>
        )}

        {(sharedIngredients.length > 0 || keyIngredients.length > 0) && (
          <p className="mt-2.5 line-clamp-2 text-xs leading-5 text-stone-600">
            <span className="font-medium text-stone-700">
              {sharedIngredients.length > 0 ? "Shared: " : "Key ingredients: "}
            </span>
            {(sharedIngredients.length > 0 ? sharedIngredients : keyIngredients).slice(0, 5).join(", ")}
          </p>
        )}

        {(aiNote || routineTip) && (
          <div className="mt-2.5 rounded-xl border border-white/70 bg-[#edf2e8]/65 p-2.5 text-xs text-[#2b4a36]">
            {aiNote && <p className="leading-5">{aiNote}</p>}
            {routineTip && (
              <p className="mt-1 font-medium text-[#3f5937]">Routine tip: {routineTip}</p>
            )}
          </div>
        )}

        {warnings.length > 0 && (
          <div className="mt-2.5 rounded-xl bg-amber-50 p-2.5 text-xs text-amber-700">
            <div className="flex gap-1.5">
              <AlertTriangle size={14} className="mt-0.5 shrink-0" />
              <span>{warnings.map((w) => typeof w === "string" ? w : w?.message || w?.description || JSON.stringify(w)).join("; ")}</span>
            </div>
          </div>
        )}

        {(detailsUrl || storeLinks.length > 0 || onCompareToggle || onAddToRoutine) && (
          <div className="mt-auto pt-3">
            {(onCompareToggle || onAddToRoutine) && (
              <div className="mb-2 flex flex-wrap items-center gap-1.5 border-t border-stone-100 pt-2.5">
                {onCompareToggle && (
                  <button
                    type="button"
                    onClick={() => onCompareToggle(product)}
                    className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                      isCompared
                        ? "bg-[#244b38] text-white"
                        : "border border-[#dce4d8] bg-white text-[#355c45] hover:bg-[#f7faf4]"
                    }`}
                  >
                    <ArrowLeftRight size={12} />
                    {isCompared ? "Comparing" : "Compare"}
                  </button>
                )}
                {onAddToRoutine && (
                  <>
                    <button
                      type="button"
                      onClick={() => onAddToRoutine(product, "AM")}
                      className="inline-flex items-center gap-1 rounded-lg bg-[#edf2e8] px-2 py-1 text-xs font-semibold text-[#3f5937] transition hover:bg-[#dfe8d7]"
                      title="Save to Morning (AM) routine"
                    >
                      <Sun size={11} /> + AM
                    </button>
                    <button
                      type="button"
                      onClick={() => onAddToRoutine(product, "PM")}
                      className="inline-flex items-center gap-1 rounded-lg bg-[#edf2e8] px-2 py-1 text-xs font-semibold text-[#3f5937] transition hover:bg-[#dfe8d7]"
                      title="Save to Evening (PM) routine"
                    >
                      <Moon size={11} /> + PM
                    </button>
                  </>
                )}
              </div>
            )}
            <div className="flex flex-wrap items-center gap-1.5 border-t border-stone-100 pt-2.5">
              {detailsUrl && (
                <a
                  href={detailsUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 rounded-lg bg-[#edf2e8] px-2.5 py-1.5 text-xs font-semibold text-[#3f5937] transition hover:bg-[#dfe8d7]"
                >
                  {productUrl ? "Product details" : "Shop online"}
                  <ExternalLink size={12} />
                </a>
              )}
              {secondaryStores.slice(0, 3).map((store) => (
                <a
                  key={store.label}
                  href={store.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-stone-50 px-2 py-1 text-[11px] font-medium text-stone-600 transition hover:border-[#b7c7ab] hover:bg-[#f7faf4] hover:text-[#355c45]"
                >
                  {store.label}
                  <ExternalLink size={10} />
                </a>
              ))}
            </div>
          </div>
        )}
      </div>
    </article>
  );
}

export default function AnalysisResults({
  productData = {},
  profile: propProfile,
  onBack,
  onBackToDashboard,
  onAddToRoutine,
  onOpenRoutine,
  onCompareToggle,
  compareList = [],
}) {
  const [recCategoryFilter, setRecCategoryFilter] = useState("All");
  const [recHideIncomplete, setRecHideIncomplete] = useState(false);
  const [recMaxBudget, setRecMaxBudget] = useState(
    productData?.maxBudget ? String(productData.maxBudget) : ""
  );
  const [aiEnhanced, setAiEnhanced] = useState({
    recommendations: null,
    summary: "",
  });
  const backHandler = onBack || onBackToDashboard;
  const concerns = asArray(productData.concerns);
  const category = productData.category || "Not specified";
  const payload = useMemo(() => getAnalysisPayload(productData), [productData]);
  const ingredients = useMemo(() => getIngredientList(payload), [payload]);
  const productFunctionSummary = payload?.product_function_summary || null;
  const similarProducts = useMemo(() => asArray(payload?.similar_products), [payload]);
  const datasetBenefits = useMemo(() => asArray(payload?.dataset_benefits), [payload]);
  const baseRecommendations = useMemo(() => getRecommendations(payload), [payload]);
  const recommendations = aiEnhanced.recommendations || baseRecommendations;
  const aiRoutineSummary = aiEnhanced.summary || payload?.ai_routine_summary || "";
  const availableRecCategories = useMemo(() => {
    const cats = new Set(
      recommendations.map((p) => p?.category || p?.type).filter(Boolean)
    );
    return ["All", ...Array.from(cats)];
  }, [recommendations]);
  const filteredRecommendations = useMemo(() => {
    const parsedBudget =
      recMaxBudget && Number(recMaxBudget) > 0 ? Number(recMaxBudget) : null;
    return recommendations.filter((product) => {
      const cat = product?.category || product?.type || "Unknown";
      if (recCategoryFilter !== "All" && cat !== recCategoryFilter) return false;
      if (recHideIncomplete && asArray(product?.warnings).length > 0) return false;
      if (
        parsedBudget !== null &&
        (typeof product?.price !== "number" || product.price > parsedBudget)
      ) {
        return false;
      }
      return true;
    });
  }, [recommendations, recCategoryFilter, recHideIncomplete, recMaxBudget]);
  const warnings = useMemo(() => getWarnings(payload, ingredients), [payload, ingredients]);
  const ingredientCount = ingredients.length;
  const matchedCount = ingredients.filter((item) => (item?.matched_name || item?.matchedName || item?.canonical_name) && !(item?.manual_review || item?.manualReview)).length;
  const reviewCount = ingredients.filter((item) => item?.manual_review === true || item?.manualReview === true || String(item?.status || "").toLowerCase() === "unknown").length;
  const conflictCount = ingredients.filter((item) => item?.allergy_conflict === true || item?.allergyConflict === true || item?.avoid_list_conflict === true || item?.avoidListConflict === true).length;
  const harmfulItems = ingredients.filter((item) => item?.harmful_substance === true);
  const harmfulCount = harmfulItems.length;
  const harmfulNames = formatList(
    harmfulItems.map((item) => item?.matched_name || item?.input || "Flagged substance")
  );
  const harmfulCategories = formatList(
    harmfulItems.flatMap((item) => asArray(item?.harmful_categories))
  );
  const keyIngredients = formatList(
    ingredients
      .filter((item) => item?.matched_name || item?.matchedName || item?.canonical_name)
      .map((item) => item?.matched_name || item?.matchedName || item?.canonical_name)
  ).slice(0, 8);
  const benefitRoles = formatList([
    productFunctionSummary?.primary_function,
    ...(asArray(productFunctionSummary?.secondary_functions)),
    ...ingredients.flatMap((item) => asArray(item?.functions || item?.ingredient_functions)),
  ]);
  const fallbackBenefits = formatList(benefitRoles.map(getBenefitText)).slice(0, 6);
  const productBenefits = datasetBenefits.length > 0 ? datasetBenefits.slice(0, 6) : fallbackBenefits;
  const ingredientConcerns = formatList([
    ...concerns,
    ...ingredients.flatMap((item) => [
      ...asArray(item?.concerns),
      ...asArray(item?.documented_concerns),
      ...asArray(item?.conflict_reasons),
    ]),
  ]).slice(0, 8);

  useEffect(() => {
    setAiEnhanced({ recommendations: null, summary: "" });
    if (baseRecommendations.length === 0 || payload?.ai_routine_summary) {
      return undefined;
    }
    let active = true;
    let savedProfile = propProfile || {};
    if (!propProfile) {
      try {
        savedProfile = JSON.parse(localStorage.getItem("skinProfile") || "{}");
      } catch {
        savedProfile = {};
      }
    }

    fetch("http://127.0.0.1:8000/recommendations/enhance", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        skin_profile: {
          skin_type: savedProfile?.skinType || savedProfile?.skin_type || "",
          concerns,
          allergies: savedProfile?.allergies || "",
          avoid_ingredients: savedProfile?.avoidIngredients || "",
        },
        analyzed_ingredients: ingredients.slice(0, 20),
        recommendations: baseRecommendations,
        top_n: 9,
      }),
    })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!active || !data) return;
        if (Array.isArray(data.recommendations) && data.recommendations.length > 0) {
          setAiEnhanced({
            recommendations: data.recommendations,
            summary: data.ai_routine_summary || "",
          });
        }
      })
      .catch(() => {
        // Non-blocking AI enhancement; keep deterministic recommendations on failure
      });

    return () => {
      active = false;
    };
  }, [baseRecommendations, payload?.ai_routine_summary]);

  const generatedImageUrl = useMemo(() => {
    if (productData.imagePreview || !productData.image) return "";
    return URL.createObjectURL(productData.image);
  }, [productData.image, productData.imagePreview]);

  useEffect(() => {
    if (!generatedImageUrl) return undefined;
    return () => URL.revokeObjectURL(generatedImageUrl);
  }, [generatedImageUrl]);

  const imageUrl = productData.imagePreview || generatedImageUrl;

  let profile = propProfile || {};
  if (!propProfile) {
    try { profile = JSON.parse(localStorage.getItem("skinProfile") || "{}"); }
    catch { profile = {}; }
  }
  const profileName = profile.name || "User";
  const skinType = profile.skinType || profile.skin_type || "Not specified";
  const sensitivity = profile.sensitivity || "Not specified";
  const combinedAvoid = [profile.allergies, profile.avoidIngredients || profile.avoid_ingredients]
    .filter(Boolean)
    .join(", ");
  const allergies = combinedAvoid || "Not provided";
  const productName = productData.productName || productData.product_name || productData.name || "Product analysis";

  const conclusionSummary = useMemo(() => {
    if (conflictCount > 0 || harmfulCount > 0) {
      const reasonsParts = [];
      if (conflictCount > 0) {
        reasonsParts.push(
          `${conflictCount} profile conflict${conflictCount === 1 ? "" : "s"}`
        );
      }
      if (harmfulCount > 0) {
        const listPreview = harmfulNames.slice(0, 3).join(", ");
        const catPreview = harmfulCategories.length > 0 ? ` (${harmfulCategories.slice(0, 2).join(", ")})` : "";
        reasonsParts.push(
          `${harmfulCount} harmful substance${harmfulCount === 1 ? "" : "s"}: ${listPreview}${catPreview}`
        );
      }
      return {
        tone: "danger",
        badge: harmfulCount > 0 ? "Harmful substance detected" : "Not recommended for your profile",
        headline:
          harmfulCount > 0
            ? "Harmful substance detected — switch to a safer alternative"
            : "Profile conflict detected in this formula",
        detail: `Flagged ${reasonsParts.join(" and ")}. All recommended products below exclude ${harmfulCount > 0 ? "these harmful substances" : "your profile conflicts"} and match your skin profile.`,
      };
    }
    if (ingredientCount === 0) {
      return {
        tone: "warning",
        badge: "Insufficient ingredients",
        headline: "Unable to draw a formula conclusion",
        detail: "No ingredients were available for analysis. Add or extract the full ingredient list to evaluate suitability.",
      };
    }
    if (reviewCount > matchedCount) {
      return {
        tone: "warning",
        badge: "Needs manual review",
        headline: "Several ingredients need manual verification",
        detail: `${matchedCount} of ${ingredientCount} ingredients were identified with no allergy conflicts found, while ${reviewCount} could not be confidently matched.`,
      };
    }
    const leadMatch = similarProducts[0];
    const benefitNote = productBenefits[0] ? ` Key takeaway: ${productBenefits[0]}.` : "";
    const matchNote = leadMatch?.product_name
      ? ` Closest product match: ${leadMatch.brand ? `${leadMatch.brand} ` : ""}${leadMatch.product_name} (${leadMatch.similarity}% match).`
      : "";
    return {
      tone: "good",
      badge: "Suitable for your profile",
      headline: "No allergy or avoid-list conflicts detected",
      detail: `All ${matchedCount} identified ingredient${matchedCount === 1 ? "" : "s"} passed your profile checks (${skinType} skin).${benefitNote}${matchNote}`,
    };
  }, [conflictCount, harmfulCount, harmfulNames, harmfulCategories, ingredientCount, reviewCount, matchedCount, similarProducts, productBenefits, skinType]);

  return (
    <main className="min-h-screen px-4 py-6 sm:px-8 sm:py-10">
      <div className="mx-auto max-w-6xl">
        <button type="button" onClick={backHandler} className="glass-surface-soft mb-5 inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium text-[#536849] transition hover:bg-white/80"><ArrowLeft size={18}/> Back</button>

        <header className="relative mb-7 overflow-hidden rounded-3xl border border-white/20 bg-gradient-to-br from-[#1f4433] via-[#355c45] to-[#567454] p-6 text-white shadow-xl sm:p-8">
          <div className="absolute -right-10 -top-16 h-56 w-56 rounded-full bg-white/15 blur-2xl" />
          <div className="relative flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="glass-dark mb-3 inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium"><Sparkles size={14}/> SkinSafe AI · Personalized insights</div>
              <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Your product insights</h1>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-white/85">Understand the ingredients, spot profile conflicts, and explore recommendations matched to your skin preferences.</p>
            </div>
            <div className="glass-dark flex items-center gap-3 rounded-2xl p-4"><ShieldCheck size={28}/><div><p className="font-semibold">Skin-aware analysis</p><p className="text-xs text-white/75">Based on your saved profile</p></div></div>
          </div>
        </header>

        <section className="mb-6 grid gap-5 md:grid-cols-[260px_1fr]">
          <div className="glass-surface flex min-h-[240px] items-center justify-center overflow-hidden rounded-2xl p-4">
            {imageUrl ? <img src={imageUrl} alt="Uploaded product" className="max-h-64 w-full object-contain"/> : <div className="flex flex-col items-center gap-3 text-stone-400"><Camera size={42}/><p className="text-sm">Manual ingredient test</p></div>}
          </div>
          <div className="glass-surface rounded-2xl p-5 sm:p-6">
            <div className="flex flex-wrap items-center gap-2"><Badge tone="brand">{category}</Badge><Badge tone="neutral">{concerns.length} concern{concerns.length === 1 ? "" : "s"} selected</Badge></div>
            <h2 className="mt-3 text-xl font-semibold text-stone-800">{productName}</h2>
            {concerns.length > 0 && <div className="mt-4 flex flex-wrap gap-2">{concerns.map((c, i) => <Badge key={`${c}-${i}`} tone="brand">{c}</Badge>)}</div>}
            <div className="mt-5 grid gap-3 sm:grid-cols-3">
              <div className="glass-surface-soft rounded-xl p-3"><p className="text-xs text-stone-500">Skin type</p><p className="mt-1 font-medium capitalize text-stone-800">{skinType}</p></div>
              <div className="glass-surface-soft rounded-xl p-3"><p className="text-xs text-stone-500">Sensitivity</p><p className="mt-1 font-medium text-stone-800">{sensitivity}</p></div>
              <div className="glass-surface-soft rounded-xl p-3"><p className="text-xs text-stone-500">Avoid list</p><p className="mt-1 truncate font-medium text-stone-800" title={allergies}>{allergies}</p></div>
            </div>
            {(onAddToRoutine || onCompareToggle) && (
              <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-white/60 pt-4">
                {(() => {
                  const analyzedItem = {
                    product_id: `analyzed-${String(productName).toLowerCase().replace(/[^a-z0-9]+/g, "-")}`,
                    product_name: productName,
                    category,
                    ingredients:
                      Array.isArray(productData?.ingredients) && productData.ingredients.length > 0
                        ? productData.ingredients
                        : ingredients.map((i) => i?.matched_name || i?.input).filter(Boolean),
                    image_url: imageUrl || null,
                  };
                  const isCompared = compareList.some(
                    (c) => String(c?.product_id || c?.id) === analyzedItem.product_id
                  );
                  return (
                    <>
                      {onAddToRoutine && (
                        <>
                          <button
                            type="button"
                            onClick={() => onAddToRoutine(analyzedItem, "AM")}
                            className="inline-flex items-center gap-1.5 rounded-xl bg-[#edf2e8] px-3 py-1.5 text-xs font-semibold text-[#3f5937] transition hover:bg-[#dfe8d7]"
                          >
                            <Sun size={13} /> Save to AM Routine
                          </button>
                          <button
                            type="button"
                            onClick={() => onAddToRoutine(analyzedItem, "PM")}
                            className="inline-flex items-center gap-1.5 rounded-xl bg-[#244b38] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-[#173827]"
                          >
                            <Moon size={13} /> Save to PM Routine
                          </button>
                        </>
                      )}
                      {onCompareToggle && (
                        <button
                          type="button"
                          onClick={() => onCompareToggle(analyzedItem)}
                          className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                            isCompared
                              ? "bg-[#244b38] text-white"
                              : "border border-[#dce4d8] bg-white/80 text-[#355c45] hover:bg-white"
                          }`}
                        >
                          <ArrowLeftRight size={13} /> {isCompared ? "Comparing" : "Compare"}
                        </button>
                      )}
                      {onOpenRoutine && (
                        <button
                          type="button"
                          onClick={onOpenRoutine}
                          className="ml-auto text-xs font-semibold text-[#3f5937] hover:underline"
                        >
                          View My Routine →
                        </button>
                      )}
                    </>
                  );
                })()}
              </div>
            )}
          </div>
        </section>

        {productFunctionSummary?.primary_function && (
          <section className="glass-surface mb-7 rounded-2xl p-5 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">
                  Product Role Summary
                </p>
                <h2 className="mt-1 text-xl font-semibold text-stone-800">
                  Primary role: {productFunctionSummary.primary_function}
                </h2>
                {asArray(productFunctionSummary.secondary_functions).length > 0 && (
                  <p className="mt-1 text-sm text-stone-600">
                    Secondary roles: {productFunctionSummary.secondary_functions.join(", ")}
                  </p>
                )}
              </div>
              <Badge tone="brand">
                {productFunctionSummary.ingredients_with_functions || 0}/{productFunctionSummary.matched_count || ingredientCount} ingredients identified
              </Badge>
            </div>
            {asArray(productFunctionSummary.function_breakdown).length > 0 && (
              <div className="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                {productFunctionSummary.function_breakdown.slice(0, 6).map((entry) => (
                  <div key={entry.role} className="rounded-xl bg-[#f7f8f4] p-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-[#3f5937]">{entry.role}</span>
                      <Badge tone="neutral">{entry.count}</Badge>
                    </div>
                    {asArray(entry.ingredients).length > 0 && (
                      <p className="mt-1.5 text-xs text-stone-500">
                        {entry.ingredients.join(", ")}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        <section className="mb-7 grid gap-4 md:grid-cols-3">
          <article className="glass-surface rounded-2xl p-5">
            <div className="mb-3 flex items-center gap-3">
              <div className="rounded-xl bg-[#edf2e8] p-2.5 text-[#627a52]"><Sparkles size={20}/></div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">Benefits of use</p>
                <h2 className="mt-0.5 font-semibold text-stone-800">What this product may help with</h2>
              </div>
            </div>
            {productBenefits.length > 0 ? (
              <ul className="space-y-2 text-sm leading-6 text-stone-600">
                {productBenefits.map((benefit) => <li key={benefit} className="flex gap-2"><CheckCircle2 size={16} className="mt-1 shrink-0 text-[#718365]"/><span>{benefit}</span></li>)}
              </ul>
            ) : (
              <p className="text-sm leading-6 text-stone-500">Benefits will appear when more ingredient details are available.</p>
            )}
          </article>

          <article className="glass-surface rounded-2xl p-5">
            <div className="mb-3 flex items-center gap-3">
              <div className="rounded-xl bg-[#edf2e8]/80 p-2.5 text-[#627a52]"><FlaskConical size={20}/></div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">Key ingredients</p>
                <h2 className="mt-0.5 font-semibold text-stone-800">Main ingredients identified</h2>
              </div>
            </div>
            {keyIngredients.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {keyIngredients.map((ingredient) => <Badge key={ingredient} tone="brand">{ingredient}</Badge>)}
              </div>
            ) : (
              <p className="text-sm leading-6 text-stone-500">No confidently matched ingredients were found.</p>
            )}
          </article>

          <article className="glass-surface rounded-2xl p-5">
            <div className="mb-3 flex items-center gap-3">
              <div className="rounded-xl bg-amber-50/80 p-2.5 text-amber-600"><Heart size={20}/></div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">Skin concerns</p>
                <h2 className="mt-0.5 font-semibold text-stone-800">What to keep in mind</h2>
              </div>
            </div>
            {ingredientConcerns.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {ingredientConcerns.map((concernName) => <Badge key={concernName} tone={String(concernName).toLowerCase().includes("allerg") || String(concernName).toLowerCase().includes("irrit") ? "warning" : "neutral"}>{concernName}</Badge>)}
              </div>
            ) : (
              <p className="text-sm leading-6 text-stone-500">No specific concern flags were identified in this product.</p>
            )}
          </article>
        </section>

        {ingredientCount > 0 ? (
          <>
            <section className="mb-7 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard icon={FlaskConical} label="Ingredients checked" value={ingredientCount} detail="Total items reviewed"/>
              <StatCard icon={CheckCircle2} label="Matched" value={matchedCount} detail="Recognized ingredients" tone="good"/>
              <StatCard icon={CircleHelp} label="Needs review" value={reviewCount} detail="Unclear or unfamiliar names" tone="warning"/>
              <StatCard icon={AlertTriangle} label="Profile conflicts" value={conflictCount} detail="Allergy or avoid-list flags" tone="danger"/>
            </section>

            <section className="mb-8">
              <div className="mb-4 flex items-end justify-between gap-3"><div><p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">Ingredient breakdown</p><h2 className="mt-1 text-xl font-semibold text-stone-800">Know what's in your product</h2></div><Badge>{ingredientCount} items</Badge></div>
              <div className="grid gap-3 md:grid-cols-2">{ingredients.map((item, i) => <IngredientCard key={`${item?.input || item?.ingredient || item?.name || "ingredient"}-${i}`} item={item}/>)}</div>
            </section>
          </>
        ) : (
          <section className="mb-8 rounded-2xl border border-amber-200 bg-amber-50 p-5 text-amber-800"><div className="flex gap-3"><Info size={20} className="shrink-0"/><div><h2 className="font-semibold">Ingredient analysis not available</h2><p className="mt-1 text-sm">No ingredient details are available for this product yet.</p></div></div></section>
        )}

        <section className="glass-surface mb-8 rounded-2xl p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex items-start gap-3">
              <div
                className={cn(
                  "rounded-xl p-2.5",
                  conclusionSummary.tone === "danger"
                    ? "bg-rose-50 text-rose-600"
                    : conclusionSummary.tone === "warning"
                      ? "bg-amber-50 text-amber-600"
                      : "bg-emerald-50 text-emerald-600"
                )}
              >
                {conclusionSummary.tone === "good" ? <ShieldCheck size={22} /> : <AlertTriangle size={22} />}
              </div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">Conclusion</p>
                <h2 className="mt-1 text-xl font-semibold text-stone-800">{conclusionSummary.headline}</h2>
                <p className="mt-2 text-sm leading-6 text-stone-600">{conclusionSummary.detail}</p>
              </div>
            </div>
            <Badge tone={conclusionSummary.tone}>{conclusionSummary.badge}</Badge>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl bg-[#f7f8f4] p-3">
              <p className="text-xs text-stone-500">Formula check</p>
              <p className="mt-1 text-sm font-semibold text-stone-800">
                {conflictCount === 0 && harmfulCount === 0
                  ? "0 conflicts or harmful flags"
                  : `${conflictCount} conflict${conflictCount === 1 ? "" : "s"} · ${harmfulCount} harmful`}
              </p>
            </div>
            <div className="rounded-xl bg-[#f7f8f4] p-3">
              <p className="text-xs text-stone-500">Primary role</p>
              <p className="mt-1 text-sm font-semibold text-stone-800">
                {productFunctionSummary?.primary_function || category}
              </p>
            </div>
            <div className="rounded-xl bg-[#f7f8f4] p-3">
              <p className="text-xs text-stone-500">Next step</p>
              <p className="mt-1 text-sm font-semibold text-stone-800">
                {filteredRecommendations.length > 0
                  ? `Compare ${filteredRecommendations.length} matched option${filteredRecommendations.length === 1 ? "" : "s"} below`
                  : "Adjust filters below to view alternatives"}
              </p>
            </div>
          </div>
        </section>

        <section className="mb-8">
          <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">
                {harmfulCount > 0 || conflictCount > 0 ? "Safer replacements" : "Personalized suggestions"}
              </p>
              <h2 className="mt-1 text-xl font-semibold text-stone-800">
                {harmfulCount > 0
                  ? "Safer alternative products without harmful substances"
                  : conflictCount > 0
                    ? "Alternative products without your flagged conflicts"
                    : "Recommendations for your profile"}
              </h2>
              {harmfulCount > 0 && (
                <p className="mt-1 text-xs text-[#69756a]">
                  Automatically filtered to exclude {harmfulCategories.join(", ")} and high-risk cosmetic toxins.
                </p>
              )}
              {aiRoutineSummary && (
                <p className="mt-2 max-w-3xl text-sm leading-6 text-[#3f5937]">{aiRoutineSummary}</p>
              )}
            </div>
            <Badge tone="brand">{filteredRecommendations.length} suggestions</Badge>
          </div>

          {recommendations.length > 0 && (
            <div className="glass-surface mb-4 flex flex-wrap items-center gap-3 rounded-2xl p-3.5">
              <div className="flex items-center gap-2 text-xs font-medium text-stone-600">
                <span>Category:</span>
                <select
                  value={recCategoryFilter}
                  onChange={(e) => setRecCategoryFilter(e.target.value)}
                  className="rounded-lg border border-stone-200 bg-stone-50 px-2.5 py-1.5 text-xs text-stone-700 outline-none"
                >
                  {availableRecCategories.map((cat) => (
                    <option key={cat} value={cat}>{cat}</option>
                  ))}
                </select>
              </div>

              <div className="flex items-center gap-2 text-xs font-medium text-stone-600">
                <span>Max budget:</span>
                <input
                  type="number"
                  min="1"
                  step="any"
                  value={recMaxBudget}
                  onChange={(e) => setRecMaxBudget(e.target.value)}
                  placeholder="Any"
                  className="w-24 rounded-lg border border-stone-200 bg-stone-50 px-2.5 py-1.5 text-xs text-stone-700 outline-none"
                />
              </div>

              <label className="flex cursor-pointer items-center gap-2 text-xs text-stone-600">
                <input
                  type="checkbox"
                  checked={recHideIncomplete}
                  onChange={(e) => setRecHideIncomplete(e.target.checked)}
                  className="rounded border-stone-300"
                />
                Hide items with missing data warnings
              </label>
            </div>
          )}

          {filteredRecommendations.length > 0 ? (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {filteredRecommendations.map((product, i) => {
                const pid = String(product?.product_id || product?.id || "");
                const isCompared = compareList.some(
                  (c) => String(c?.product_id || c?.id || "") === pid
                );
                return (
                  <RecommendationCard
                    key={pid || `${product?.name || product?.product_name}-${i}`}
                    product={product}
                    index={i}
                    onCompareToggle={onCompareToggle}
                    isCompared={isCompared}
                    onAddToRoutine={onAddToRoutine}
                  />
                );
              })}
            </div>
          ) : (
            <div className="rounded-2xl border border-stone-200 bg-white p-5 text-sm text-stone-500">
              No product recommendations match your current filter selection.
            </div>
          )}
        </section>

        <section className="glass-surface mb-8 rounded-2xl p-5 sm:p-6">
          <div className="mb-4 flex items-center gap-3"><div className="rounded-xl bg-amber-50/80 p-2.5 text-amber-600"><AlertTriangle size={20}/></div><div><h2 className="font-semibold text-stone-800">Warnings & manual review</h2><p className="text-sm text-stone-500">Items that may need extra attention</p></div></div>
          {warnings.length > 0 ? <div className="space-y-2">{warnings.map((warning, i) => <div key={`warning-${i}`} className="rounded-xl bg-amber-50/85 p-3 text-sm text-amber-800">{typeof warning === "string" ? warning : warning?.message || warning?.description || `${warning?.ingredient || warning?.name || "Ingredient"}: ${warning?.type || warning?.category || "Review needed"}`}</div>)}</div> : <div className="rounded-xl bg-emerald-50/85 p-3 text-sm text-emerald-700"><div className="flex items-center gap-2"><CheckCircle2 size={17}/>No extra warnings found.</div><p className="mt-1 text-emerald-700/80">Any ingredient-level flags are shown on their individual cards above.</p></div>}
        </section>

        <section className="glass-surface mb-8 rounded-2xl p-5 sm:p-6">
          <div className="mb-4 flex items-center gap-3"><div className="rounded-xl bg-[#edf2e8]/80 p-2.5 text-[#627a52]"><UserRound size={20}/></div><div><h2 className="font-semibold text-stone-800">Your skin profile</h2><p className="text-sm text-stone-500">Profile used to personalize this analysis</p></div></div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><div className="glass-surface-soft rounded-xl p-3"><p className="text-xs text-stone-500">Name</p><p className="mt-1 font-medium text-stone-800">{profileName}</p></div><div className="glass-surface-soft rounded-xl p-3"><p className="text-xs text-stone-500">Skin type</p><p className="mt-1 font-medium capitalize text-stone-800">{skinType}</p></div><div className="glass-surface-soft rounded-xl p-3"><p className="text-xs text-stone-500">Sensitivity</p><p className="mt-1 font-medium text-stone-800">{sensitivity}</p></div><div className="glass-surface-soft rounded-xl p-3"><p className="text-xs text-stone-500">Allergies / avoid</p><p className="mt-1 font-medium text-stone-800">{allergies}</p></div></div>
        </section>

        <div className="glass-surface mb-6 rounded-2xl bg-[#f1f0e9]/65 p-4 text-sm leading-6 text-stone-600"><div className="flex gap-2"><Info size={18} className="mt-0.5 shrink-0 text-stone-500"/><p><strong>Important:</strong> SkinSafe AI provides ingredient information for awareness and personalization. It is not a medical diagnosis, and ingredient matching cannot guarantee that a product will be suitable for every individual.</p></div></div>
        <div className="flex flex-col justify-center gap-3 pb-8 sm:flex-row"><button type="button" onClick={backHandler} className="glass-surface-soft inline-flex items-center justify-center gap-2 rounded-xl px-5 py-3 font-medium text-stone-700 transition hover:bg-white/80"><ArrowLeft size={18}/>Analyze Product</button><button type="button" onClick={onBackToDashboard || backHandler} className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#5d754f] px-5 py-3 font-medium text-white shadow-sm transition hover:bg-[#4e6543]"><Heart size={18}/>Back to dashboard</button></div>
      </div>
    </main>
  );
}
