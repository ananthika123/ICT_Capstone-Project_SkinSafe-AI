import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeftRight,
  Award,
  CheckCircle2,
  ExternalLink,
  Moon,
  Sparkles,
  Sun,
  X,
} from "lucide-react";
import { buildOnlineStoreLinks } from "../utils/storeLinks";
import ProductImageBox from "./ProductImageBox";

const API_BASE_URL = "http://127.0.0.1:8000";

export function CompareTray({ products = [], onRemove, onClear, onOpenCompare }) {
  if (!Array.isArray(products) || products.length === 0) {
    return null;
  }

  return (
    <div className="fixed bottom-4 left-4 right-4 z-40 mx-auto max-w-3xl sm:bottom-6">
      <div className="glass-surface flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#c7d3c0] px-4 py-3 shadow-2xl">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-[#244b38]">
            <ArrowLeftRight size={14} />
            Compare ({products.length}/2)
          </span>
          {products.map((prod) => (
            <span
              key={prod?.product_id || prod?.id || prod?.product_name || prod?.name}
              className="inline-flex items-center gap-1.5 rounded-full bg-[#edf2e8] px-3 py-1 text-xs font-medium text-[#20382b]"
            >
              <span className="max-w-[160px] truncate">
                {prod?.product_name || prod?.name}
              </span>
              <button
                type="button"
                onClick={() => onRemove(prod)}
                aria-label="Remove from comparison"
                className="text-[#536849] hover:text-rose-600"
              >
                <X size={13} />
              </button>
            </span>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onClear}
            className="rounded-xl px-3 py-1.5 text-xs font-medium text-[#69756a] hover:bg-stone-100"
          >
            Clear
          </button>
          <button
            type="button"
            onClick={onOpenCompare}
            disabled={products.length < 2}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#244b38] px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-[#173827] disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Sparkles size={14} />
            {products.length < 2 ? "Pick 1 more" : "Compare Side by Side"}
          </button>
        </div>
      </div>
    </div>
  );
}

function CompareColumn({ item, isWinner, aiNote, onAddToRoutine }) {
  const title = item?.product_name || "Product";
  const storeLinks = buildOnlineStoreLinks(title, item?.brand);
  const detailsUrl = /^https?:\/\//i.test(String(item?.product_url || ""))
    ? item.product_url
    : storeLinks[0]?.href || "";

  const allergies = Array.isArray(item?.allergy_conflicts) ? item.allergy_conflicts : [];
  const avoids = Array.isArray(item?.avoid_conflicts) ? item.avoid_conflicts : [];
  const harmful = Array.isArray(item?.harmful_flags) ? item.harmful_flags : [];
  const actives = Array.isArray(item?.key_actives) ? item.key_actives : [];
  const totalFlags = allergies.length + avoids.length + harmful.length;

  return (
    <div
      className={`glass-surface-soft flex flex-col rounded-2xl p-4 sm:p-5 ${
        isWinner ? "ring-2 ring-[#4e7257]" : ""
      }`}
    >
      <div className="mb-3 flex items-center justify-between gap-2">
        <span
          className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
            item?.has_serious_flag
              ? "bg-rose-50 text-rose-700"
              : "bg-emerald-50 text-emerald-700"
          }`}
        >
          {item?.verdict || "Evaluated"}
        </span>
        {isWinner && (
          <span className="inline-flex items-center gap-1 rounded-full bg-[#244b38] px-2.5 py-0.5 text-xs font-semibold text-white">
            <Award size={12} />
            Better match
          </span>
        )}
      </div>

      <div className="mb-3 flex h-36 items-center justify-center overflow-hidden rounded-xl border border-white/70 bg-white/75 p-2">
        <ProductImageBox
          src={item?.image_url}
          alt={title}
          iconSize={28}
          badgeClassName="text-[#627a52]"
        />
      </div>

      <h3 className="text-base font-semibold text-[#20382b]">{title}</h3>
      {item?.brand && <p className="text-xs font-medium text-[#69756a]">{item.brand}</p>}

      <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl bg-white/70 p-2.5 text-center">
        <div>
          <p className="text-[10px] uppercase tracking-wider text-[#69756a]">Safety Score</p>
          <p className="mt-0.5 text-base font-bold text-[#244b38]">{item?.safety_score ?? "-"}/100</p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-wider text-[#69756a]">Price</p>
          <p className="mt-0.5 text-sm font-semibold text-[#20382b]">
            {typeof item?.price === "number" ? `₹${item.price}` : "N/A"}
          </p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-wider text-[#69756a]">Category</p>
          <p className="mt-0.5 truncate text-xs font-semibold text-[#20382b]">
            {item?.category || "Skincare"}
          </p>
        </div>
      </div>

      {aiNote && (
        <div className="mt-3 rounded-xl border border-[#cde0c8] bg-[#edf2e8]/80 p-2.5 text-xs leading-5 text-[#244b38]">
          <span className="font-semibold">AI insight: </span>
          {aiNote}
        </div>
      )}

      <div className="mt-3 space-y-2.5 text-xs">
        <div>
          <p className="font-semibold uppercase tracking-[0.1em] text-[#718365]">Main Role</p>
          <p className="mt-0.5 text-[#20382b]">{item?.primary_function || "General skincare support"}</p>
        </div>

        <div>
          <p className="font-semibold uppercase tracking-[0.1em] text-[#718365]">Key Actives</p>
          {actives.length > 0 ? (
            <div className="mt-1 flex flex-wrap gap-1">
              {actives.map((act) => (
                <span key={act} className="rounded-full bg-[#edf2e8] px-2 py-0.5 text-[11px] font-medium text-[#3f5937]">
                  {act}
                </span>
              ))}
            </div>
          ) : (
            <p className="mt-0.5 text-[#69756a]">No standout active tags listed</p>
          )}
        </div>

        <div>
          <p className="font-semibold uppercase tracking-[0.1em] text-[#718365]">
            Allergens & Harmful Flags
          </p>
          {totalFlags === 0 ? (
            <p className="mt-0.5 flex items-center gap-1 font-medium text-emerald-700">
              <CheckCircle2 size={13} /> None detected for your profile
            </p>
          ) : (
            <div className="mt-1 space-y-1 text-rose-700">
              {allergies.length > 0 && (
                <p className="flex items-center gap-1">
                  <AlertTriangle size={13} /> Allergies: {allergies.join(", ")}
                </p>
              )}
              {avoids.length > 0 && (
                <p className="flex items-center gap-1">
                  <AlertTriangle size={13} /> Avoid list: {avoids.join(", ")}
                </p>
              )}
              {harmful.length > 0 && (
                <p className="flex items-center gap-1">
                  <AlertTriangle size={13} /> Harmful flags: {harmful.join(", ")}
                </p>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="mt-auto flex flex-wrap items-center gap-1.5 border-t border-white/60 pt-3">
        {onAddToRoutine && (
          <>
            <button
              type="button"
              onClick={() => onAddToRoutine(item, "AM")}
              className="inline-flex items-center gap-1 rounded-lg bg-[#edf2e8] px-2.5 py-1.5 text-xs font-semibold text-[#3f5937] hover:bg-[#dfe8d7]"
            >
              <Sun size={12} /> + AM
            </button>
            <button
              type="button"
              onClick={() => onAddToRoutine(item, "PM")}
              className="inline-flex items-center gap-1 rounded-lg bg-[#244b38] px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-[#173827]"
            >
              <Moon size={12} /> + PM
            </button>
          </>
        )}
        {detailsUrl && (
          <a
            href={detailsUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="ml-auto inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-white/80 px-2.5 py-1.5 text-xs font-medium text-[#355c45] hover:bg-white"
          >
            Details <ExternalLink size={11} />
          </a>
        )}
      </div>
    </div>
  );
}

export function CompareResultsView({
  products = [],
  profile,
  useGemini = false,
  onToggleGemini,
  onAddToRoutine,
}) {
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [aiInsight, setAiInsight] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);

  useEffect(() => {
    if (!Array.isArray(products) || products.length < 2) {
      setComparison(null);
      setAiInsight(null);
      return;
    }
    let active = true;

    const runCompare = async () => {
      setLoading(true);
      setError("");
      setAiInsight(null);
      try {
        const res = await fetch(`${API_BASE_URL}/compare`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            products: products.slice(0, 2),
            skin_profile: profile || {},
          }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data?.detail || "Could not compare products right now.");
        if (active) setComparison(data);
      } catch (err) {
        if (active) setError(err?.message || "Could not reach comparison service.");
      } finally {
        if (active) setLoading(false);
      }
    };

    runCompare();
    return () => {
      active = false;
    };
  }, [products, profile]);

  const fetchGeminiComparison = async () => {
    const comparedItems = comparison?.products;
    if (!Array.isArray(comparedItems) || comparedItems.length < 2) return;
    setAiLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/compare/ai`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          products: comparedItems,
          skin_profile: profile || {},
          comparison_summary: comparison?.comparison_summary || "",
        }),
      });
      if (!res.ok) return;
      const data = await res.json();
      setAiInsight(data);
    } catch {
      // Optional enhancement fails quietly
    } finally {
      setAiLoading(false);
    }
  };

  useEffect(() => {
    if (!useGemini || !comparison?.products || comparison.products.length < 2 || aiInsight || aiLoading) {
      return;
    }
    fetchGeminiComparison();
  }, [useGemini, comparison]);

  if (!Array.isArray(products) || products.length < 2) {
    return null;
  }

  const comparedItems = comparison?.products || [];
  const shared = Array.isArray(comparison?.shared_ingredients) ? comparison.shared_ingredients : [];

  return (
    <div>
      {loading && (
        <div className="rounded-2xl bg-white/60 p-8 text-center text-sm text-[#536849]">
          Comparing ingredients, safety flags, and skin profile match...
        </div>
      )}

      {error && !loading && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          {error}
        </div>
      )}

      {!loading && !error && comparedItems.length === 2 && (
        <>
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#c9dec0] bg-[#edf2e8]/85 p-4 text-sm text-[#244b38]">
            <div className="min-w-0 flex-1">
              <p className="font-semibold">
                {comparison.winner_name && comparison.winner_name !== "Tie"
                  ? `Recommended pick: ${comparison.winner_name}`
                  : "Comparison Result"}
              </p>
              <p className="mt-1 leading-6 text-[#355c45]">{comparison?.comparison_summary}</p>
            </div>
            <button
              type="button"
              onClick={() => {
                if (onToggleGemini) {
                  onToggleGemini(!useGemini);
                } else {
                  fetchGeminiComparison();
                }
              }}
              disabled={aiLoading}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#244b38] px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-[#173827] disabled:opacity-60"
            >
              <Sparkles size={14} />
              {aiLoading
                ? "Asking Gemini AI..."
                : aiInsight?.ai_powered
                  ? "Gemini AI Active"
                  : "Ask Gemini AI to Compare"}
            </button>
          </div>

          {aiInsight && (
            <div className="mb-5 rounded-2xl border border-[#c8dac1] bg-gradient-to-br from-[#244b38]/95 to-[#355c45]/95 p-4 text-white shadow-md">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-[#cde0c8]">
                <Sparkles size={14} />
                {aiInsight.ai_powered ? "Gemini AI Comparison Verdict" : "Smart Comparison Summary"}
              </div>
              <p className="mt-2 text-sm leading-6 text-[#eff5ec]">{aiInsight.ai_summary}</p>
              {aiInsight.layering_note && (
                <p className="mt-2 rounded-xl bg-white/10 px-3 py-2 text-xs text-[#dce9d8]">
                  <span className="font-semibold">Routine pairing: </span>
                  {aiInsight.layering_note}
                </p>
              )}
            </div>
          )}

          <div className="grid gap-4 md:grid-cols-2">
            {comparedItems.map((item, idx) => (
              <CompareColumn
                key={item.product_id}
                item={item}
                isWinner={
                  Boolean(comparison?.winner_product_id) &&
                  comparison.winner_product_id === item.product_id
                }
                aiNote={idx === 0 ? aiInsight?.product_a_note : aiInsight?.product_b_note}
                onAddToRoutine={onAddToRoutine}
              />
            ))}
          </div>

          {shared.length > 0 && (
            <div className="mt-5 rounded-2xl bg-white/60 p-4">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">
                Shared Ingredients
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {shared.map((ing) => (
                  <span
                    key={ing}
                    className="rounded-full bg-white px-2.5 py-0.5 text-xs text-[#3f5937] ring-1 ring-[#dce4d8]"
                  >
                    {ing}
                  </span>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default function ProductCompareModal({
  open,
  products = [],
  profile,
  onClose,
  onAddToRoutine,
}) {
  const [useGemini, setUseGemini] = useState(false);

  if (!open || products.length < 2) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#183b2d]/45 p-4 backdrop-blur-md"
      role="dialog"
      aria-modal="true"
      aria-label="Product Comparison"
    >
      <div className="glass-surface max-h-[90vh] w-full max-w-4xl overflow-y-auto rounded-3xl p-5 shadow-2xl sm:p-7">
        <div className="mb-5 flex items-start justify-between gap-3 border-b border-white/60 pb-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#718365]">
              Side-by-Side Comparison
            </p>
            <h2 className="mt-1 font-serif text-2xl font-semibold text-[#20382b] sm:text-3xl">
              Compare Two Products
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close comparison"
            className="rounded-xl bg-white/75 p-2 text-[#536849] transition hover:bg-white"
          >
            <X size={20} />
          </button>
        </div>

        <CompareResultsView
          products={products}
          profile={profile}
          useGemini={useGemini}
          onToggleGemini={setUseGemini}
          onAddToRoutine={onAddToRoutine}
        />
      </div>
    </div>
  );
}
