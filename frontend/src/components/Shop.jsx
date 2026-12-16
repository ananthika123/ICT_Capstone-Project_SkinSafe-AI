import { useEffect, useState } from "react";
import {
  ArrowLeft,
  ArrowLeftRight,
  ExternalLink,
  FlaskConical,
  Moon,
  Search,
  ShoppingBag,
  Sparkles,
  Star,
  Sun,
} from "lucide-react";
import { buildOnlineStoreLinks } from "../utils/storeLinks";
import { searchWebProductsWithGemini } from "../utils/webSearch";
import ProductImageBox from "./ProductImageBox";

const API_BASE_URL = "http://127.0.0.1:8000";

const SHOP_CATEGORIES = [
  "All",
  "Moisturizer",
  "Serum",
  "Cleanser",
  "Sunscreen",
  "Toner",
  "Exfoliator",
  "Eye Cream",
  "Face Mask",
  "Hair Care",
  "Body Care",
];

function ShopCard({
  product,
  onAnalyzeProduct,
  analyzingId,
  onCompareToggle,
  isCompared,
  onAddToRoutine,
}) {
  const title = product?.product_name || "Recommended Product";
  const brand = product?.brand;
  const price = product?.price;
  const priceUsd = product?.price_usd;
  const rating = product?.rating;
  const category = product?.category || "Skincare";
  const rawUrl = product?.product_url || product?.url;
  const productUrl = /^https?:\/\//i.test(String(rawUrl || "")) ? rawUrl : "";
  const storeLinks = buildOnlineStoreLinks(title, brand);
  const primaryLink = productUrl || storeLinks[0]?.href || "";
  const extraLinks = productUrl ? storeLinks.slice(0, 3) : storeLinks.slice(1, 4);
  const ingredients = Array.isArray(product?.ingredients) ? product.ingredients : [];
  const reasons = Array.isArray(product?.reasons) ? product.reasons : [];
  const isAnalyzing = analyzingId === product?.product_id;

  return (
    <article className="glass-surface flex h-full flex-col overflow-hidden rounded-2xl transition hover:-translate-y-0.5 hover:shadow-xl">
      <div className="relative flex h-48 w-full items-center justify-center overflow-hidden border-b border-white/60 bg-white/45 p-3 backdrop-blur-md">
        <ProductImageBox
          src={product?.image_url}
          alt={title}
          categoryLabel={category}
          showLabel
          badgeClassName="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#edf2e8] text-[#536849]"
        />
        {typeof rating === "number" && rating > 0 && (
          <span className="absolute right-3 top-3 inline-flex items-center gap-1 rounded-full bg-white/85 px-2.5 py-1 text-xs font-semibold text-[#244b38] shadow-xs backdrop-blur-md">
            <Star size={12} className="fill-amber-400 text-amber-400" />
            {rating.toFixed(1)}
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col p-4">
        <div className="mb-2 flex flex-wrap items-center gap-1.5">
          <span className="rounded-full bg-[#edf2e8] px-2.5 py-0.5 text-xs font-medium text-[#3f5937]">
            {category}
          </span>
          {typeof price === "number" ? (
            <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-100">
              ₹{price}{typeof priceUsd === "number" ? ` (~$${priceUsd})` : ""}
            </span>
          ) : (
            <span className="rounded-full bg-stone-100 px-2.5 py-0.5 text-xs font-medium text-stone-600">
              Price unavailable
            </span>
          )}
        </div>

        <h3 className="line-clamp-2 font-semibold leading-snug text-[#20382b]">{title}</h3>
        {brand && <p className="mt-0.5 text-xs font-medium text-[#69756a]">{brand}</p>}

        {reasons.length > 0 && (
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {reasons.slice(0, 2).map((reason, idx) => (
              <span
                key={idx}
                className="rounded-full bg-white/75 px-2.5 py-0.5 text-[11px] font-medium text-[#355c45] ring-1 ring-[#dce4d8]"
              >
                {String(reason)}
              </span>
            ))}
          </div>
        )}

        {ingredients.length > 0 && (
          <p className="mt-2.5 line-clamp-2 text-xs leading-5 text-[#5f6e60]">
            <span className="font-medium text-[#20382b]">Ingredients: </span>
            {ingredients.slice(0, 6).join(", ")}
          </p>
        )}

        <div className="mt-auto pt-4">
          <div className="flex flex-wrap items-center gap-1.5 border-t border-white/60 pt-3">
            {onAnalyzeProduct && ingredients.length >= 3 && (
              <button
                type="button"
                onClick={() => onAnalyzeProduct(product)}
                disabled={Boolean(analyzingId)}
                className="inline-flex items-center gap-1 rounded-lg bg-[#244b38] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-[#173827] disabled:opacity-60"
              >
                <FlaskConical size={12} />
                {isAnalyzing ? "Checking..." : "Check Safety"}
              </button>
            )}
            {onCompareToggle && (
              <button
                type="button"
                onClick={() => onCompareToggle(product)}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  isCompared
                    ? "bg-[#244b38] text-white"
                    : "border border-[#dce4d8] bg-white/80 text-[#355c45] hover:bg-white"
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
                  className="inline-flex items-center gap-1 rounded-lg bg-[#edf2e8] px-2 py-1.5 text-xs font-semibold text-[#3f5937] transition hover:bg-[#dfe8d7]"
                  title="Add to Morning (AM) routine"
                >
                  <Sun size={11} /> + AM
                </button>
                <button
                  type="button"
                  onClick={() => onAddToRoutine(product, "PM")}
                  className="inline-flex items-center gap-1 rounded-lg bg-[#edf2e8] px-2 py-1.5 text-xs font-semibold text-[#3f5937] transition hover:bg-[#dfe8d7]"
                  title="Add to Evening (PM) routine"
                >
                  <Moon size={11} /> + PM
                </button>
              </>
            )}
            {primaryLink && (
              <a
                href={primaryLink}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 rounded-lg bg-[#edf2e8] px-2.5 py-1.5 text-xs font-semibold text-[#3f5937] transition hover:bg-[#dfe8d7]"
              >
                {productUrl ? "Details" : "Buy"}
                <ExternalLink size={12} />
              </a>
            )}
            {extraLinks.map((store) => (
              <a
                key={store.label}
                href={store.href}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 rounded-lg border border-white/70 bg-white/70 px-2 py-1 text-[11px] font-medium text-stone-600 transition hover:bg-white hover:text-[#244b38]"
              >
                {store.label}
                <ExternalLink size={10} />
              </a>
            ))}
          </div>
        </div>
      </div>
    </article>
  );
}

export default function Shop({
  profile,
  onBack,
  onAnalyze,
  onAddToRoutine,
  onCompareToggle,
  compareList = [],
}) {
  const [selectedCategory, setSelectedCategory] = useState("All");
  const [searchQuery, setSearchQuery] = useState("");
  const [maxBudget, setMaxBudget] = useState("");
  const [useProfileFilter, setUseProfileFilter] = useState(true);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [analyzingId, setAnalyzingId] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const timer = setTimeout(async () => {
      setLoading(true);
      setError("");

      let activeProfile = profile;
      if (!activeProfile) {
        try {
          activeProfile = JSON.parse(localStorage.getItem("skinProfile") || "null");
        } catch {
          activeProfile = null;
        }
      }

      const params = new URLSearchParams();
      params.set("limit", "18");
      if (selectedCategory !== "All") params.set("category", selectedCategory);
      if (searchQuery.trim()) params.set("q", searchQuery.trim());
      if (maxBudget && Number(maxBudget) > 0) params.set("max_budget", String(Number(maxBudget)));
      if (useProfileFilter && activeProfile) {
        if (activeProfile.skinType) params.set("skin_type", activeProfile.skinType);
        if (Array.isArray(activeProfile.concerns) && activeProfile.concerns.length > 0) {
          params.set("concerns", activeProfile.concerns.join(","));
        }
        if (activeProfile.allergies) params.set("allergies", activeProfile.allergies);
        if (activeProfile.avoidIngredients) {
          params.set("avoid_ingredients", activeProfile.avoidIngredients);
        }
      }

      try {
        const response = await fetch(`${API_BASE_URL}/shop/products?${params.toString()}`, {
          signal: controller.signal,
        });
        if (!response.ok) throw new Error("Failed to load shop items.");
        const data = await response.json();
        let list = Array.isArray(data?.products) ? data.products : [];
        if (list.length === 0 && searchQuery.trim().length >= 4) {
          const webRes = await searchWebProductsWithGemini(searchQuery.trim(), {
            signal: controller.signal,
          });
          if (webRes.products.length > 0) {
            list = webRes.products.map((item) => ({
              product_id: item.id,
              product_name: item.name,
              brand: item.brand,
              category: item.normalized_category,
              price: item.price,
              ingredients: item.ingredients,
              product_url: item.url,
              image_url: item.image_url,
              reasons: ["Found online"],
              source: "gemini-web",
            }));
          }
        }
        if (active) {
          setProducts(list);
        }
      } catch (err) {
        if (active && err?.name !== "AbortError") {
          setProducts([]);
          setError(err?.message || "Unable to load top recommended products.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }, 550);

    return () => {
      active = false;
      clearTimeout(timer);
      controller.abort();
    };
  }, [selectedCategory, searchQuery, maxBudget, useProfileFilter, profile]);

  const handleAnalyzeShopProduct = async (product) => {
    if (!onAnalyze || analyzingId) return;
    setAnalyzingId(product.product_id);
    try {
      await onAnalyze({
        productName: product.brand ? `${product.brand} ${product.product_name}` : product.product_name,
        category: product.category || "Any category",
        ingredients: product.ingredients || [],
        concerns: product.concerns || [],
        analysisType: "shop",
      });
    } finally {
      setAnalyzingId(null);
    }
  };

  return (
    <main className="min-h-screen px-4 py-6 sm:px-8 sm:py-10">
      <div className="mx-auto max-w-7xl">
        <button
          type="button"
          onClick={onBack}
          className="glass-surface-soft mb-5 inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium text-[#3f5937] transition hover:bg-white/80"
        >
          <ArrowLeft size={18} />
          Back
        </button>

        <header className="relative mb-7 overflow-hidden rounded-3xl border border-white/20 bg-gradient-to-br from-[#183b2d] via-[#204937] to-[#2d5b44] p-6 text-white shadow-xl sm:p-8">
          <div className="pointer-events-none absolute -right-12 -top-12 h-56 w-56 rounded-full bg-[#a8c69f]/20 blur-3xl" />
          <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="glass-dark mb-3 inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 text-xs font-medium text-[#dce9d8]">
                <Sparkles size={14} /> Curated Skincare & Cosmetics
              </div>
              <h1 className="font-serif text-3xl font-semibold sm:text-4xl">
                Top Recommended Shop
              </h1>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-[#d5e1d4]">
                Browse top-rated, allergy-checked skincare and cosmetic products tailored to your saved skin profile, with prices and direct store links.
              </p>
            </div>
            <div className="glass-dark flex items-center gap-3 rounded-2xl p-4">
              <ShoppingBag size={26} className="text-[#c9d9b9]" />
              <div>
                <p className="text-sm font-semibold">{products.length} items shown</p>
                <p className="text-xs text-[#c9d9b9]">Filtered for safety & quality</p>
              </div>
            </div>
          </div>
        </header>

        <section className="glass-surface mb-7 rounded-2xl p-4 sm:p-5">
          <div className="flex flex-wrap gap-2 pb-4 border-b border-white/60">
            {SHOP_CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setSelectedCategory(cat)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                  selectedCategory === cat
                    ? "bg-[#244b38] text-white shadow-xs"
                    : "bg-white/70 text-[#3f5937] hover:bg-white"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3">
            <div className="relative min-w-[220px] flex-1">
              <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#69756a]" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search brand, product name, or active (e.g., niacinamide, ceramide)..."
                className="w-full rounded-xl border border-white/75 bg-white/75 py-2.5 pl-9 pr-3 text-sm text-[#20382b] outline-none focus:border-[#58745a]"
              />
            </div>

            <div className="flex items-center gap-2 text-xs font-medium text-[#3f5937]">
              <span>Max ₹:</span>
              <input
                type="number"
                min="1"
                value={maxBudget}
                onChange={(e) => setMaxBudget(e.target.value)}
                placeholder="Any"
                className="w-24 rounded-xl border border-white/75 bg-white/75 px-3 py-2 text-sm text-[#20382b] outline-none"
              />
            </div>

            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-white/75 bg-white/70 px-3 py-2 text-xs font-medium text-[#244b38]">
              <input
                type="checkbox"
                checked={useProfileFilter}
                onChange={(e) => setUseProfileFilter(e.target.checked)}
                className="rounded border-stone-300"
              />
              Match my skin profile & avoid allergies
            </label>
          </div>
        </section>

        {error && (
          <div className="mb-6 rounded-2xl border border-amber-200 bg-amber-50/90 p-4 text-sm text-amber-800">
            {error}
          </div>
        )}

        {loading ? (
          <div className="glass-surface rounded-2xl p-10 text-center text-sm text-[#58745a]">
            Loading top recommended products...
          </div>
        ) : products.length > 0 ? (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {products.map((product, idx) => {
              const pid = String(product?.product_id || product?.id || "");
              const isCompared = compareList.some((item) => String(item?.product_id || item?.id || "") === pid);
              return (
                <ShopCard
                  key={pid || `${product?.product_name}-${idx}`}
                  product={product}
                  onAnalyzeProduct={handleAnalyzeShopProduct}
                  analyzingId={analyzingId}
                  onCompareToggle={onCompareToggle}
                  isCompared={isCompared}
                  onAddToRoutine={onAddToRoutine}
                />
              );
            })}
          </div>
        ) : (
          <div className="glass-surface rounded-2xl p-10 text-center text-sm text-[#69756a]">
            No products matched your current search or budget filter. Try clearing the search or budget.
          </div>
        )}
      </div>
    </main>
  );
}
