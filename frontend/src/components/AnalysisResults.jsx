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
  Droplets,
  Info,
  Camera,
  CircleHelp,
} from "lucide-react";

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

    if (allergyConflict) derived.push({ type: "allergy", ingredient: name, message: `${name} matches an allergy in your profile.` });
    if (avoidConflict && !allergyConflict) derived.push({ type: "avoid", ingredient: name, message: `${name} matches an ingredient you chose to avoid.` });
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
  const iconTone = tone === "danger" ? "bg-rose-50 text-rose-600" : tone === "warning" ? "bg-amber-50 text-amber-600" : tone === "good" ? "bg-emerald-50 text-emerald-600" : "bg-[#edf2e8] text-[#607650]";
  return (
    <div className="rounded-2xl border border-stone-200/80 bg-white p-4 sm:p-5 shadow-sm">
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
  const manualReview = item?.manual_review === true || item?.manualReview === true || status === "unknown" || status.includes("review");
  const functions = asArray(item?.functions || item?.ingredient_functions || item?.function);
  const concerns = asArray(item?.concerns || item?.related_concerns);
  const personalizedNotes = asArray(item?.personalized_notes);
  const message = item?.message || item?.notes || item?.compatibility || "";
  const tone = allergyConflict ? "danger" : manualReview ? "warning" : matchedName ? "good" : "neutral";
  const label = allergyConflict ? "Allergy conflict" : avoidConflict ? "Avoid-list match" : manualReview ? "Needs review" : matchedName ? "Matched" : "Not identified";

  return (
    <article className="rounded-2xl border border-stone-200 bg-white p-4 sm:p-5 shadow-sm transition hover:shadow-md">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <h3 className="font-semibold text-stone-800">{inputName}</h3>
          {matchedName && matchedName.toLowerCase() !== inputName.toLowerCase() && <p className="mt-1 text-sm text-stone-500">Identified as <span className="font-medium text-stone-700">{matchedName}</span></p>}
        </div>
        <Badge tone={tone}>{label}</Badge>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        {confidence !== undefined && confidence !== null && <Badge tone="neutral">Confidence: {confidence}%</Badge>}
        {functions.map((fn, i) => <Badge key={`${fn}-${i}`} tone="brand">{String(fn)}</Badge>)}
        {concerns.map((concern, i) => <Badge key={`${concern}-${i}`}>{String(concern)}</Badge>)}
      </div>

      {(allergyConflict || avoidConflict || manualReview) && (
        <div className={cn("mt-3 rounded-xl p-3 text-sm", allergyConflict ? "bg-rose-50 text-rose-700" : manualReview ? "bg-amber-50 text-amber-700" : "bg-orange-50 text-orange-700")}>
          <div className="flex gap-2"><AlertTriangle size={16} className="mt-0.5 shrink-0" /><p>{allergyConflict ? "This ingredient matches an allergy entered in your skin profile." : avoidConflict ? "This ingredient is included in your personal avoid-list." : "This ingredient needs manual checking because the system could not confidently identify it."}</p></div>
        </div>
      )}
      {message && !allergyConflict && !manualReview && <p className="mt-3 text-sm leading-6 text-stone-600">{String(message)}</p>}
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

function RecommendationCard({ product, index }) {
  const title = product?.product_name || product?.productName || product?.name || product?.title || `Recommended product ${index + 1}`;
  const brand = product?.brand;
  const price = product?.price;
  const productUrl = product?.product_url || product?.url;
  const score = product?.score;
  const reasons = asArray(product?.reasons || product?.match_reasons || product?.reason);
  const warnings = asArray(product?.warnings);
  const productType = product?.category || product?.type;
  return (
    <article className="rounded-2xl border border-[#dfe7d8] bg-white p-4 sm:p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
      <div className="flex items-start gap-3">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#edf2e8] text-[#627a52]"><Droplets size={21} /></div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <h3 className="font-semibold text-stone-800">{title}</h3>
              {brand && <p className="text-xs font-medium text-stone-500">{brand}</p>}
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              {typeof price === "number" && <Badge tone="neutral">₹{price}</Badge>}
              {score !== undefined && <Badge tone="good">Match score {score}</Badge>}
            </div>
          </div>
          {productType && <p className="mt-1 text-sm text-stone-500">{productType}</p>}
        </div>
      </div>
      {reasons.length > 0 && <div className="mt-4"><p className="mb-2 text-xs font-semibold uppercase tracking-wide text-stone-500">Why it matches</p><div className="flex flex-wrap gap-2">{reasons.map((reason, i) => <Badge key={`${reason}-${i}`} tone="brand">{String(reason)}</Badge>)}</div></div>}
      {warnings.length > 0 && <div className="mt-3 rounded-xl bg-amber-50 p-3 text-sm text-amber-700"><div className="flex gap-2"><AlertTriangle size={16} className="shrink-0" />{warnings.map((w) => typeof w === "string" ? w : w?.message || w?.description || JSON.stringify(w)).join("; ")}</div></div>}
      {productUrl && (
        <div className="mt-3">
          <a href={productUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs font-medium text-[#526b46] underline hover:text-[#355c45]">
            View product details
          </a>
        </div>
      )}
    </article>
  );
}

export default function AnalysisResults({ productData = {}, profile: propProfile, onBack, onBackToDashboard }) {
  const [recCategoryFilter, setRecCategoryFilter] = useState("All");
  const [recHideIncomplete, setRecHideIncomplete] = useState(false);
  const [recMaxBudget, setRecMaxBudget] = useState(
    productData?.maxBudget ? String(productData.maxBudget) : ""
  );
  const backHandler = onBack || onBackToDashboard;
  const concerns = asArray(productData.concerns);
  const category = productData.category || "Not specified";
  const payload = getAnalysisPayload(productData);
  const ingredients = getIngredientList(payload);
  const recommendations = getRecommendations(payload);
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
        typeof product?.price === "number" &&
        product.price > parsedBudget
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

  return (
    <main className="min-h-screen bg-[#f7f8f4] px-4 py-6 sm:px-8 sm:py-10">
      <div className="mx-auto max-w-6xl">
        <button type="button" onClick={backHandler} className="mb-5 inline-flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-[#536849] transition hover:bg-[#eaf0e4]"><ArrowLeft size={18}/> Back</button>

        <header className="relative mb-7 overflow-hidden rounded-3xl bg-gradient-to-br from-[#3f5638] via-[#536c47] to-[#758d64] p-6 text-white shadow-sm sm:p-8">
          <div className="absolute -right-10 -top-16 h-56 w-56 rounded-full bg-white/10 blur-2xl" />
          <div className="relative flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="mb-3 inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1.5 text-xs font-medium"><Sparkles size={14}/> SkinSafe AI · Personalized insights</div>
              <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Your product insights</h1>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-white/80">Understand the ingredients, spot profile conflicts, and explore recommendations matched to your skin preferences.</p>
            </div>
            <div className="flex items-center gap-3 rounded-2xl bg-white/10 p-4 backdrop-blur-sm"><ShieldCheck size={28}/><div><p className="font-semibold">Skin-aware analysis</p><p className="text-xs text-white/75">Based on your saved profile</p></div></div>
          </div>
        </header>

        <section className="mb-6 grid gap-5 md:grid-cols-[260px_1fr]">
          <div className="flex min-h-[240px] items-center justify-center overflow-hidden rounded-2xl border border-stone-200 bg-white p-4 shadow-sm">
            {imageUrl ? <img src={imageUrl} alt="Uploaded product" className="max-h-64 w-full object-contain"/> : <div className="flex flex-col items-center gap-3 text-stone-400"><Camera size={42}/><p className="text-sm">Manual ingredient test</p></div>}
          </div>
          <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm sm:p-6">
            <div className="flex flex-wrap items-center gap-2"><Badge tone="brand">{category}</Badge><Badge tone="neutral">{concerns.length} concern{concerns.length === 1 ? "" : "s"} selected</Badge></div>
            <h2 className="mt-3 text-xl font-semibold text-stone-800">{productName}</h2>
            {concerns.length > 0 && <div className="mt-4 flex flex-wrap gap-2">{concerns.map((c, i) => <Badge key={`${c}-${i}`} tone="brand">{c}</Badge>)}</div>}
            <div className="mt-5 grid gap-3 sm:grid-cols-3">
              <div className="rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Skin type</p><p className="mt-1 font-medium capitalize text-stone-800">{skinType}</p></div>
              <div className="rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Sensitivity</p><p className="mt-1 font-medium text-stone-800">{sensitivity}</p></div>
              <div className="rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Avoid list</p><p className="mt-1 truncate font-medium text-stone-800" title={allergies}>{allergies}</p></div>
            </div>
          </div>
        </section>

        {ingredientCount > 0 ? (
          <>
            <section className="mb-7 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard icon={FlaskConical} label="Ingredients checked" value={ingredientCount} detail="Items sent for matching"/>
              <StatCard icon={CheckCircle2} label="Matched" value={matchedCount} detail="Identified by ingredient data" tone="good"/>
              <StatCard icon={CircleHelp} label="Needs review" value={reviewCount} detail="Unknown or uncertain matches" tone="warning"/>
              <StatCard icon={AlertTriangle} label="Profile conflicts" value={conflictCount} detail="Allergy or avoid-list flags" tone="danger"/>
            </section>

            <section className="mb-8">
              <div className="mb-4 flex items-end justify-between gap-3"><div><p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">Ingredient breakdown</p><h2 className="mt-1 text-xl font-semibold text-stone-800">Know what's in your product</h2></div><Badge>{ingredientCount} items</Badge></div>
              <div className="grid gap-3 md:grid-cols-2">{ingredients.map((item, i) => <IngredientCard key={`${item?.input || item?.ingredient || item?.name || "ingredient"}-${i}`} item={item}/>)}</div>
            </section>
          </>
        ) : (
          <section className="mb-8 rounded-2xl border border-amber-200 bg-amber-50 p-5 text-amber-800"><div className="flex gap-3"><Info size={20} className="shrink-0"/><div><h2 className="font-semibold">Ingredient analysis not available</h2><p className="mt-1 text-sm">No ingredient analysis data was found in the API response. This page is ready to display analysis once it is returned.</p></div></div></section>
        )}

        <section className="mb-8">
          <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">Personalized suggestions</p>
              <h2 className="mt-1 text-xl font-semibold text-stone-800">Recommendations for your profile</h2>
            </div>
            <Badge tone="brand">{filteredRecommendations.length} suggestions</Badge>
          </div>

          {recommendations.length > 0 && (
            <div className="mb-4 flex flex-wrap items-center gap-3 rounded-2xl border border-stone-200 bg-white p-3.5 shadow-sm">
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

          {filteredRecommendations.length > 0 ? <div className="grid gap-3 md:grid-cols-2">{filteredRecommendations.map((product, i) => <RecommendationCard key={product?.product_id || product?.id || `${product?.name || product?.product_name}-${i}`} product={product} index={i}/>)}</div> : <div className="rounded-2xl border border-stone-200 bg-white p-5 text-sm text-stone-500">No product recommendations match your current filter selection.</div>}
        </section>

        <section className="mb-8 rounded-2xl border border-stone-200 bg-white p-5 shadow-sm sm:p-6">
          <div className="mb-4 flex items-center gap-3"><div className="rounded-xl bg-amber-50 p-2.5 text-amber-600"><AlertTriangle size={20}/></div><div><h2 className="font-semibold text-stone-800">Warnings & manual review</h2><p className="text-sm text-stone-500">Flags generated from the ingredient matching response</p></div></div>
          {warnings.length > 0 ? <div className="space-y-2">{warnings.map((warning, i) => <div key={`warning-${i}`} className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">{typeof warning === "string" ? warning : warning?.message || warning?.description || `${warning?.ingredient || warning?.name || "Ingredient"}: ${warning?.type || warning?.category || "Review needed"}`}</div>)}</div> : <div className="rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700"><div className="flex items-center gap-2"><CheckCircle2 size={17}/>No additional warning list was returned.</div><p className="mt-1 text-emerald-700/80">Any ingredient-level flags are shown on their individual cards above.</p></div>}
        </section>

        <section className="mb-8 rounded-2xl border border-stone-200 bg-white p-5 shadow-sm sm:p-6">
          <div className="mb-4 flex items-center gap-3"><div className="rounded-xl bg-[#edf2e8] p-2.5 text-[#627a52]"><UserRound size={20}/></div><div><h2 className="font-semibold text-stone-800">Your skin profile</h2><p className="text-sm text-stone-500">Profile used to personalize this analysis</p></div></div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><div className="rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Name</p><p className="mt-1 font-medium text-stone-800">{profileName}</p></div><div className="rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Skin type</p><p className="mt-1 font-medium capitalize text-stone-800">{skinType}</p></div><div className="rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Sensitivity</p><p className="mt-1 font-medium text-stone-800">{sensitivity}</p></div><div className="rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Allergies / avoid</p><p className="mt-1 font-medium text-stone-800">{allergies}</p></div></div>
        </section>

        <div className="mb-6 rounded-2xl border border-stone-200 bg-[#f1f0e9] p-4 text-sm leading-6 text-stone-600"><div className="flex gap-2"><Info size={18} className="mt-0.5 shrink-0 text-stone-500"/><p><strong>Important:</strong> SkinSafe AI provides ingredient information for awareness and personalization. It is not a medical diagnosis, and ingredient matching cannot guarantee that a product will be suitable for every individual.</p></div></div>
        <div className="flex flex-col justify-center gap-3 pb-8 sm:flex-row"><button type="button" onClick={backHandler} className="inline-flex items-center justify-center gap-2 rounded-xl border border-stone-300 bg-white px-5 py-3 font-medium text-stone-700 transition hover:bg-stone-50"><ArrowLeft size={18}/>Analyze another product</button><button type="button" onClick={onBackToDashboard || backHandler} className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#5d754f] px-5 py-3 font-medium text-white transition hover:bg-[#4e6543]"><Heart size={18}/>Back to dashboard</button></div>
      </div>
    </main>
  );
}
