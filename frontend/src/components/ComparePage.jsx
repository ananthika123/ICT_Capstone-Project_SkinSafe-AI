import { useEffect, useState } from "react";
import {
  ArrowLeft,
  ArrowLeftRight,
  Search,
  Sparkles,
  X,
} from "lucide-react";
import { CompareResultsView } from "./ProductCompareModal";
import { searchCatalogWithAutoWeb } from "../utils/webSearch";
import { normalizeProductItem } from "../utils/productNormalize";
import ProductImageBox from "./ProductImageBox";

function SearchProductSlot({ label, selected, onSelect, onClear }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");

  useEffect(() => {
    const q = query.trim();
    if (q.length < 3) {
      setResults([]);
      setStatusMessage("");
      setLoading(false);
      return;
    }
    const controller = new AbortController();
    let active = true;
    const timer = setTimeout(async () => {
      setLoading(true);
      setStatusMessage("Searching catalog...");
      try {
        const res = await searchCatalogWithAutoWeb(q, {
          signal: controller.signal,
          onWebSearching: () => {
            if (active) setStatusMessage("Not in local catalog — looking up online...");
          },
        });
        if (active) {
          setResults(res.products);
          setStatusMessage(res.message);
        }
      } catch (err) {
        if (active && err?.name !== "AbortError") {
          setResults([]);
          setStatusMessage(err?.message || "Could not search products right now.");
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
  }, [query]);

  const title = selected?.product_name || selected?.name;
  const rawImg = selected?.image_url || selected?.imageUrl;

  return (
    <div className="glass-surface rounded-2xl p-4 sm:p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-[0.14em] text-[#718365]">
          {label}
        </span>
        {selected && (
          <button
            type="button"
            onClick={onClear}
            className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-stone-500 hover:bg-stone-100 hover:text-rose-600"
          >
            <X size={13} /> Change
          </button>
        )}
      </div>

      {selected ? (
        <div className="flex items-center gap-3.5 rounded-xl border border-white/70 bg-white/75 p-3">
          <div className="flex h-16 w-16 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-white p-1.5">
            <ProductImageBox
              src={rawImg}
              alt={title}
              iconSize={22}
              badgeClassName="text-[#627a52]"
            />
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate font-semibold text-[#20382b]">{title}</p>
            <p className="truncate text-xs text-[#69756a]">
              {[selected.brand, selected.category || selected.normalized_category]
                .filter(Boolean)
                .join(" · ")}
            </p>
            {typeof selected.price === "number" && (
              <p className="mt-1 text-xs font-semibold text-emerald-700">₹{selected.price}</p>
            )}
          </div>
        </div>
      ) : (
        <div>
          <div className="relative">
            <Search size={16} className="pointer-events-none absolute left-3.5 top-3 text-[#7d887d]" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search brand or product (e.g. Minimalist, CeraVe, Plum)..."
              className="w-full rounded-xl border border-[#dce4d8] bg-white/85 py-2.5 pl-10 pr-4 text-sm outline-none transition focus:border-[#4e7257] focus:ring-2 focus:ring-[#4e7257]/20"
            />
          </div>
          {(loading || statusMessage) && (
            <p className="mt-2 text-xs text-[#3f5937]" role="status">
              {statusMessage || "Searching..."}
            </p>
          )}
          {results.length > 0 && (
            <ul className="mt-2.5 max-h-56 space-y-1.5 overflow-y-auto pr-1">
              {results.slice(0, 6).map((item) => (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => {
                      onSelect(item);
                      setQuery("");
                      setResults([]);
                      setStatusMessage("");
                    }}
                    className="flex w-full items-center justify-between gap-2 rounded-xl border border-white/70 bg-white/80 px-3 py-2 text-left transition hover:border-[#aab69e] hover:bg-[#edf2e8]"
                  >
                    <div className="min-w-0">
                      <span className="flex items-center gap-1.5 truncate text-sm font-medium text-[#20382b]">
                        <span className="truncate">{item.name}</span>
                        {item.source === "gemini-web" && (
                          <span className="shrink-0 rounded-full bg-[#edf2e8] px-2 py-0.5 text-[10px] font-semibold text-[#3f5937]">
                            Web
                          </span>
                        )}
                      </span>
                      <span className="block truncate text-xs text-[#69756a]">
                        {item.brand} · {item.normalized_category}
                      </span>
                    </div>
                    {typeof item.price === "number" && (
                      <span className="shrink-0 text-xs font-semibold text-emerald-700">
                        ₹{item.price}
                      </span>
                    )}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

export default function ComparePage({
  profile,
  initialProducts = [],
  onBack,
  onAddToRoutine,
}) {
  const [slotA, setSlotA] = useState(initialProducts[0] || null);
  const [slotB, setSlotB] = useState(initialProducts[1] || null);
  const [useGemini, setUseGemini] = useState(true);

  const handleSwap = () => {
    setSlotA(slotB);
    setSlotB(slotA);
  };

  const readyProducts = slotA && slotB ? [normalizeProductItem(slotA), normalizeProductItem(slotB)] : [];

  return (
    <main className="min-h-screen px-4 py-6 text-[#20382b] sm:px-8 sm:py-10">
      <div className="mx-auto max-w-6xl">
        <button
          type="button"
          onClick={onBack}
          className="glass-surface-soft mb-5 inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium text-[#536849] transition hover:bg-white/80"
        >
          <ArrowLeft size={18} />
          Back
        </button>

        <header className="relative mb-7 overflow-hidden rounded-3xl border border-white/20 bg-gradient-to-br from-[#1f4433] via-[#355c45] to-[#567454] p-6 text-white shadow-xl sm:p-8">
          <div className="pointer-events-none absolute -right-10 -top-16 h-56 w-56 rounded-full bg-white/15 blur-2xl" />
          <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="glass-dark mb-3 inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium">
                <Sparkles size={14} /> Side-by-Side Comparison
              </div>
              <h1 className="font-serif text-3xl font-semibold tracking-tight sm:text-4xl">
                Search & Compare Products
              </h1>
              <p className="mt-2 max-w-2xl text-sm text-[#e1ebda]">
                Pick any two products from the catalog to compare their safety score, flagged ingredients, active benefits, price, and optional Gemini AI verdict.
              </p>
            </div>
            <label className="glass-dark flex cursor-pointer items-center gap-2.5 rounded-2xl px-4 py-3 text-xs font-medium text-white">
              <input
                type="checkbox"
                checked={useGemini}
                onChange={(e) => setUseGemini(e.target.checked)}
                className="rounded border-white/40"
              />
              Include Gemini AI verdict
            </label>
          </div>
        </header>

        <section className="mb-7">
          <div className="grid gap-4 md:grid-cols-[1fr_auto_1fr] md:items-start">
            <SearchProductSlot
              label="Product 1"
              selected={slotA}
              onSelect={(prod) => setSlotA(normalizeProductItem(prod))}
              onClear={() => setSlotA(null)}
            />

            <div className="flex items-center justify-center md:pt-12">
              <button
                type="button"
                onClick={handleSwap}
                disabled={!slotA && !slotB}
                className="glass-surface-soft inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2.5 text-xs font-semibold text-[#244b38] transition hover:bg-white disabled:opacity-40"
                title="Swap products"
              >
                <ArrowLeftRight size={15} /> Swap
              </button>
            </div>

            <SearchProductSlot
              label="Product 2"
              selected={slotB}
              onSelect={(prod) => setSlotB(normalizeProductItem(prod))}
              onClear={() => setSlotB(null)}
            />
          </div>
        </section>

        {readyProducts.length === 2 ? (
          <section className="glass-surface rounded-3xl p-5 sm:p-6">
            <CompareResultsView
              products={readyProducts}
              profile={profile}
              useGemini={useGemini}
              onToggleGemini={setUseGemini}
              onAddToRoutine={onAddToRoutine}
            />
          </section>
        ) : (
          <div className="glass-surface rounded-2xl p-8 text-center text-sm text-[#69756a]">
            Search and select two products above to compare them side by side against your skin profile.
          </div>
        )}
      </div>
    </main>
  );
}
