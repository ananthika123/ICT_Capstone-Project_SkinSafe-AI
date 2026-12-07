import { useState, useEffect, useRef } from "react";
import {
  ArrowLeft,
  Upload,
  Camera,
  X,
  Sparkles,
  Check,
  Image as ImageIcon,
} from "lucide-react";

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
  "Cleanser",
  "Serum",
  "Moisturizer",
  "Sunscreen",
  "Toner",
  "Exfoliator",
  "Eye Cream",
  "Face Mask",
  "Other",
];

const API_BASE_URL = "http://127.0.0.1:8000";

export default function AnalyzeProduct({ onBack, onAnalyze }) {
  const [image, setImage] = useState(null);
  const [imagePreview, setImagePreview] = useState("");
  const [category, setCategory] = useState("");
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

  // Extract ingredients from an uploaded or captured product label via backend OCR.
  const runOcrExtraction = async (file, useThreshold = ocrThreshold) => {
    if (!file) return;
    setOcrLoading(true);
    setOcrError("");
    setOcrStatus("Extracting ingredients from image with EasyOCR...");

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

      const normalizedList = Array.isArray(data?.normalized_ingredients)
        ? data.normalized_ingredients
            .map((item) => item?.normalized || item?.ocr)
            .filter(Boolean)
        : [];
      const fallbackList = Array.isArray(data?.ingredients) ? data.ingredients : [];
      const extracted = normalizedList.length > 0 ? normalizedList : fallbackList;

      if (extracted.length > 0) {
        setIngredientsText(extracted.join(", "));
        setOcrStatus(
          `Extracted ${extracted.length} ingredient${extracted.length === 1 ? "" : "s"} from photo. Review or edit below before analyzing.`
        );
      } else {
        setOcrStatus("");
        setOcrError(
          "No ingredients were detected from this photo. Try enabling High-Contrast Threshold or type/paste the ingredient list below."
        );
      }
    } catch (err) {
      setOcrStatus("");
      setOcrError(
        err?.message ||
          "Could not reach the OCR service. Make sure the backend is running, or enter ingredients manually below."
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

  // Submit product for analysis
  const handleSubmit = (event) => {
    event.preventDefault();
    setError("");

    if (ocrLoading) {
      setError("Please wait for OCR ingredient extraction to finish.");
      return;
    }

    if (!ingredientsText.trim()) {
      setError(
        image
          ? "No ingredients were extracted yet. Re-run OCR or enter the ingredient list manually."
          : "Please upload a product photo for OCR or enter the ingredient list manually."
      );
      return;
    }

    // Convert ingredient text into an array
    const ingredients = ingredientsText
      .split(/[,;\n]+/)
      .map((item) => item.trim())
      .filter(Boolean);

    const parsedBudget =
      maxBudget && Number(maxBudget) > 0 ? Number(maxBudget) : null;

    const productData = {
      productName: image
        ? "Product uploaded from photo"
        : "Manually entered product",

      category: category || "Not specified",
      concerns,
      fragranceFree,
      maxBudget: parsedBudget,
      image,
      imagePreview,

      // Ingredient array sent to backend
      ingredients,

      analysisType: image ? "image" : "manual",
      ocrStatus: image ? (ocrStatus ? "extracted" : "manual_fallback") : "manual",
    };

    if (typeof onAnalyze === "function") {
      onAnalyze(productData);
    } else {
      setError("Unable to start analysis. Please try again.");
    }
  };

  return (
    <div className="min-h-screen bg-[#fbf9f6] px-4 py-8 sm:px-8">
      <div className="mx-auto max-w-4xl">

        {/* Back button */}
        <button
          type="button"
          onClick={onBack}
          className="mb-6 flex items-center gap-2 rounded-lg px-3 py-2 text-[#4d5945] transition hover:bg-[#eef1e9]"
        >
          <ArrowLeft size={18} />
          Back to Dashboard
        </button>

        {/* Heading */}
        <div className="mb-8">
          <div className="mb-3 flex items-center gap-2">
            <div className="rounded-full bg-[#e8eee2] p-2">
              <Sparkles size={20} className="text-[#617a55]" />
            </div>

            <span className="text-sm font-medium text-[#718365]">
              SkinGuide AI
            </span>
          </div>

          <h1 className="text-3xl font-bold text-[#34382f] sm:text-4xl">
            Analyze Your Product
          </h1>

          <p className="mt-3 max-w-2xl leading-7 text-[#74776d]">
            Upload a photo of your skincare product. SkinGuide AI is
            designed to extract ingredients from the product label
            and analyze them based on your skin profile.
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-7 rounded-2xl border border-[#e8e5dd] bg-white p-5 shadow-sm sm:p-8"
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
                      High-contrast threshold
                    </label>
                    <button
                      type="button"
                      onClick={() => runOcrExtraction(image, ocrThreshold)}
                      disabled={ocrLoading}
                      className="rounded-lg border border-[#d9ddd1] bg-white px-3 py-1.5 text-xs font-medium text-[#59634f] transition hover:bg-[#f3f5ef] disabled:opacity-50"
                    >
                      {ocrLoading ? "Extracting..." : "Re-run OCR"}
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

          {/* Recommendation preferences (category, fragrance-free, budget) */}
          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label
                htmlFor="category"
                className="mb-2 block font-medium text-[#42483b]"
              >
                Product Category
                <span className="ml-2 text-xs font-normal text-[#92958b]">
                  Optional · filters alternatives
                </span>
              </label>

              <select
                id="category"
                value={category}
                onChange={(event) => setCategory(event.target.value)}
                className="w-full rounded-xl border border-[#deded6] bg-[#fcfcfa] px-4 py-3 outline-none transition focus:border-[#718365] focus:ring-2 focus:ring-[#718365]/20"
              >
                <option value="">All matching categories</option>

                {productCategories.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="maxBudget"
                className="mb-2 block font-medium text-[#42483b]"
              >
                Maximum Budget (Optional)
              </label>
              <input
                id="maxBudget"
                type="number"
                min="1"
                step="any"
                value={maxBudget}
                onChange={(event) => setMaxBudget(event.target.value)}
                placeholder="e.g., 500"
                className="w-full rounded-xl border border-[#deded6] bg-[#fcfcfa] px-4 py-3 outline-none transition focus:border-[#718365] focus:ring-2 focus:ring-[#718365]/20"
              />
              <p className="mt-1.5 text-xs text-[#92958b]">
                Filters priced products; items without price metadata will be flagged.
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
              Automatically filled via EasyOCR when you upload a label photo, or enter/edit ingredients separated by commas or new lines.
            </p>

            <textarea
              id="ingredients"
              value={ingredientsText}
              onChange={(event) => setIngredientsText(event.target.value)}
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
              disabled={ocrLoading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#687f5b] px-6 py-3.5 font-medium text-white transition hover:bg-[#536849] disabled:opacity-60"
            >
              <Sparkles size={19} />
              {ocrLoading ? "Extracting Ingredients..." : "Analyze Product"}
            </button>

            <p className="mt-3 text-center text-xs leading-5 text-[#92958b]">
              Review OCR-extracted or manually entered ingredients above before running analysis.
            </p>
          </div>
        </form>

        {/* Project information */}
        <div className="mt-6 rounded-2xl border border-[#e4dfd2] bg-[#f5f2e9] p-5">
          <h3 className="mb-2 font-semibold text-[#5f5747]">
            Our photo-based analysis workflow
          </h3>

          <p className="text-sm leading-6 text-[#777063]">
            Product photo → OCR ingredient extraction → Ingredient
            database matching → Skin profile comparison →
            Personalized analysis and recommendations.
          </p>
        </div>
      </div>
    </div>
  );
}