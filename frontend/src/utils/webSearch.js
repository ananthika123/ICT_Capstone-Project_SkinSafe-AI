const API_BASE_URL = "http://127.0.0.1:8000";

const _webSearchCache = new Map();

/**
 * Look up products missing from the local dataset using Gemini Search Grounding.
 */
export async function searchWebProductsWithGemini(query, { signal } = {}) {
  const trimmed = String(query || "").trim();
  if (trimmed.length < 3) {
    return { products: [], message: "" };
  }

  const cacheKey = trimmed.toLowerCase();
  if (_webSearchCache.has(cacheKey)) {
    return _webSearchCache.get(cacheKey);
  }

  const response = await fetch(
    `${API_BASE_URL}/products/web-search?q=${encodeURIComponent(trimmed)}`,
    { signal }
  );
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data?.detail || "Online product search failed.");
  }

  const result = {
    products: Array.isArray(data?.products) ? data.products : [],
    aiPowered: Boolean(data?.ai_powered),
    message: data?.message || "",
  };
  if (result.products.length > 0) {
    _webSearchCache.set(cacheKey, result);
  }
  return result;
}

/**
 * Search local catalog first, and automatically fall back to live web search
 * via Gemini when no local matches are found.
 */
export async function searchCatalogWithAutoWeb(
  query,
  { signal, onWebSearching } = {}
) {
  const trimmed = String(query || "").trim();
  if (trimmed.length < 3) {
    return { products: [], fromWeb: false, message: "" };
  }

  const response = await fetch(
    `${API_BASE_URL}/products/search?q=${encodeURIComponent(trimmed)}`,
    { signal }
  );
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data?.detail || "Product search failed.");
  }

  const localProducts = Array.isArray(data?.products) ? data.products : [];
  if (localProducts.length > 0) {
    return { products: localProducts, fromWeb: false, message: "" };
  }

  if (trimmed.length < 4) {
    return {
      products: [],
      fromWeb: false,
      message: "Keep typing to search online automatically.",
    };
  }

  onWebSearching?.();
  const webRes = await searchWebProductsWithGemini(trimmed, { signal });
  return {
    products: webRes.products,
    fromWeb: webRes.products.length > 0,
    message:
      webRes.products.length > 0
        ? "Found online — select a product below:"
        : webRes.message || "No matching product with an ingredient list was found.",
  };
}
