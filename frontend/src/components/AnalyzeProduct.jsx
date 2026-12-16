import { useState, useEffect, useRef } from "react";
import {
  ArrowLeft,
  Upload,
  Camera,
  X,
  Sparkles,
  Check,
  Image as ImageIcon,
  Search,
} from "lucide-react";
import { searchCatalogWithAutoWeb } from "../utils/webSearch";

const skinConcernOptions = [
  "Acne",
  "Dark spots",
  "Pigmentation",
  "Dryness",
  "Oiliness",
  "Sensitive skin",
  "Redness",
  "Uneven skin tone",
  "Fine lines",
  "Dull skin",
];

const productCategories = [
  "Moisturizer",
  "Cleanser",
  "Serum",
  "Sunscreen",
  "Toner",
  "Exfoliator",
  "Eye Cream",
  "Face Mask",
  "Any category",
  "All Cosmetics",
  "Hair Care",
  "Body Care",
  "Bath & Shower",
  "Lip Care",
  "Hand & Foot Care",
  "Makeup",
  "Deodorant",
  "Oral Care",
  "Fragrance",
  "Nail Care",
  "Shaving",
  "Baby Care",
  "Kit / Set",
  "Self-Tanner",
  "Other",
];

function inferCategoryFromOcrText(rawText) {
  const text = String(rawText || "").toLowerCase();
  if (!text) return "";
  if (/(eye cream|eye gel|eye serum|under eye|under-eye)/.test(text)) return "Eye Cream";
  if (/(sunscreen|sunblock|sun protection|\bspf\b)/.test(text)) return "Sunscreen";
  if (/(cleanser|face wash|facial wash|cleansing gel|cleansing foam)/.test(text)) return "Cleanser";
  if (/(moisturizer|moisturiser|moisturizing cream|day cream|night cream|hydrating cream|face cream|lotion)/.test(text)) return "Moisturizer";
  if (/(serum|ampoule)/.test(text)) return "Serum";
  if (/(toner|tonic)/.test(text)) return "Toner";
  if (/(exfoliator|exfoliating|scrub|peeling)/.test(text)) return "Exfoliator";
  if (/(face mask|facial mask|sheet mask|clay mask)/.test(text)) return "Face Mask";
  return "";
}

const API_BASE_URL = "http://127.0.0.1:8000";

export default function AnalyzeProduct({ onBack, onAnalyze }) {
  const [image, setImage] = useState(null);
  const [imagePreview, setImagePreview] = useState("");
  const [productName, setProductName] = useState("");
  const [productSearch, setProductSearch] = useState("");
  const [productSearchResults, setProductSearchResults] = useState([]);
  const [productSearchMessage, setProductSearchMessage] = useState("");
  const [productSearchLoading, setProductSearchLoading] = useState(false);
  const [selectedCatalogProduct, setSelectedCatalogProduct] = useState(null);
  const [category, setCategory] = useState("");
  const [categoryTouched, setCategoryTouched] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [autoCategoryInfo, setAutoCategoryInfo] = useState("");
  const [concerns, setConcerns] = useState([]);
  const [ingredientsText, setIngredientsText] = useState("");
  const [fragranceFree, setFragranceFree] = useState(false);
  const [maxBudget, setMaxBudget] = useState("");
  const [ocrLoading, setOcrLoading] = useState(false);
  const [ocrStatus, setOcrStatus] = useState("");
  const [ocrError, setOcrError] = useState("");
  const [ocrThreshold, setOcrThreshold] = useState(false);
  const [error, setError] = useState("");
  const [cameraOpen, setCameraOpen] = useState(false);
  const [cameraLoading, setCameraLoading] = useState(false);
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const cameraInputRef = useRef(null);
  const ocrRawTextRef = useRef("");

  const predictCategoryFromBackend = async (ingredientList, rawText = "") => {
    if (!Array.isArray(ingredientList) || ingredientList.length === 0) return;

    const localMatch = inferCategoryFromOcrText(rawText);
    if (localMatch && !categoryTouched) {
      setCategory(localMatch);
      setAutoCategoryInfo(`Auto-detected from label text: ${localMatch}`);
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/predict-category`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ingredients: ingredientList,
          raw_text: rawText,
        }),
      });
      if (!response.ok) return;
      const prediction = await response.json();
      if (prediction?.category && !categoryTouched) {
        setCategory(prediction.category);
        setAutoCategoryInfo(
          prediction.confidence === "high"
            ? `Auto-detected: ${prediction.category} (change if needed)`
            : `Suggested guess: ${prediction.category} (verify before analyzing)`
        );
      }
    } catch {
      // Backend prediction is optional; user can still choose manually.
    }
  };

  useEffect(() => {
    if (categoryTouched) return undefined;
    const parsed = ingredientsText
      .split(/[,;\n]+/)
      .map((item) => item.trim())
      .filter(Boolean);
    if (parsed.length < 3) return undefined;

    const timer = setTimeout(() => {
      predictCategoryFromBackend(parsed, ocrRawTextRef.current);
    }, 350);

    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ingredientsText, categoryTouched]);

  useEffect(() => {
    const query = productSearch.trim();
    if (selectedCatalogProduct || query.length < 3) {
      setProductSearchResults([]);
      setProductSearchMessage("");
      setProductSearchLoading(false);
      return undefined;
    }

    const controller = new AbortController();
    let active = true;
    const timer = setTimeout(async () => {
      setProductSearchLoading(true);
      setProductSearchMessage("");
      try {
        const res = await searchCatalogWithAutoWeb(query, {
          signal: controller.signal,
          onWebSearching: () => {
            if (active) setProductSearchMessage("Not in local catalog — looking up online...");
          },
        });
        if (active) {
          setProductSearchResults(res.products);
          setProductSearchMessage(res.message);
        }
      } catch (searchError) {
        if (active && searchError?.name !== "AbortError") {
          setProductSearchResults([]);
          setProductSearchMessage(
            searchError?.message || "Could not search the product catalogue."
          );
        }
      } finally {
        if (active) setProductSearchLoading(false);
      }
    }, 550);

    return () => {
      active = false;
      clearTimeout(timer);
      controller.abort();
    };
  }, [productSearch, selectedCatalogProduct]);

  // Extract ingredients from an uploaded or captured product label.
  const runOcrExtraction = async (file, useThreshold = ocrThreshold) => {
    if (!file) return;
    setOcrLoading(true);
    setOcrError("");
    setOcrStatus("Reading ingredients from your product photo...");

    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(
        `${API_BASE_URL}/ocr?threshold=${useThreshold ? "true" : "false"}&normalize=true`,
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data?.detail || "OCR extraction failed.");
      }

      const rawNormalized = Array.isArray(data?.normalized_ingredients)
        ? data.normalized_ingredients
        : [];
      const ingredientOnlyList = rawNormalized
        .filter((item) => item?.is_ingredient !== false)
        .map((item) => item?.normalized || item?.ocr)
        .filter(Boolean);
      const normalizedList = rawNormalized
        .map((item) => item?.normalized || item?.ocr)
        .filter(Boolean);
      const fallbackList = Array.isArray(data?.ingredients) ? data.ingredients : [];
      const extracted =
        ingredientOnlyList.length > 0
          ? ingredientOnlyList
          : fallbackList.length > 0
            ? fallbackList
            : normalizedList;

      if (extracted.length > 0) {
        ocrRawTextRef.current = data?.raw_text || "";
        setIngredientsText(extracted.join(", "));
        if (!categoryTouched) {
          predictCategoryFromBackend(extracted, ocrRawTextRef.current);
        }
        setOcrStatus(
          `Extracted ${extracted.length} ingredient${extracted.length === 1 ? "" : "s"} from photo. Review or edit below before analyzing.`
        );
      } else if (
        data?.raw_text &&
        String(data.raw_text).trim() &&
        String(data.raw_text).trim().split(/\s+/).length <= 15
      ) {
        ocrRawTextRef.current = String(data.raw_text).trim();
        setIngredientsText(ocrRawTextRef.current);
        if (!categoryTouched) {
          predictCategoryFromBackend([ocrRawTextRef.current], ocrRawTextRef.current);
        }
        setOcrStatus(
          "Extracted text from photo. Separate ingredients with commas if needed before analyzing."
        );
      } else {
        setOcrStatus("");
        setOcrError(
          "No ingredients were detected from this photo. Try turning on Enhance text contrast or type the ingredient list below."
        );
      }
    } catch (err) {
      setOcrStatus("");
      setOcrError(
        err?.message ||
          "Could not read the photo right now. Make sure the backend is running, or enter ingredients manually below."
      );
    } finally {
      setOcrLoading(false);
    }
  };

  // Stop the camera whenever the camera window is closed or the page is left.
  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setCameraOpen(false);
    setCameraLoading(false);
  };

  // Open the live camera using the browser camera permission.
  const openCamera = async () => {
    setError("");

    if (!navigator.mediaDevices?.getUserMedia) {
      // Fallback for browsers that do not support live camera access.
      cameraInputRef.current?.click();
      return;
    }

    setCameraOpen(true);
    setCameraLoading(true);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } },
        audio: false,
      });

      streamRef.current = stream;

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraLoading(false);
    } catch (cameraError) {
      console.error("Could not open camera:", cameraError);
      stopCamera();

      if (cameraError.name === "NotAllowedError" || cameraError.name === "PermissionDeniedError") {
        setError("Camera permission was blocked. Allow camera access in your browser settings and try again.");
      } else if (cameraError.name === "NotFoundError" || cameraError.name === "DevicesNotFoundError") {
        setError("No camera was found on this device. Please use Upload Photo instead.");
      } else {
        setError("Unable to open the camera. Please check camera permissions or use Upload Photo.");
      }
    }
  };

  // Capture the current camera frame and use it as the selected product photo.
  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight) {
      setError("Camera is not ready yet. Please wait a moment and try again.");
      return;
    }

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const context = canvas.getContext("2d");
    context.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob((blob) => {
      if (!blob) {
        setError("Could not capture the photo. Please try again.");
        return;
      }

      const photoFile = new File([blob], `skinsafe-photo-${Date.now()}.jpg`, {
        type: "image/jpeg",
      });

      if (imagePreview) URL.revokeObjectURL(imagePreview);
      setImage(photoFile);
      setImagePreview(URL.createObjectURL(photoFile));
      setSelectedCatalogProduct(null);
      setProductSearch("");
      setProductName("");
      setError("");
      stopCamera();
      runOcrExtraction(photoFile);
    }, "image/jpeg", 0.92);
  };

  // Clean up image preview URL
  useEffect(() => {
    return () => {
      if (imagePreview) {
        URL.revokeObjectURL(imagePreview);
      }
    };
  }, [imagePreview]);

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  // Select image
  const handleImageChange = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    if (!file.type.startsWith("image/")) {
      setError("Please select a valid product image.");
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("Image size must be less than 5 MB.");
      return;
    }

    setError("");

    if (imagePreview) {
      URL.revokeObjectURL(imagePreview);
    }

    setImage(file);
    setImagePreview(URL.createObjectURL(file));
    setSelectedCatalogProduct(null);
    setProductSearch("");
    setProductName("");
    runOcrExtraction(file);
  };

  // Remove selected image
  const removeImage = () => {
    if (imagePreview) {
      URL.revokeObjectURL(imagePreview);
    }

    setImage(null);
    setImagePreview("");
    setOcrStatus("");
    setOcrError("");
    setError("");
  };

  // Toggle skin concern
  const toggleConcern = (concern) => {
    setConcerns((previous) =>
      previous.includes(concern)
        ? previous.filter((item) => item !== concern)
        : [...previous, concern]
    );
  };

  const selectCatalogProduct = (product) => {
    setSelectedCatalogProduct(product);
    setProductName(product.name);
    setProductSearch(`${product.brand} ${product.name}`);
    setProductSearchResults([]);
    setProductSearchMessage("");
    setIngredientsText(product.ingredients.join(", "));
    setCategory(product.normalized_category);
    setCategoryTouched(true);
    setAutoCategoryInfo(
      product.source === "gemini-web"
        ? `Loaded online ingredient details for ${product.name}.`
        : `Loaded product ingredients for ${product.name}. Verify them against the product packaging.`
    );
    setImage(null);
    setImagePreview("");
    setOcrStatus("");
    setOcrError("");
    setError("");
  };

  // Submit product for analysis
  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (ocrLoading || analyzing) {
      if (ocrLoading) {
        setError("Please wait while we finish reading ingredients from your photo.");
      }
      return;
    }

    if (!ingredientsText.trim()) {
      setError(
        image
          ? "No ingredients were read yet. Re-scan photo or enter the ingredient list manually."
          : "Please upload a product photo or enter the ingredient list manually."
      );
      return;
    }

    // Convert ingredient text into an array
    const ingredients = ingredientsText
      .split(/[,;\n]+/)
      .map((item) => item.trim())
      .filter(Boolean);

    if (ingredients.length < 3) {
      setError(
        "Enter at least 3 ingredients separated by commas, or search for a catalogue product above."
      );
      return;
    }

    const resolvedCategory =
      category ||
      inferCategoryFromOcrText(ocrRawTextRef.current) ||
      (image ? "Any category" : "");

    if (!resolvedCategory) {
      setError(
        "Please select the product category (e.g., Moisturizer, Cleanser, Serum) so recommendations match the same type of product."
      );
      return;
    }

    const parsedBudget =
      maxBudget && Number(maxBudget) > 0 ? Number(maxBudget) : null;

    const productData = {
      productName:
        productName ||
        (image ? "Product uploaded from photo" : "Manually entered product"),

      category: resolvedCategory || "Not specified",
      concerns,
      fragranceFree,
      maxBudget: parsedBudget,
      image,
      imagePreview,

      // Ingredient array sent to backend
      ingredients,

      analysisType: selectedCatalogProduct ? "catalog" : image ? "image" : "manual",
      ocrStatus: image ? (ocrStatus ? "extracted" : "manual_fallback") : "manual",
    };

    if (typeof onAnalyze === "function") {
      try {
        setAnalyzing(true);
        await onAnalyze(productData);
      } finally {
        setAnalyzing(false);
      }
    } else {
      setError("Unable to start analysis. Please try again.");
    }
  };

  return (
    <div className="min-h-screen px-4 py-8 sm:px-8">
      <div className="mx-auto max-w-4xl">

        {/* Back button */}
        <button
          type="button"
          onClick={onBack}
          className="glass-surface-soft mb-6 flex items-center gap-2 rounded-xl px-3.5 py-2 text-[#4d5945] transition hover:bg-white/80"
        >
          <ArrowLeft size={18} />
          Back to Dashboard
        </button>

        {/* Heading */}
        <div className="mb-8">
          <div className="mb-3 flex items-center gap-2">
            <div className="glass-surface-soft rounded-full p-2">
              <Sparkles size={20} className="text-[#617a55]" />
            </div>

            <span className="text-sm font-medium text-[#718365]">
              SkinSafe AI
            </span>
          </div>

          <h1 className="text-3xl font-bold text-[#34382f] sm:text-4xl">
            Analyze Your Product
          </h1>

          <p className="mt-3 max-w-2xl leading-7 text-[#74776d]">
            Upload a photo of your skincare product or enter its ingredients to check compatibility with your skin profile.
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="glass-surface space-y-7 rounded-3xl p-5 sm:p-8"
        >

          {/* Photo upload section */}
          <div>
            <div className="mb-4">
              <h2 className="text-lg font-semibold text-[#42483b]">
                Product Photo
              </h2>

              <p className="mt-1 text-sm text-[#777b71]">
                Upload a clear photo showing the product label or
                ingredient list.
              </p>
            </div>

            {!imagePreview ? (
              <div className="rounded-2xl border-2 border-dashed border-[#d9ddd1] bg-[#fafbf8] p-6 sm:p-10">
                <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-[#edf1e8] text-[#718365]">
                  <Camera size={30} />
                </div>

                <div className="text-center">
                  <h3 className="font-semibold text-[#59634f]">
                    Upload your skincare product photo
                  </h3>

                  <p className="mt-2 text-sm text-[#92958b]">
                    JPG, PNG, JPEG or WEBP · Maximum 5 MB
                  </p>
                </div>

                <div className="mt-6 flex flex-col justify-center gap-3 sm:flex-row">

                  {/* Upload from device */}
                  <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl bg-[#687f5b] px-5 py-3 font-medium text-white transition hover:bg-[#536849]">
                    <Upload size={18} />
                    Upload Photo

                    <input
                      type="file"
                      accept="image/*"
                      onChange={handleImageChange}
                      className="hidden"
                    />
                  </label>

                  {/* Open the device camera */}
                  <button
                    type="button"
                    onClick={openCamera}
                    className="flex items-center justify-center gap-2 rounded-xl border border-[#d9ddd1] bg-white px-5 py-3 font-medium text-[#59634f] transition hover:bg-[#f3f5ef]"
                  >
                    <Camera size={18} />
                    Take a Photo
                  </button>

                  {/* Fallback camera/file input for unsupported browsers */}
                  <input
                    ref={cameraInputRef}
                    type="file"
                    accept="image/*"
                    capture="environment"
                    onChange={handleImageChange}
                    className="hidden"
                  />
                </div>
              </div>
            ) : (
              /* Uploaded image preview */
              <div className="relative overflow-hidden rounded-2xl border border-[#e8e5dd] bg-[#fafbf8] p-4">
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-2 text-sm font-medium text-[#718365]">
                    <Check size={17} />
                    Photo uploaded successfully
                  </div>

                  <button
                    type="button"
                    onClick={removeImage}
                    className="flex items-center gap-1 rounded-lg px-3 py-2 text-sm text-[#777] transition hover:bg-red-50 hover:text-red-500"
                  >
                    <X size={16} />
                    Remove
                  </button>
                </div>

                <div className="flex min-h-[250px] items-center justify-center rounded-xl bg-white p-4">
                  <img
                    src={imagePreview}
                    alt="Uploaded skincare product"
                    className="max-h-[400px] w-full object-contain"
                  />
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2 text-sm text-[#92958b]">
                    <ImageIcon size={16} />
                    {image?.name}
                  </div>

                  <div className="flex flex-wrap items-center gap-3">
                    <label className="flex cursor-pointer items-center gap-2 text-xs text-[#59634f]">
                      <input
                        type="checkbox"
                        checked={ocrThreshold}
                        onChange={(e) => {
                          const next = e.target.checked;
                          setOcrThreshold(next);
                          runOcrExtraction(image, next);
                        }}
                        className="rounded border-[#aab69e]"
                      />
                      Enhance text contrast
                    </label>
                    <button
                      type="button"
                      onClick={() => runOcrExtraction(image, ocrThreshold)}
                      disabled={ocrLoading}
                      className="rounded-lg border border-[#d9ddd1] bg-white px-3 py-1.5 text-xs font-medium text-[#59634f] transition hover:bg-[#f3f5ef] disabled:opacity-50"
                    >
                      {ocrLoading ? "Reading..." : "Re-scan photo"}
                    </button>
                  </div>
                </div>
              </div>
            )}

            {ocrStatus && (
              <div className="mt-3 rounded-xl border border-[#d6e2cd] bg-[#f3f7ef] px-4 py-3 text-sm text-[#4c6442]">
                {ocrStatus}
              </div>
            )}

            {ocrError && (
              <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
                {ocrError}
              </div>
            )}
          </div>

          {/* Live camera dialog */}
          {cameraOpen && (
            <div
              className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4"
              role="dialog"
              aria-modal="true"
              aria-label="Take product photo"
            >
              <div className="w-full max-w-xl overflow-hidden rounded-2xl bg-white p-4 shadow-2xl">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="font-semibold text-[#42483b]">Take a product photo</h2>
                  <button
                    type="button"
                    onClick={stopCamera}
                    className="rounded-full p-2 text-[#59634f] hover:bg-[#edf1e8]"
                    aria-label="Close camera"
                  >
                    <X size={20} />
                  </button>
                </div>

                <div className="relative overflow-hidden rounded-xl bg-black">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className="max-h-[65vh] min-h-[220px] w-full object-contain"
                  />
                  {cameraLoading && (
                    <div className="absolute inset-0 flex items-center justify-center bg-black/70 text-sm text-white">
                      Opening camera...
                    </div>
                  )}
                </div>

                <p className="mt-3 text-center text-xs text-[#849084]">
                  Keep the product label and ingredient list clearly visible.
                </p>

                <div className="mt-4 flex justify-center gap-3">
                  <button
                    type="button"
                    onClick={stopCamera}
                    className="rounded-xl border border-[#d9ddd1] px-5 py-3 font-medium text-[#59634f] hover:bg-[#f3f5ef]"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={capturePhoto}
                    disabled={cameraLoading}
                    className="flex items-center gap-2 rounded-xl bg-[#687f5b] px-5 py-3 font-medium text-white hover:bg-[#536849] disabled:opacity-50"
                  >
                    <Camera size={18} />
                    Capture Photo
                  </button>
                </div>
              </div>
            </div>
          )}

          <div className="rounded-xl border border-[#e5e5dc] bg-[#fcfcfa] p-4">
            <label
              htmlFor="productSearch"
              className="mb-2 block font-medium text-[#42483b]"
            >
              Search product by name (optional)
            </label>
            <div className="relative">
              <Search
                size={18}
                className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[#92958b]"
              />
              <input
                id="productSearch"
                type="search"
                value={productSearch}
                onChange={(event) => {
                  setProductSearch(event.target.value);
                  setSelectedCatalogProduct(null);
                  setProductName("");
                }}
                placeholder="e.g., Minimalist niacinamide serum"
                autoComplete="off"
                aria-controls="productSearchResults"
                aria-expanded={productSearchResults.length > 0}
                className="w-full rounded-xl border border-[#deded6] bg-white py-3 pl-10 pr-4 outline-none transition focus:border-[#718365] focus:ring-2 focus:ring-[#718365]/20"
              />
            </div>
            <p className="mt-1.5 text-xs text-[#92958b]">
              Select a match to load its catalogue ingredient list. If it is not listed, enter the ingredients manually below.
            </p>
            {productSearchLoading && (
              <p className="mt-2 text-sm text-[#718365]" role="status">
                Searching product catalogue...
              </p>
            )}
            {productSearchMessage && (
              <p className="mt-2 text-sm text-[#536849]" role="status">
                {productSearchMessage}
              </p>
            )}
            {productSearchResults.length > 0 && (
              <ul
                id="productSearchResults"
                className="mt-3 max-h-64 space-y-2 overflow-y-auto"
                role="listbox"
                aria-label="Product matches"
              >
                {productSearchResults.map((product) => (
                  <li key={product.id}>
                    <button
                      type="button"
                      role="option"
                      aria-selected="false"
                      onClick={() => selectCatalogProduct(product)}
                      className="w-full rounded-lg border border-[#e5e5dc] bg-white px-3 py-2 text-left transition hover:border-[#aab69e] hover:bg-[#f3f5ef]"
                    >
                      <span className="flex items-center justify-between gap-2 font-medium text-[#42483b]">
                        <span>{product.name}</span>
                        {product.source === "gemini-web" && (
                          <span className="rounded-full bg-[#edf2e8] px-2 py-0.5 text-[10px] font-semibold text-[#3f5937]">
                            Web result
                          </span>
                        )}
                      </span>
                      <span className="mt-0.5 block text-xs text-[#777b71]">
                        {product.brand} · {product.normalized_category}
                        {typeof product.price === "number" ? ` · ₹${product.price}` : ""}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {selectedCatalogProduct && (
              <p className="mt-2 text-sm font-medium text-[#5d754f]" role="status">
                Selected: {selectedCatalogProduct.name}
              </p>
            )}
          </div>

          {/* Recommendation preferences (category, fragrance-free, budget) */}
          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label
                htmlFor="category"
                className="mb-2 block font-medium text-[#42483b]"
              >
                Product Category
                <span className="ml-2 text-xs font-normal text-[#92958b]">
                  Matches alternatives to this product type
                </span>
              </label>

              <select
                id="category"
                value={category}
                onChange={(event) => {
                  setCategory(event.target.value);
                  setCategoryTouched(true);
                  setAutoCategoryInfo("");
                }}
                required
                className="w-full rounded-xl border border-[#deded6] bg-[#fcfcfa] px-4 py-3 outline-none transition focus:border-[#718365] focus:ring-2 focus:ring-[#718365]/20"
              >
                <option value="">Select product category...</option>

                {productCategories.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>

              {autoCategoryInfo && (
                <p className="mt-1.5 text-xs text-[#5d754f]">
                  {autoCategoryInfo}
                </p>
              )}
            </div>

            <div>
              <label
                htmlFor="maxBudget"
                className="mb-2 block font-medium text-[#42483b]"
              >
                Maximum Budget (₹, Optional)
              </label>
              <input
                id="maxBudget"
                type="number"
                min="1"
                step="any"
                value={maxBudget}
                onChange={(event) => setMaxBudget(event.target.value)}
                placeholder="e.g., 2500"
                className="w-full rounded-xl border border-[#deded6] bg-[#fcfcfa] px-4 py-3 outline-none transition focus:border-[#718365] focus:ring-2 focus:ring-[#718365]/20"
              />
              <p className="mt-1.5 text-xs text-[#92958b]">
                Filters priced products to stay within your ₹ budget.
              </p>
            </div>
          </div>

          <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#e5e5dc] bg-[#fcfcfa] px-4 py-3 text-sm text-[#42483b]">
            <input
              type="checkbox"
              checked={fragranceFree}
              onChange={(event) => setFragranceFree(event.target.checked)}
              className="h-4 w-4 rounded border-[#aab69e]"
            />
            <span>
              Prefer fragrance-free alternatives (excludes parfum/fragrance products from recommendations)
            </span>
          </label>

          {/* Extracted or manual ingredient list */}
          <div>
            <label
              htmlFor="ingredients"
              className="mb-2 block font-medium text-[#42483b]"
            >
              Ingredient List
            </label>

            <p className="mb-3 text-sm text-[#777b71]">
              Automatically filled when you upload a label photo, or enter and edit ingredients separated by commas or new lines.
            </p>

            <textarea
              id="ingredients"
              value={ingredientsText}
              onChange={(event) => {
                ocrRawTextRef.current = "";
                setIngredientsText(event.target.value);
              }}
              placeholder="Example: Water, Niacinamide, Glycerin, Fragrance"
              rows={5}
              className="w-full rounded-xl border border-[#deded6] bg-[#fcfcfa] px-4 py-3 outline-none transition focus:border-[#718365] focus:ring-2 focus:ring-[#718365]/20"
            />
          </div>

          {/* Skin concerns */}
          <div>
            <div className="mb-3">
              <h2 className="font-medium text-[#42483b]">
                Your Skin Concerns
              </h2>

              <p className="mt-1 text-sm text-[#777b71]">
                Select concerns you want the analysis to consider.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              {skinConcernOptions.map((concern) => {
                const selected = concerns.includes(concern);

                return (
                  <button
                    key={concern}
                    type="button"
                    onClick={() => toggleConcern(concern)}
                    className={`flex items-center justify-between gap-2 rounded-xl border px-3 py-3 text-sm transition ${
                      selected
                        ? "border-[#718365] bg-[#edf1e8] text-[#536849]"
                        : "border-[#e5e5dc] bg-[#fcfcfa] text-[#686d62] hover:border-[#aab69e]"
                    }`}
                  >
                    <span>{concern}</span>

                    {selected && <Check size={16} />}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Error message */}
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-600">
              {error}
            </div>
          )}

          {/* Submit */}
          <div className="border-t border-[#eeeae2] pt-6">
            <button
              type="submit"
              disabled={ocrLoading || analyzing}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#687f5b] px-6 py-3.5 font-medium text-white transition hover:bg-[#536849] disabled:opacity-60"
            >
              <Sparkles size={19} />
              {ocrLoading
                ? "Extracting Ingredients..."
                : analyzing
                  ? "Analyzing Product..."
                  : "Analyze Product"}
            </button>

            <p className="mt-3 text-center text-xs leading-5 text-[#92958b]">
              Check the ingredient list above before running your analysis.
            </p>
          </div>
        </form>

        {/* Project information */}
        <div className="glass-surface mt-6 rounded-2xl p-5">
          <h3 className="mb-2 font-semibold text-[#5f5747]">
            How your analysis works
          </h3>

          <p className="text-sm leading-6 text-[#777063]">
            Product photo → Read label ingredients → Match against your skin profile →
            Personalized insights and safer product recommendations.
          </p>
        </div>
      </div>
    </div>
  );
}