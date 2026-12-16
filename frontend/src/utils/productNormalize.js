/**
 * Normalize a product object from Catalog Search, Shop, Recommendations, Analysis, or Web Lookup
 * into one consistent shape for Routine shelves and Side-by-Side Comparison.
 */
export function normalizeProductItem(product) {
  const name =
    product?.product_name ||
    product?.productName ||
    product?.name ||
    product?.title ||
    "Skincare Product";
  const pid =
    product?.product_id ||
    product?.id ||
    `${String(product?.brand || "brand").toLowerCase()}-${String(name).toLowerCase()}`;
  return {
    product_id: String(pid),
    product_name: name,
    brand: product?.brand || "",
    category: product?.category || product?.normalized_category || "Skincare",
    ingredients: Array.isArray(product?.ingredients) ? product.ingredients : [],
    price: product?.price ?? null,
    price_usd: product?.price_usd ?? null,
    rating: product?.rating ?? null,
    image_url: product?.image_url || product?.imageUrl || null,
    product_url: product?.product_url || product?.url || null,
  };
}
