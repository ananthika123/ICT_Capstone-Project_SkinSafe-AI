import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowLeftRight,
  CheckCircle2,
  Info,
  Moon,
  Plus,
  Search,
  Sparkles,
  Sun,
  Trash2,
} from "lucide-react";
import { searchCatalogWithAutoWeb } from "../utils/webSearch";
import ProductImageBox from "./ProductImageBox";

const API_BASE_URL = "http://127.0.0.1:8000";

function RoutineProductCard({
  product,
  slot,
  productSummary,
  onMove,
  onRemove,
  onCompareToggle,
  isCompared,
}) {
  const title = product?.product_name || product?.name || "Skincare Product";
  const brand = product?.brand;
  const category = product?.category || product?.normalized_category || "Skincare";
  const rawImg = product?.image_url || product?.imageUrl;
  const actives = Array.isArray(productSummary?.key_actives) ? productSummary.key_actives : [];
  const allergyHits = Array.isArray(productSummary?.allergy_hits) ? productSummary.allergy_hits : [];
  const avoidHits = Array.isArray(productSummary?.avoid_hits) ? productSummary.avoid_hits : [];
  const harmfulHits = Array.isArray(productSummary?.harmful_hits) ? productSummary.harmful_hits : [];
  const hasFlag = allergyHits.length > 0 || avoidHits.length > 0 || harmfulHits.length > 0;

  return (
    <article
      className={`glass-surface-soft rounded-2xl p-4 transition ${
        hasFlag ? "ring-1 ring-amber-300/80" : ""
      }`}
    >
      <div className="flex gap-3.5">
        <div className="flex h-16 w-16 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-white/70 bg-white/70 p-1.5">
          <ProductImageBox
            src={rawImg}
            alt={title}
            iconSize={22}
            badgeClassName="text-[#627a52]"
          />
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="min-w-0">
              <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-[#718365]">
                {category}
              </p>
              <h4 className="truncate font-semibold text-[#20382b]">{title}</h4>
              {brand && <p className="text-xs text-[#69756a]">{brand}</p>}
            </div>
            {typeof product?.price === "number" && (
              <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                ₹{product.price}
              </span>
            )}
          </div>

          {actives.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1">
              {actives.slice(0, 4).map((active) => (
                <span
                  key={active}
                  className="rounded-full bg-[#edf2e8] px-2 py-0.5 text-[11px] font-medium text-[#3f5937]"
                >
                  {active}
                </span>
              ))}
            </div>
          )}

          {hasFlag && (
            <p className="mt-2 flex items-center gap-1.5 text-xs font-medium text-amber-700">
              <AlertTriangle size={13} className="shrink-0" />
              Profile alert:{" "}
              {[...allergyHits, ...avoidHits, ...harmfulHits].slice(0, 2).join(", ")}
            </p>
          )}

          <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-white/60 pt-2.5">
            <button
              type="button"
              onClick={() => onMove(product, slot === "AM" ? "PM" : "AM")}
              className="inline-flex items-center gap-1 rounded-lg bg-white/80 px-2.5 py-1 text-xs font-semibold text-[#244b38] transition hover:bg-white"
            >
              <ArrowLeftRight size={12} />
              Move to {slot === "AM" ? "PM" : "AM"}
            </button>
            {onCompareToggle && (
              <button
                type="button"
                onClick={() => onCompareToggle(product)}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                  isCompared
                    ? "bg-[#244b38] text-white"
                    : "bg-[#edf2e8] text-[#3f5937] hover:bg-[#dfe8d7]"
                }`}
              >
                {isCompared ? "Selected" : "Compare"}
              </button>
            )}
            <button
              type="button"
              onClick={() => onRemove(product, slot)}
              className="ml-auto inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-rose-600 transition hover:bg-rose-50"
            >
              <Trash2 size={13} />
              Remove
            </button>
          </div>
        </div>
      </div>
    </article>
  );
}

function ShelfColumn({
  slot,
  title,
  subtitle,
  icon,
  products,
  report,
  onMove,
  onRemove,
  onCompareToggle,
  compareIds,
}) {
  const conflicts = Array.isArray(report?.conflicts) ? report.conflicts : [];
  const tips = Array.isArray(report?.tips) ? report.tips : [];
  const summaries = Array.isArray(report?.products) ? report.products : [];

  return (
    <section className="glass-surface rounded-3xl p-5 sm:p-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-white/60 pb-4">
        <div className="flex items-center gap-3">
          <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#edf2e8] text-[#244b38]">
            {icon}
          </span>
          <div>
            <h2 className="font-serif text-2xl font-semibold text-[#20382b]">{title}</h2>
            <p className="text-xs text-[#69756a]">{subtitle}</p>
          </div>
        </div>
        <span
          className={`rounded-full px-3 py-1 text-xs font-semibold ${
            products.length === 0
              ? "bg-stone-100 text-stone-600"
              : conflicts.length === 0
                ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200"
                : "bg-amber-50 text-amber-800 ring-1 ring-amber-200"
          }`}
        >
          {products.length === 0
            ? "Empty"
            : conflicts.length === 0
              ? "No conflicts"
              : `${conflicts.length} conflict${conflicts.length === 1 ? "" : "s"}`}
        </span>
      </div>

      {conflicts.length > 0 && (
        <div className="mb-4 space-y-2.5">
          {conflicts.map((conflict, idx) => (
            <div
              key={`${conflict.title}-${idx}`}
              className={`rounded-2xl border p-3.5 text-xs ${
                conflict.severity === "high"
                  ? "border-rose-200 bg-rose-50/90 text-rose-900"
                  : "border-amber-200 bg-amber-50/90 text-amber-900"
              }`}
            >
              <div className="flex items-start gap-2">
                <AlertTriangle size={15} className="mt-0.5 shrink-0" />
                <div>
                  <p className="font-semibold">{conflict.title}</p>
                  {Array.isArray(conflict.products) && conflict.products.length > 0 && (
                    <p className="mt-0.5 font-medium opacity-80">
                      Products: {conflict.products.join(" + ")}
                    </p>
                  )}
                  <p className="mt-1 leading-5 opacity-90">{conflict.detail}</p>
                  {conflict.suggestion && (
                    <p className="mt-1 font-semibold">Tip: {conflict.suggestion}</p>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {tips.length > 0 && (
        <div className="mb-4 space-y-2">
          {tips.map((tip, idx) => (
            <div
              key={idx}
              className="flex items-start gap-2 rounded-2xl border border-[#d6e0cf] bg-[#edf2e8]/75 p-3 text-xs text-[#355c45]"
            >
              <Info size={14} className="mt-0.5 shrink-0" />
              <span>{tip}</span>
            </div>
          ))}
        </div>
      )}

      {products.length > 0 ? (
        <div className="space-y-3">
          {products.map((product, idx) => {
            const pid = String(product?.product_id || product?.id || `${slot}-${idx}`);
            return (
              <RoutineProductCard
                key={pid}
                product={product}
                slot={slot}
                productSummary={summaries[idx]}
                onMove={onMove}
                onRemove={onRemove}
                onCompareToggle={onCompareToggle}
                isCompared={compareIds.has(pid)}
              />
            );
          })}
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-[#c9d3c3] bg-white/40 p-6 text-center text-sm text-[#69756a]">
          No products in your {slot} shelf yet. Add items from the catalog below, from the Shop, or from product analysis results.
        </div>
      )}
    </section>
  );
}

export default function MyRoutine({
  profile,
  routine = { am: [], pm: [] },
  onAddProduct,
  onMoveProduct,
  onRemoveProduct,
  onClearRoutine,
  onBack,
  onCompareToggle,
  compareList = [],
}) {
  const [report, setReport] = useState(null);
  const [checking, setChecking] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [searchStatus, setSearchStatus] = useState("");

  const amProducts = Array.isArray(routine?.am) ? routine.am : [];
  const pmProducts = Array.isArray(routine?.pm) ? routine.pm : [];
  const compareIds = new Set(compareList.map((item) => String(item?.product_id || item?.id)));

  useEffect(() => {
    let active = true;
    if (amProducts.length === 0 && pmProducts.length === 0) {
      setReport(null);
      return;
    }

    const checkConflicts = async () => {
      setChecking(true);
      try {
        const res = await fetch(`${API_BASE_URL}/routine/check`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            am_products: amProducts,
            pm_products: pmProducts,
            skin_profile: profile || {},
          }),
        });
        if (!res.ok) return;
        const data = await res.json();
        if (active) setReport(data);
      } catch {
        // Keep current report state if backend unreachable
      } finally {
        if (active) setChecking(false);
      }
    };

    checkConflicts();
    return () => {
      active = false;
    };
  }, [amProducts, pmProducts, profile]);

  useEffect(() => {
    const q = searchQuery.trim();
    if (q.length < 3) {
      setSearchResults([]);
      setSearchStatus("");
      setSearching(false);
      return;
    }
    const controller = new AbortController();
    let active = true;
    const timer = setTimeout(async () => {
      setSearching(true);
      setSearchStatus("Searching catalog...");
      try {
        const res = await searchCatalogWithAutoWeb(q, {
          signal: controller.signal,
          onWebSearching: () => {
            if (active) setSearchStatus("Not in local catalog — looking up online...");
          },
        });
        if (active) {
          setSearchResults(res.products);
          setSearchStatus(res.message);
        }
      } catch (err) {
        if (active && err?.name !== "AbortError") {
          setSearchResults([]);
          setSearchStatus(err?.message || "Could not search products.");
        }
      } finally {
        if (active) setSearching(false);
      }
    }, 550);

    return () => {
      active = false;
      clearTimeout(timer);
      controller.abort();
    };
  }, [searchQuery]);

  const totalProducts = amProducts.length + pmProducts.length;
  const totalConflicts = report?.total_conflicts || 0;

  return (
    <main className="min-h-screen px-4 py-6 text-[#20382b] sm:px-8 sm:py-10">
      <div className="mx-auto max-w-6xl">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={onBack}
            className="glass-surface-soft inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium text-[#536849] transition hover:bg-white/80"
          >
            <ArrowLeft size={18} />
            Back
          </button>
          {totalProducts > 0 && onClearRoutine && (
            <button
              type="button"
              onClick={onClearRoutine}
              className="glass-surface-soft inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold text-rose-700 transition hover:bg-rose-50"
            >
              <Trash2 size={14} />
              Clear routine
            </button>
          )}
        </div>

        <header className="relative mb-7 overflow-hidden rounded-3xl border border-white/20 bg-gradient-to-br from-[#1f4433] via-[#355c45] to-[#567454] p-6 text-white shadow-xl sm:p-8">
          <div className="pointer-events-none absolute -right-10 -top-16 h-56 w-56 rounded-full bg-white/15 blur-2xl" />
          <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="glass-dark mb-3 inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium">
                <Sparkles size={14} /> AM / PM Routine Conflict Checker
              </div>
              <h1 className="font-serif text-3xl font-semibold tracking-tight sm:text-4xl">
                My Skincare Routine
              </h1>
              <p className="mt-2 max-w-2xl text-sm text-[#e1ebda]">
                Save products to your Morning (AM) and Evening (PM) shelves to spot active ingredient layering conflicts like Retinol + AHA/BHA or Benzoyl Peroxide.
              </p>
            </div>
            <div className="glass-dark rounded-2xl px-4 py-3 text-right">
              <p className="text-xs uppercase tracking-[0.14em] text-[#cde0c8]">Routine status</p>
              <p className="mt-1 flex items-center justify-end gap-1.5 text-lg font-semibold">
                {checking ? (
                  "Checking..."
                ) : totalProducts === 0 ? (
                  "No items yet"
                ) : totalConflicts === 0 ? (
                  <>
                    <CheckCircle2 size={18} className="text-emerald-300" />
                    Compatible
                  </>
                ) : (
                  <>
                    <AlertTriangle size={18} className="text-amber-300" />
                    {totalConflicts} conflict{totalConflicts === 1 ? "" : "s"}
                  </>
                )}
              </p>
            </div>
          </div>
        </header>

        {/* Quick Search to Add Any Product */}
        <section className="glass-surface mb-7 rounded-2xl p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-semibold text-[#20382b]">Add a product to your routine</h2>
              <p className="text-xs text-[#69756a]">
                Search our cosmetic catalog to test how products layer together in AM or PM.
              </p>
            </div>
          </div>
          <div className="relative mt-3">
            <Search size={17} className="pointer-events-none absolute left-3.5 top-3.5 text-[#7d887d]" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search e.g. Minimalist Salicylic Acid, Retinol, Vitamin C, Sunscreen..."
              className="w-full rounded-xl border border-[#dce4d8] bg-white/85 py-2.5 pl-10 pr-4 text-sm outline-none transition focus:border-[#4e7257] focus:ring-2 focus:ring-[#4e7257]/20"
            />
          </div>
          {(searching || searchStatus) && (
            <p className="mt-2 text-xs text-[#3f5937]" role="status">
              {searchStatus || "Searching..."}
            </p>
          )}
          {searchResults.length > 0 && (
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {searchResults.slice(0, 6).map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-white/70 bg-white/75 p-3"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-[#20382b]">{item.name}</p>
                    <p className="truncate text-xs text-[#69756a]">
                      {item.brand} · {item.normalized_category}
                      {typeof item.price === "number" ? ` · ₹${item.price}` : ""}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => onAddProduct(item, "AM")}
                      className="inline-flex items-center gap-1 rounded-lg bg-[#edf2e8] px-2.5 py-1.5 text-xs font-semibold text-[#3f5937] transition hover:bg-[#dfe8d7]"
                    >
                      <Plus size={12} /> AM
                    </button>
                    <button
                      type="button"
                      onClick={() => onAddProduct(item, "PM")}
                      className="inline-flex items-center gap-1 rounded-lg bg-[#244b38] px-2.5 py-1.5 text-xs font-semibold text-white transition hover:bg-[#173827]"
                    >
                      <Plus size={12} /> PM
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <div className="grid gap-6 lg:grid-cols-2">
          <ShelfColumn
            slot="AM"
            title="Morning (AM)"
            subtitle="Cleanse, antioxidant protection, hydration & SPF"
            icon={<Sun size={22} />}
            products={amProducts}
            report={report?.am}
            onMove={onMoveProduct}
            onRemove={onRemoveProduct}
            onCompareToggle={onCompareToggle}
            compareIds={compareIds}
          />
          <ShelfColumn
            slot="PM"
            title="Evening (PM)"
            subtitle="Targeted treatments, exfoliants & overnight barrier repair"
            icon={<Moon size={22} />}
            products={pmProducts}
            report={report?.pm}
            onMove={onMoveProduct}
            onRemove={onRemoveProduct}
            onCompareToggle={onCompareToggle}
            compareIds={compareIds}
          />
        </div>
      </div>
    </main>
  );
}
