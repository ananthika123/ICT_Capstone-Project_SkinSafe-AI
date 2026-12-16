"""Gemini API integration for SkinSafe AI skin chatbot, vision OCR, and recommendations."""

import base64
import os
import re
import ssl
from collections import OrderedDict
from pathlib import Path
from typing import List, Optional

import certifi
from pydantic import BaseModel, Field

from services.product_catalog import search_catalog_products

DEFAULT_GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
_CACHED_CLIENT = None
_CACHED_KEY = None
_WEB_SEARCH_CACHE: OrderedDict[str, dict] = OrderedDict()
_WEB_SEARCH_CACHE_MAX = 64


def _load_env_key_if_needed():
    """Load GEMINI_API_KEY from backend/.env or project .env if not already in environment."""
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]

    for env_path in (BACKEND_DIR / ".env", BACKEND_DIR / ".env.txt", ROOT_DIR / ".env"):
        if not env_path.exists():
            continue
        try:
            for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                clean_key = key.strip()
                if clean_key in {"GEMINI_API_KEY", "GOOGLE_API_KEY"}:
                    cleaned = value.strip().strip('"').strip("'")
                    if cleaned:
                        os.environ["GEMINI_API_KEY"] = cleaned
                        return cleaned
        except OSError:
            continue
    return ""


def get_gemini_status():
    """Return availability status of the Google GenAI SDK and API key."""
    api_key = _load_env_key_if_needed()
    try:
        from google import genai  # noqa: F401
        sdk_installed = True
    except ImportError:
        sdk_installed = False

    return {
        "configured": bool(api_key) and sdk_installed,
        "api_key_present": bool(api_key),
        "sdk_installed": sdk_installed,
        "model": DEFAULT_GEMINI_MODEL,
    }


def _create_genai_client():
    """Instantiate and cache a Google GenAI client using certifi CA certificates."""
    global _CACHED_CLIENT, _CACHED_KEY
    api_key = _load_env_key_if_needed()
    if not api_key:
        return None
    if _CACHED_CLIENT is not None and _CACHED_KEY == api_key:
        return _CACHED_CLIENT
    try:
        from google import genai
    except ImportError:
        return None

    ca_bundle = os.environ.get("SSL_CERT_FILE") or certifi.where()
    ssl_ctx = ssl.create_default_context(cafile=ca_bundle)
    _CACHED_CLIENT = genai.Client(
        api_key=api_key,
        http_options={
            "client_args": {"verify": ssl_ctx},
            "async_client_args": {"verify": ssl_ctx},
        },
    )
    _CACHED_KEY = api_key
    return _CACHED_CLIENT


def _fast_generation_config(model, max_output_tokens=450):
    model_l = str(model or "").lower()
    if "lite" in model_l or "3.6" in model_l:
        thinking = "minimal"
    else:
        thinking = "low"
    return {
        "thinking_level": thinking,
        "max_output_tokens": max_output_tokens,
    }


class ProductImageExtraction(BaseModel):
    product_name: Optional[str] = Field(
        default=None,
        description="Visible cosmetic product name on the packaging, or null if not visible.",
    )
    brand: Optional[str] = Field(
        default=None,
        description="Visible brand name on the packaging, or null if not visible.",
    )
    category: Optional[str] = Field(
        default=None,
        description=(
            "Best matching category from: Moisturizer, Cleanser, Serum, Sunscreen, Toner, "
            "Exfoliator, Eye Cream, Face Mask, Hair Care, Body Care, Bath & Shower, Deodorant, "
            "Oral Care, Lip Care, Hand & Foot Care, Makeup, Fragrance, Nail Care, Shaving, Baby Care; or null."
        ),
    )
    ingredients: List[str] = Field(
        default_factory=list,
        description=(
            "Clean ordered list of ONLY the cosmetic/INCI ingredients from the label. "
            "Fix minor OCR/glare spelling errors (e.g. 'Aloe Vera Juice', 'Green Tea Extract', 'Cica Extract'). "
            "Strictly exclude directions, storage advice, warnings ('For external use only'), addresses, and marketing claims."
        ),
    )
    raw_text: str = Field(
        default="",
        description="Plain transcribed text from the product label.",
    )


def extract_product_and_ingredients_from_image(
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    client=None,
    model: str = DEFAULT_GEMINI_MODEL,
):
    """Use Gemini Vision structured output to identify the product and extract clean ingredients."""
    if not image_bytes:
        return None

    active_client = client or _create_genai_client()
    if active_client is None:
        return None

    safe_mime = mime_type if mime_type in {"image/jpeg", "image/png", "image/webp"} else "image/jpeg"
    encoded = base64.b64encode(image_bytes).decode("utf-8")

    prompt = (
        "Examine this cosmetic/skincare product photo carefully. "
        "1) Identify the product_name, brand, and category if visible on the packaging (or infer category from the label/ingredients). "
        "2) Extract ONLY the cosmetic ingredients list in order, correcting minor glare or print artifacts into proper INCI/cosmetic ingredient names. "
        "Do NOT include warnings ('For external use only', 'Store in a cool dry place'), directions, manufacturer addresses, 'Made in ...', net weight, or marketing slogans in ingredients."
    )

    try:
        interaction = active_client.interactions.create(
            model=model,
            input=[
                {"type": "text", "text": prompt},
                {"type": "image", "data": encoded, "mime_type": safe_mime},
            ],
            generation_config=_fast_generation_config(model, max_output_tokens=900),
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": ProductImageExtraction.model_json_schema(),
            },
            store=False,
            timeout=15.0,
        )
        parsed = ProductImageExtraction.model_validate_json(interaction.output_text)
        clean_ingredients = [
            " ".join(str(item).strip().split())
            for item in parsed.ingredients
            if str(item).strip()
        ]
        if not clean_ingredients and not parsed.raw_text.strip():
            return None
        return {
            "product_name": parsed.product_name.strip() if parsed.product_name else None,
            "brand": parsed.brand.strip() if parsed.brand else None,
            "category": parsed.category.strip() if parsed.category else None,
            "ingredients": clean_ingredients,
            "raw_text": parsed.raw_text.strip() or ", ".join(clean_ingredients),
        }
    except Exception:
        return None


class RerankedItem(BaseModel):
    product_id: str = Field(description="Exact product_id from the provided candidate list.")
    ai_note: str = Field(
        description="Concise 1-sentence reason why this fits the user's skin profile and routine."
    )
    routine_tip: str = Field(
        description="Brief usage tip (e.g., AM/PM timing, layering, or patch-test advice)."
    )


class RecommendationEnhancement(BaseModel):
    ai_routine_summary: str = Field(
        description="Short 2-3 sentence summary explaining how these alternatives fit the user's skin profile and concerns."
    )
    reranked: List[RerankedItem] = Field(
        default_factory=list,
        description="Ordered list of the best candidate product_ids from most suitable to least.",
    )


def enhance_recommendations_with_gemini(
    skin_profile,
    analyzed_ingredients,
    recommendations,
    top_n=9,
    client=None,
    model=DEFAULT_GEMINI_MODEL,
):
    """Use Gemini structured output to rerank safe candidates and add personalized routine tips."""
    if not recommendations:
        return recommendations, None

    active_client = client or _create_genai_client()
    if active_client is None:
        return recommendations[:top_n], None

    candidates_payload = [
        {
            "product_id": str(rec.get("product_id")),
            "name": rec.get("product_name"),
            "brand": rec.get("brand"),
            "category": rec.get("category"),
            "score": rec.get("score"),
            "has_image": bool(rec.get("image_url")),
            "ingredient_similarity": rec.get("ingredient_similarity", 0),
            "reasons": (rec.get("reasons") or [])[:4],
            "ingredients_preview": (rec.get("ingredients") or [])[:12],
        }
        for rec in recommendations[:12]
    ]
    analyzed_summary = [
        {
            "name": item.get("matched_name") or item.get("input"),
            "functions": (item.get("functions") or [])[:3],
            "allergy_conflict": bool(item.get("allergy_conflict")),
            "avoid_conflict": bool(item.get("avoid_list_conflict")),
        }
        for item in (analyzed_ingredients or [])[:20]
    ]

    prompt = (
        "Given the user's skin profile, analyzed product ingredients, and pre-filtered allergy-safe "
        "candidate products below, rerank the best candidates and provide a concise ai_note and routine_tip "
        "for each. Prioritize strong score matches and candidates with has_image=true when suitability is comparable. "
        "Only use exact product_id values from the candidate list.\n\n"
        f"Skin profile: {skin_profile}\n"
        f"Analyzed ingredients: {analyzed_summary}\n"
        f"Candidates: {candidates_payload}"
    )

    try:
        interaction = active_client.interactions.create(
            model=model,
            system_instruction=(
                "You are SkinSafe AI's skincare formulation assistant. "
                "Evaluate cosmetic ingredient compatibility, avoid over-stacking harsh actives for "
                "sensitive/dry skin, and give practical non-medical routine advice."
            ),
            input=prompt,
            generation_config=_fast_generation_config(model, max_output_tokens=600),
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": RecommendationEnhancement.model_json_schema(),
            },
            store=False,
            timeout=10.0,
        )
        parsed = RecommendationEnhancement.model_validate_json(interaction.output_text)
    except Exception:
        return recommendations[:top_n], None

    by_id = {str(rec.get("product_id")): dict(rec) for rec in recommendations}
    enhanced = []
    seen_ids = set()

    for item in parsed.reranked:
        pid = str(item.product_id)
        if pid not in by_id or pid in seen_ids:
            continue
        rec = by_id[pid]
        if item.ai_note:
            rec["ai_note"] = item.ai_note.strip()
        if item.routine_tip:
            rec["routine_tip"] = item.routine_tip.strip()
        enhanced.append(rec)
        seen_ids.add(pid)

    for rec in recommendations:
        pid = str(rec.get("product_id"))
        if pid not in seen_ids:
            enhanced.append(dict(rec))
            seen_ids.add(pid)

    summary = parsed.ai_routine_summary.strip() if parsed.ai_routine_summary else None
    return enhanced[:top_n], summary


class ProductComparisonInsight(BaseModel):
    ai_summary: str = Field(
        description="2-3 sentence plain-English comparison explaining which product fits the user's skin better and why."
    )
    product_a_note: str = Field(
        description="Concise 1-sentence note about the first product's strengths or watch-outs for this skin profile."
    )
    product_b_note: str = Field(
        description="Concise 1-sentence note about the second product's strengths or watch-outs for this skin profile."
    )
    layering_note: str = Field(
        description="Practical advice on whether these two products pair well together in an AM/PM routine or overlap."
    )


def compare_products_with_gemini(
    products,
    skin_profile=None,
    comparison_summary=None,
    client=None,
    model=DEFAULT_GEMINI_MODEL,
):
    """Optionally compare two cosmetic products using Gemini with skin profile context."""
    if not products or len(products) < 2:
        raise ValueError("Provide two products to compare.")

    first = products[0]
    second = products[1]
    name_a = first.get("product_name") or first.get("name") or "Product A"
    name_b = second.get("product_name") or second.get("name") or "Product B"

    active_client = client or _create_genai_client()
    if active_client is None:
        return {
            "ai_powered": False,
            "ai_summary": comparison_summary
            or f"Quick check: compare {name_a} and {name_b} by looking at flagged allergens, key actives, and price.",
            "product_a_note": f"Key actives: {', '.join((first.get('key_actives') or first.get('ingredients') or [])[:4]) or 'Standard formulation'}.",
            "product_b_note": f"Key actives: {', '.join((second.get('key_actives') or second.get('ingredients') or [])[:4]) or 'Standard formulation'}.",
            "layering_note": "If both contain strong exfoliants or retinoids, avoid layering them in the same session.",
        }

    compact_products = [
        {
            "slot": "A",
            "name": name_a,
            "brand": first.get("brand"),
            "category": first.get("category"),
            "price": first.get("price"),
            "safety_score": first.get("safety_score"),
            "verdict": first.get("verdict"),
            "allergy_conflicts": first.get("allergy_conflicts") or [],
            "avoid_conflicts": first.get("avoid_conflicts") or [],
            "harmful_flags": first.get("harmful_flags") or [],
            "key_actives": first.get("key_actives") or [],
            "ingredients_preview": (first.get("ingredients") or [])[:15],
        },
        {
            "slot": "B",
            "name": name_b,
            "brand": second.get("brand"),
            "category": second.get("category"),
            "price": second.get("price"),
            "safety_score": second.get("safety_score"),
            "verdict": second.get("verdict"),
            "allergy_conflicts": second.get("allergy_conflicts") or [],
            "avoid_conflicts": second.get("avoid_conflicts") or [],
            "harmful_flags": second.get("harmful_flags") or [],
            "key_actives": second.get("key_actives") or [],
            "ingredients_preview": (second.get("ingredients") or [])[:15],
        },
    ]

    prompt = (
        "Compare these two skincare/cosmetic products strictly using the ingredients, flags, "
        "price, and user skin profile provided. Never invent ingredients.\n\n"
        f"Skin profile: {skin_profile or {}}\n"
        f"Deterministic summary: {comparison_summary or ''}\n"
        f"Products: {compact_products}"
    )

    try:
        interaction = active_client.interactions.create(
            model=model,
            system_instruction=(
                "You are SkinSafe AI's skincare formulation advisor. "
                "Give a clear, friendly, non-medical comparison of two products highlighting safety conflicts, "
                "value, active ingredients, and AM/PM layering compatibility."
            ),
            input=prompt,
            generation_config=_fast_generation_config(model, max_output_tokens=500),
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": ProductComparisonInsight.model_json_schema(),
            },
            store=False,
            timeout=12.0,
        )
        parsed = ProductComparisonInsight.model_validate_json(interaction.output_text)
        return {
            "ai_powered": True,
            "ai_summary": parsed.ai_summary.strip(),
            "product_a_note": parsed.product_a_note.strip(),
            "product_b_note": parsed.product_b_note.strip(),
            "layering_note": parsed.layering_note.strip(),
        }
    except Exception:
        return {
            "ai_powered": False,
            "ai_summary": comparison_summary
            or f"Compare {name_a} and {name_b} using their safety scores, flagged ingredients, and active list below.",
            "product_a_note": f"Safety score: {first.get('safety_score', '-')}/100 ({first.get('verdict', 'Evaluated')}).",
            "product_b_note": f"Safety score: {second.get('safety_score', '-')}/100 ({second.get('verdict', 'Evaluated')}).",
            "layering_note": "Keep strong actives separated between Morning (AM) and Evening (PM) routines if your skin is sensitive.",
        }


class WebProductCandidate(BaseModel):
    name: str = Field(description="Full cosmetic or skincare product name found via web search.")
    brand: str = Field(description="Brand or manufacturer name.")
    category: str = Field(
        description="Category such as Cleanser, Serum, Moisturizer, Sunscreen, Toner, Exfoliator, Face Mask, Eye Cream, Lip Care, Body Care, or Hair Care."
    )
    ingredients: List[str] = Field(
        default_factory=list,
        description="Ordered list of individual cosmetic ingredients from the product packaging or official listing.",
    )
    price_inr: Optional[float] = Field(
        default=None,
        description="Approximate retail price in INR (number only) if found online, otherwise null.",
    )
    image_url: Optional[str] = Field(
        default=None,
        description="Direct public product image URL if explicitly found in search results, otherwise null.",
    )
    product_url: Optional[str] = Field(
        default=None,
        description="Official brand page or reputable retailer product URL from search results.",
    )


class WebProductLookup(BaseModel):
    products: List[WebProductCandidate] = Field(
        default_factory=list,
        description="Up to 3 matching cosmetic/skincare products found on the web with verified ingredient lists.",
    )


def _extract_citation_urls(interaction):
    urls = []
    for step in getattr(interaction, "steps", None) or []:
        if getattr(step, "type", None) != "model_output":
            continue
        for block in getattr(step, "content", None) or []:
            if getattr(block, "type", None) != "text":
                continue
            for ann in getattr(block, "annotations", None) or []:
                url = getattr(ann, "url", None)
                if url and isinstance(url, str) and url.startswith("http") and url not in urls:
                    urls.append(url)
    return urls


def search_product_on_web_with_gemini(
    query: str,
    client=None,
    model: str = "gemini-3.8-flash",
):
    """Use Gemini Grounding with Google Search to find a product missing from the local catalog."""
    clean_query = " ".join(str(query or "").strip().split())
    if len(clean_query) < 3:
        raise ValueError("Search query must be at least 3 characters.")

    cache_key = clean_query.lower()
    if client is None and cache_key in _WEB_SEARCH_CACHE:
        _WEB_SEARCH_CACHE.move_to_end(cache_key)
        return _WEB_SEARCH_CACHE[cache_key]

    active_client = client or _create_genai_client()
    if active_client is None:
        return {
            "products": [],
            "ai_powered": False,
            "message": "Set GEMINI_API_KEY in backend/.env to search products from the web using Gemini.",
        }

    prompt = (
        f"Search the web for the cosmetic or skincare product: '{clean_query}'.\n"
        "Find up to 3 closely matching real products and extract:\n"
        "- exact product name and brand\n"
        "- category (Cleanser, Serum, Moisturizer, Sunscreen, Toner, Exfoliator, Face Mask, Eye Cream, Lip Care, Body Care, or Hair Care)\n"
        "- the full ingredient list (each individual ingredient as a separate item in the list — only real listed ingredients)\n"
        "- approximate retail price in Indian Rupees (price_inr) if available\n"
        "- reputable product page URL (product_url)\n"
        "Do not invent ingredients if no ingredient list is available online."
    )

    try:
        interaction = active_client.interactions.create(
            model=model,
            system_instruction=(
                "You are a cosmetic product data assistant using Google Search. "
                "Return accurate, grounded product names, brands, INR prices when found, and real ingredient lists."
            ),
            input=prompt,
            tools=[{"type": "google_search"}],
            generation_config=_fast_generation_config(model, max_output_tokens=1400),
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": WebProductLookup.model_json_schema(),
            },
            store=False,
            timeout=18.0,
        )
        parsed = WebProductLookup.model_validate_json(interaction.output_text)
        citation_urls = _extract_citation_urls(interaction)
    except Exception as err:
        return {
            "products": [],
            "ai_powered": False,
            "message": f"Web search via Gemini could not complete right now ({err}).",
        }

    formatted = []
    for idx, item in enumerate(parsed.products[:3]):
        ingredients = [
            " ".join(str(tok).strip().split())
            for tok in (item.ingredients or [])
            if str(tok).strip() and len(str(tok).strip()) <= 100
        ]
        if not item.name or len(ingredients) < 2:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", f"{item.brand}-{item.name}".lower()).strip("-")
        prod_url = (
            item.product_url
            if item.product_url and str(item.product_url).startswith("http")
            else (citation_urls[idx] if idx < len(citation_urls) else (citation_urls[0] if citation_urls else None))
        )
        img_url = (
            item.image_url
            if item.image_url and str(item.image_url).startswith("http")
            else None
        )
        price_val = round(float(item.price_inr), 2) if isinstance(item.price_inr, (int, float)) and item.price_inr > 0 else None

        formatted.append({
            "id": f"web-{slug or idx}",
            "name": " ".join(item.name.split()),
            "brand": " ".join((item.brand or "Web Result").split()),
            "normalized_category": " ".join((item.category or "Skincare").split()),
            "ingredients": ingredients,
            "ingredients_text": ", ".join(ingredients),
            "price": price_val,
            "price_source": "Web search (Gemini)" if price_val else None,
            "image_url": img_url,
            "source": "gemini-web",
            "url": prod_url,
        })

    payload = {
        "products": formatted,
        "ai_powered": True,
        "message": (
            ""
            if formatted
            else "No products with ingredient lists were found on the web for that search."
        ),
    }
    if client is None and formatted:
        _WEB_SEARCH_CACHE[cache_key] = payload
        if len(_WEB_SEARCH_CACHE) > _WEB_SEARCH_CACHE_MAX:
            _WEB_SEARCH_CACHE.popitem(last=False)
    return payload


def _build_chat_system_instruction(skin_profile=None, analysis_context=None):
    parts = [
        "You are SkinSafe AI Assistant, a friendly, evidence-informed skincare and cosmetic "
        "ingredient advisor integrated into SkinSafe AI (backed by EU CosIng and Open Beauty Facts).",
        "Answer clearly, concisely, and practically using plain language or short bullet points.",
        "Never recommend products or ingredients that conflict with the user's allergies or avoid list.",
        "Include a brief reminder when appropriate that advice is informational and not a medical diagnosis.",
    ]
    if skin_profile:
        parts.append(f"User's saved skin profile: {skin_profile}")
    if analysis_context:
        parts.append(f"Current product analysis context: {analysis_context}")
    return "\n\n".join(parts)


CHAT_FILLER_WORDS = {
    "i", "me", "my", "we", "you", "your", "want", "wanna", "need", "looking",
    "to", "buy", "get", "find", "choose", "pick", "which", "what", "who",
    "brand", "brands", "product", "products", "is", "are", "was", "be",
    "good", "best", "better", "top", "nice", "safe", "for", "with", "of",
    "a", "an", "the", "in", "on", "this", "that", "please", "tell", "about",
    "recommend", "suggest", "suggestion", "can", "should", "use", "using",
    "skin", "help", "me", "some", "any",
}


def _extract_catalog_query(message: str) -> str:
    tokens = re.findall(r"[a-z0-9]+", str(message or "").lower())
    keywords = [tok for tok in tokens if tok not in CHAT_FILLER_WORDS and len(tok) >= 3]
    return " ".join(keywords[:6])


def _fallback_chat_reply(message, skin_profile=None, suggested_products=None, missing_key=True):
    profile = skin_profile or {}
    skin_type = profile.get("skinType") or profile.get("skin_type") or "your"
    allergies = profile.get("allergies") or "none listed"
    lines = [
        f"Here is a quick SkinSafe AI check based on {skin_type} skin (avoiding: {allergies}):"
    ]
    if suggested_products:
        lines.append("Top matching products in the SkinSafe / Open Beauty Facts catalog:")
        for prod in suggested_products[:4]:
            brand = prod.get("brand") or "Unknown brand"
            name = prod.get("name") or "Product"
            cat = prod.get("normalized_category") or ""
            price_str = f" · ₹{prod['price']}" if isinstance(prod.get("price"), (int, float)) else ""
            lines.append(f"• {brand} — {name} ({cat}{price_str})")

    msg_l = str(message or "").lower()
    if any(k in msg_l for k in ("acne", "pimple", "breakout", "pore", "oily")):
        lines.append(
            "• Helpful actives: Salicylic Acid (BHA), Niacinamide, and Zinc PCA help unclog pores and balance excess oil."
        )
    elif any(k in msg_l for k in ("dry", "barrier", "hydrat", "flaky")):
        lines.append(
            "• Helpful actives: Glycerin, Hyaluronic Acid / Sodium Hyaluronate, Panthenol, Squalane, and Ceramides support hydration and barrier repair."
        )
    elif any(k in msg_l for k in ("sensitive", "red", "irritat", "burn", "sting")):
        lines.append(
            "• Gentle picks: Look for fragrance-free formulas with Centella Asiatica, Panthenol, Allantoin, and Bisabolol, and patch-test first."
        )
    elif not suggested_products:
        lines.append(
            "• Tip: Check the top 5–8 ingredients on the label, avoid your listed allergens, and introduce one new active product at a time."
        )

    if missing_key:
        lines.append(
            "\n(Set GEMINI_API_KEY in backend/.env to enable full conversational Gemini AI replies.)"
        )
    return "\n".join(lines)


def chat_with_skin_assistant(
    message,
    previous_interaction_id: Optional[str] = None,
    skin_profile: Optional[dict] = None,
    analysis_context: Optional[dict] = None,
    product_database: Optional[list] = None,
    client=None,
    model: str = DEFAULT_GEMINI_MODEL,
):
    """Handle a multi-turn skin/cosmetic query using Gemini Interactions API with catalog grounding."""
    clean_message = str(message or "").strip()
    if not clean_message:
        raise ValueError("Message cannot be empty.")

    catalog_query = _extract_catalog_query(clean_message)
    suggested_products = (
        search_catalog_products(product_database, catalog_query, limit=4)
        if product_database and len(catalog_query) >= 3
        else []
    )
    catalog_context = [
        {
            "name": p.get("name"),
            "brand": p.get("brand"),
            "category": p.get("normalized_category"),
            "ingredients": (p.get("ingredients") or [])[:10],
            "price": p.get("price"),
            "url": p.get("url"),
        }
        for p in suggested_products
    ]

    user_input = clean_message
    if catalog_context:
        user_input = (
            f"{clean_message}\n\n"
            f"[Relevant SkinSafe/Open Beauty Facts catalog matches for reference: {catalog_context}]"
        )

    system_instruction = _build_chat_system_instruction(
        skin_profile=skin_profile,
        analysis_context=analysis_context,
    )

    active_client = client or _create_genai_client()
    if active_client is None:
        return {
            "reply": _fallback_chat_reply(clean_message, skin_profile, suggested_products),
            "interaction_id": None,
            "ai_powered": False,
            "model": model,
            "suggested_products": suggested_products,
        }

    create_kwargs = {
        "model": model,
        "system_instruction": system_instruction,
        "input": user_input,
        "generation_config": _fast_generation_config(model, max_output_tokens=450),
        "timeout": 12.0,
    }
    if previous_interaction_id:
        create_kwargs["previous_interaction_id"] = previous_interaction_id

    try:
        interaction = active_client.interactions.create(**create_kwargs)
        reply = (interaction.output_text or "").strip()
        if not reply:
            raise ValueError("Empty Gemini response")
        return {
            "reply": reply,
            "interaction_id": getattr(interaction, "id", None),
            "ai_powered": True,
            "model": model,
            "suggested_products": suggested_products,
        }
    except Exception as err:
        print(f"Gemini chat fallback triggered: {err}")
        return {
            "reply": _fallback_chat_reply(
                clean_message,
                skin_profile,
                suggested_products,
                missing_key=False,
            ),
            "interaction_id": None,
            "ai_powered": False,
            "model": model,
            "suggested_products": suggested_products,
        }
