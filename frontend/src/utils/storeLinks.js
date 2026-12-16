export function buildOnlineStoreLinks(title, brand) {
  const cleanTitle = String(title || "").trim();
  const cleanBrand = String(brand || "").trim();
  const query =
    cleanBrand && !cleanTitle.toLowerCase().includes(cleanBrand.toLowerCase())
      ? `${cleanBrand} ${cleanTitle}`
      : cleanTitle;
  if (!query) return [];
  const encoded = encodeURIComponent(query);
  return [
    { label: "Google Shopping", href: `https://www.google.com/search?tbm=shop&q=${encoded}` },
    { label: "Amazon", href: `https://www.amazon.in/s?k=${encoded}` },
    { label: "Nykaa", href: `https://www.nykaa.com/search/result/?q=${encoded}` },
    { label: "Flipkart", href: `https://www.flipkart.com/search?q=${encoded}` },
  ];
}
