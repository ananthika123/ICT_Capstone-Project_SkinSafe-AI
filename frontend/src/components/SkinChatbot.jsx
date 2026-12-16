import { useEffect, useMemo, useRef, useState } from "react";
import {
  ExternalLink,
  MessageCircle,
  RotateCcw,
  Send,
  Sparkles,
  X,
} from "lucide-react";

const API_BASE_URL = "http://127.0.0.1:8000";

function buildCompactAnalysisContext(productData) {
  if (!productData) return null;
  const payload =
    productData?.analysisResult ||
    productData?.analysis_result ||
    productData?.result ||
    {};
  const analyzed = Array.isArray(payload?.ingredient_analysis)
    ? payload.ingredient_analysis
    : [];
  const recs = Array.isArray(payload?.recommendations)
    ? payload.recommendations
    : [];
  const similar = Array.isArray(payload?.similar_products)
    ? payload.similar_products
    : [];

  return {
    product_name:
      productData.productName ||
      productData.product_name ||
      productData.name ||
      "Analyzed product",
    category: productData.category || "Not specified",
    dataset_benefits: Array.isArray(payload?.dataset_benefits)
      ? payload.dataset_benefits
      : [],
    conflicts: analyzed
      .filter((i) => i?.allergy_conflict || i?.avoid_list_conflict)
      .map((i) => i?.matched_name || i?.input),
    harmful_substances: analyzed
      .filter((i) => i?.harmful_substance)
      .map((i) => ({
        ingredient: i?.matched_name || i?.input,
        categories: i?.harmful_categories || [],
      })),
    top_ingredients: analyzed
      .slice(0, 12)
      .map((i) => i?.matched_name || i?.input)
      .filter(Boolean),
    similar_products: similar.slice(0, 3).map((s) => ({
      name: s.product_name,
      brand: s.brand,
      category: s.category,
      similarity: s.similarity,
    })),
    top_recommendations: recs.slice(0, 4).map((r) => ({
      name: r.product_name,
      brand: r.brand,
      category: r.category,
      price: r.price,
    })),
  };
}

export default function SkinChatbot({ skinProfile, analysisContext }) {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [interactionId, setInteractionId] = useState(null);
  const [aiMode, setAiMode] = useState(null);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hi! I'm your SkinSafe AI assistant. Ask me about skincare ingredients, routines, skin concerns, or products to try.",
      products: [],
    },
  ]);

  const scrollRef = useRef(null);
  const compactContext = useMemo(
    () => buildCompactAnalysisContext(analysisContext),
    [analysisContext]
  );

  const quickPrompts = compactContext
    ? [
        "Is this product suitable for my skin?",
        "Explain the main ingredients & benefits",
        "How do the recommended options compare?",
      ]
    : [
        "Best ingredients for acne & oily skin?",
        "What should sensitive skin avoid?",
        "Build a gentle routine for my profile",
      ];

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, open, loading]);

  const resetChat = () => {
    setInteractionId(null);
    setAiMode(null);
    setMessages([
      {
        role: "assistant",
        text: "Started a fresh conversation. Ask me anything about your skin profile, ingredients, or product recommendations!",
        products: [],
      },
    ]);
  };

  const sendMessage = async (textOverride) => {
    const query = String(textOverride ?? input).trim();
    if (!query || loading) return;

    if (!textOverride) setInput("");
    setMessages((prev) => [...prev, { role: "user", text: query }]);
    setLoading(true);

    let activeProfile = skinProfile;
    if (!activeProfile) {
      try {
        activeProfile = JSON.parse(localStorage.getItem("skinProfile") || "null");
      } catch {
        activeProfile = null;
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: query,
          previous_interaction_id: interactionId,
          skin_profile: activeProfile,
          analysis_context: compactContext,
        }),
      });

      if (!response.ok) {
        throw new Error("Could not reach the SkinSafe AI assistant.");
      }

      const data = await response.json();
      setInteractionId(data?.interaction_id || null);
      setAiMode(Boolean(data?.ai_powered));
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: data?.reply || "I could not generate a response right now.",
          products: Array.isArray(data?.suggested_products)
            ? data.suggested_products
            : [],
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: "Unable to connect to the backend chat service. Please make sure the FastAPI server is running on port 8000.",
          products: [],
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col items-end gap-3">
      {open && (
        <section
          aria-label="SkinSafe AI Assistant"
          className="glass-surface flex h-[520px] max-h-[80vh] w-[92vw] max-w-md flex-col overflow-hidden rounded-3xl shadow-2xl"
        >
          <header className="flex items-center justify-between bg-gradient-to-r from-[#183b2d] to-[#244b38] px-4 py-3.5 text-white">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/15">
                <Sparkles size={18} className="text-[#dce9d8]" />
              </span>
              <div>
                <h2 className="text-sm font-semibold">SkinSafe AI Chat</h2>
                <p className="text-[11px] text-[#c9d9b9]">
                  Personal Skin & Ingredient Guide
                </p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={resetChat}
                title="New conversation"
                aria-label="Start new chat"
                className="rounded-lg p-1.5 text-white/80 transition hover:bg-white/15 hover:text-white"
              >
                <RotateCcw size={16} />
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Close chat"
                className="rounded-lg p-1.5 text-white/80 transition hover:bg-white/15 hover:text-white"
              >
                <X size={18} />
              </button>
            </div>
          </header>

          <div
            ref={scrollRef}
            className="flex-1 space-y-3 overflow-y-auto px-4 py-4"
          >
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex flex-col ${
                  msg.role === "user" ? "items-end" : "items-start"
                }`}
              >
                <div
                  className={`max-w-[85%] whitespace-pre-line rounded-2xl px-3.5 py-2.5 text-sm leading-6 ${
                    msg.role === "user"
                      ? "bg-[#244b38] text-white shadow-sm"
                      : "glass-surface-soft text-[#20382b]"
                  }`}
                >
                  {msg.text}
                </div>

                {Array.isArray(msg.products) && msg.products.length > 0 && (
                  <div className="mt-2 flex max-w-[90%] flex-wrap gap-1.5">
                    {msg.products.slice(0, 3).map((prod, pIdx) => (
                      <a
                        key={prod.id || pIdx}
                        href={prod.url || "#"}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-full border border-white/70 bg-white/75 px-2.5 py-1 text-[11px] font-medium text-[#244b38] shadow-xs backdrop-blur-md hover:bg-white"
                      >
                        <span>
                          {prod.brand ? `${prod.brand} ` : ""}
                          {prod.name}
                        </span>
                        {prod.url && <ExternalLink size={10} />}
                      </a>
                    ))}
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex items-start">
                <div className="glass-surface-soft rounded-2xl px-3.5 py-2 text-xs text-[#58745a]">
                  Thinking about your skin query...
                </div>
              </div>
            )}
          </div>

          <div className="border-t border-white/60 bg-white/45 px-3 py-2.5 backdrop-blur-md">
            <div className="mb-2 flex flex-wrap gap-1.5">
              {quickPrompts.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => sendMessage(prompt)}
                  disabled={loading}
                  className="rounded-full border border-white/70 bg-white/70 px-2.5 py-1 text-[11px] font-medium text-[#355c45] transition hover:bg-white disabled:opacity-50"
                >
                  {prompt}
                </button>
              ))}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
              className="flex items-center gap-2"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about ingredients, skin concerns, routines..."
                className="flex-1 rounded-xl border border-white/75 bg-white/80 px-3 py-2 text-sm text-[#20382b] outline-none placeholder:text-[#758273] focus:border-[#58745a]"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                aria-label="Send message"
                className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#244b38] text-white transition hover:bg-[#173827] disabled:opacity-50"
              >
                <Send size={16} />
              </button>
            </form>
          </div>
        </section>
      )}

      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex items-center gap-2 rounded-full border border-white/30 bg-gradient-to-r from-[#183b2d] to-[#244b38] px-5 py-3.5 text-sm font-semibold text-white shadow-xl backdrop-blur-xl transition hover:scale-[1.02]"
      >
        <MessageCircle size={18} className="text-[#dce9d8]" />
        <span>{open ? "Close Skin Chat" : "Ask SkinSafe AI"}</span>
      </button>
    </div>
  );
}
