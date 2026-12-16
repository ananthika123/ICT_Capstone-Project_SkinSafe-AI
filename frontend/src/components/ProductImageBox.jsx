import { useEffect, useState } from "react";
import { Droplets } from "lucide-react";

/**
 * Shared product thumbnail box with safe HTTPS validation, no-referrer policy,
 * automatic error-state reset on src change, and a clean placeholder fallback.
 */
export default function ProductImageBox({
  src,
  alt = "Product",
  categoryLabel = "",
  className = "h-full w-full",
  iconSize = 24,
  placeholderClassName = "flex flex-col items-center gap-1.5 text-stone-400",
  badgeClassName = "flex h-12 w-12 items-center justify-center rounded-2xl bg-[#edf2e8] text-[#627a52]",
  showLabel = false,
}) {
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setFailed(false);
  }, [src]);

  const validUrl =
    !failed && /^https?:\/\//i.test(String(src || "").trim())
      ? String(src).trim()
      : "";

  if (validUrl) {
    return (
      <img
        src={validUrl}
        alt={alt}
        loading="lazy"
        referrerPolicy="no-referrer"
        onError={() => setFailed(true)}
        className={`${className} object-contain`}
      />
    );
  }

  return (
    <div className={placeholderClassName}>
      <span className={badgeClassName}>
        <Droplets size={iconSize} />
      </span>
      {showLabel && (
        <span className="text-[11px] font-medium text-stone-400">
          {categoryLabel || "Cosmetic product"}
        </span>
      )}
    </div>
  );
}
