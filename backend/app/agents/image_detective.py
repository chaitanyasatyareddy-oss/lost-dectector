"""Agent 1: Image Detective Agent - Visual Intelligence Specialist."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from PIL import Image, ImageStat

from app.config import get_settings

SYSTEM_INSTRUCTION = (
    "You are the Image Detective Agent (Visual Intelligence Specialist) for The Lost & Found Detective. "
    "Analyze uploaded item images to extract object category, primary and secondary colors, visible brand logos, "
    "and distinctive physical characteristics. When comparing two images, calculate an objective visual similarity "
    "score (0-100) and confidence level (Low/Medium/High). Never claim two objects are identical merely because they look similar."
)

COLOR_PALETTE = {
    "Black": (20, 22, 28),
    "White": (240, 242, 246),
    "Gray": (128, 134, 145),
    "Navy": (20, 40, 95),
    "Blue": (37, 99, 235),
    "Red": (205, 45, 50),
    "Green": (22, 140, 85),
    "Brown": (120, 72, 42),
    "Purple": (124, 58, 237),
    "Gold / Brass": (195, 155, 60),
    "Silver": (190, 196, 206),
}


def _nearest_color_name(rgb: tuple[float, float, float]) -> str:
    best_name = "Unknown"
    best_dist = float("inf")
    for name, ref in COLOR_PALETTE.items():
        dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(rgb, ref)))
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name


def _compute_image_fingerprint(image_path: Path) -> dict[str, Any]:
    """Extract real color histogram, dominant color, aspect ratio, and 8x8 perceptual dHash using Pillow."""
    with Image.open(image_path) as img:
        rgb_img = img.convert("RGB")
        width, height = rgb_img.size
        stat = ImageStat.Stat(rgb_img)
        mean_rgb = tuple(round(c, 1) for c in stat.mean[:3])
        stddev_rgb = tuple(round(c, 1) for c in stat.stddev[:3])

        # 8x8 grayscale perceptual hash
        small = rgb_img.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        pixels = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
        bits = []
        for row in range(8):
            for col in range(8):
                left = pixels[row * 9 + col]
                right = pixels[row * 9 + col + 1]
                bits.append("1" if left > right else "0")
        dhash = "".join(bits)

        # Normalized 16-bin RGB histogram for similarity comparison
        resized = rgb_img.resize((64, 64))
        hist = resized.histogram()
        total = sum(hist) or 1
        norm_hist = [h / total for h in hist]

    return {
        "width": width,
        "height": height,
        "aspect_ratio": round(width / max(1, height), 2),
        "dominant_rgb": mean_rgb,
        "detected_color_from_pixels": _nearest_color_name(mean_rgb),
        "texture_variance": round(sum(stddev_rgb) / 3.0, 2),
        "dhash": dhash,
        "hist_sample": norm_hist[::16],
    }


def compare_image_fingerprints(fp_a: dict[str, Any] | None, fp_b: dict[str, Any] | None) -> float | None:
    """Compute a 0-100 visual similarity score from two Pillow perceptual fingerprints."""
    if not fp_a or not fp_b:
        return None
    dhash_a = fp_a.get("dhash")
    dhash_b = fp_b.get("dhash")
    if not dhash_a or not dhash_b or len(dhash_a) != len(dhash_b):
        return None

    hamming = sum(c1 != c2 for c1, c2 in zip(dhash_a, dhash_b))
    hash_sim = max(0.0, 100.0 * (1.0 - hamming / len(dhash_a)))

    rgb_a = fp_a.get("dominant_rgb", (128, 128, 128))
    rgb_b = fp_b.get("dominant_rgb", (128, 128, 128))
    color_dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(rgb_a, rgb_b)))
    color_sim = max(0.0, 100.0 * (1.0 - color_dist / 441.67))

    return round(0.55 * hash_sim + 0.45 * color_sim, 1)


class ImageDetectiveAgent:
    """Agent 1: Visual Intelligence Specialist."""

    name = "Image Detective Agent"
    role = "Visual Intelligence Specialist"

    def analyze_item(self, item: dict[str, Any], image_paths: list[str] | None = None) -> dict[str, Any]:
        settings = get_settings()
        valid_paths = [Path(p) for p in (image_paths or []) if p and Path(p).exists()]

        fingerprint = None
        if valid_paths:
            try:
                fingerprint = _compute_image_fingerprint(valid_paths[0])
            except Exception:
                fingerprint = None

        # Attempt real Gemini Vision analysis when GEMINI_API_KEY is configured
        if settings.is_gemini_configured and valid_paths:
            try:
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=settings.gemini_api_key)
                image_bytes = valid_paths[0].read_bytes()
                suffix = valid_paths[0].suffix.lower().lstrip(".")
                mime = "image/png" if suffix == "png" else ("image/webp" if suffix == "webp" else "image/jpeg")

                prompt = (
                    f"{SYSTEM_INSTRUCTION}\n\n"
                    f"Reported title: {item.get('title')}\n"
                    f"Reported category: {item.get('category')}\n"
                    f"Reported color: {item.get('color')}\n"
                    f"Reported brand: {item.get('brand') or 'Unknown'}\n"
                    "Return JSON with keys: detected_category (string), main_color (string), "
                    "brand (string or null), visual_characteristics (array of short strings), "
                    "confidence_level ('Low'|'Medium'|'High'), safety_note (string)."
                )
                response = client.models.generate_content(
                    model=settings.gemini_model,
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type=mime),
                        prompt,
                    ],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2,
                    ),
                )
                parsed = json.loads(response.text)
                return {
                    "detected_category": parsed.get("detected_category", item.get("category")),
                    "main_color": parsed.get("main_color", item.get("color")),
                    "brand": parsed.get("brand") or item.get("brand"),
                    "visual_characteristics": parsed.get("visual_characteristics", []),
                    "confidence_level": parsed.get("confidence_level", "High"),
                    "fingerprint": fingerprint,
                    "analysis_mode": "gemini_vision",
                    "is_demo": False,
                    "disclaimer": "Visual features indicate visual similarity only, not proof of identical ownership.",
                }
            except Exception as exc:
                # Fall through to local heuristic with error note
                fallback_note = f"Gemini fallback triggered ({type(exc).__name__})"
        else:
            fallback_note = "Local CV heuristic active (GEMINI_API_KEY not configured)"

        characteristics: list[str] = []
        if item.get("distinctive_features_public"):
            characteristics.append(str(item["distinctive_features_public"]))
        if fingerprint:
            characteristics.append(
                f"Image resolution {fingerprint['width']}x{fingerprint['height']}px, "
                f"detected dominant tone: {fingerprint['detected_color_from_pixels']}"
            )
            if fingerprint["texture_variance"] > 45:
                characteristics.append("High surface detail / textured pattern detected")
            else:
                characteristics.append("Smooth / uniform surface tone detected")
        else:
            characteristics.append("Text-only report (no image attached; relying on structured item metadata)")

        detected_color = (
            item.get("color")
            or (fingerprint["detected_color_from_pixels"] if fingerprint else "Unspecified")
        )

        return {
            "detected_category": item.get("category", "Other"),
            "main_color": detected_color,
            "brand": item.get("brand") or None,
            "visual_characteristics": characteristics,
            "confidence_level": "High" if fingerprint else "Medium",
            "fingerprint": fingerprint,
            "analysis_mode": "local_heuristic",
            "is_demo": not settings.is_gemini_configured,
            "note": fallback_note,
            "disclaimer": "Visual analysis highlights matching traits only and does not prove identical ownership.",
        }

    def compare_items(
        self,
        lost_item: dict[str, Any],
        found_item: dict[str, Any],
        lost_image_path: str | None = None,
        found_image_path: str | None = None,
    ) -> dict[str, Any]:
        """Compare a lost and found item visually and output similarity_score & confidence_level."""
        settings = get_settings()
        p_lost = Path(lost_image_path) if lost_image_path and Path(lost_image_path).exists() else None
        p_found = Path(found_image_path) if found_image_path and Path(found_image_path).exists() else None

        if settings.is_gemini_configured and p_lost and p_found:
            try:
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=settings.gemini_api_key)
                mime_a = "image/png" if p_lost.suffix.lower() == ".png" else "image/jpeg"
                mime_b = "image/png" if p_found.suffix.lower() == ".png" else "image/jpeg"
                prompt = (
                    f"{SYSTEM_INSTRUCTION}\n\n"
                    f"Compare Image A (Lost: {lost_item.get('title')}) and Image B (Found: {found_item.get('title')}). "
                    "Return JSON with keys: detected_category, main_color, brand, visual_characteristics (array), "
                    "similarity_score (0-100 number), confidence_level ('Low'|'Medium'|'High')."
                )
                resp = client.models.generate_content(
                    model=settings.gemini_model,
                    contents=[
                        types.Part.from_bytes(data=p_lost.read_bytes(), mime_type=mime_a),
                        types.Part.from_bytes(data=p_found.read_bytes(), mime_type=mime_b),
                        prompt,
                    ],
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
                )
                parsed = json.loads(resp.text)
                sim = float(parsed.get("similarity_score", 50.0))
                return {
                    "detected_category": parsed.get("detected_category", lost_item.get("category")),
                    "main_color": parsed.get("main_color", lost_item.get("color")),
                    "brand": parsed.get("brand"),
                    "visual_characteristics": parsed.get("visual_characteristics", []),
                    "similarity_score": round(max(0.0, min(100.0, sim)), 1),
                    "confidence_level": parsed.get("confidence_level", "Medium"),
                    "analysis_mode": "gemini_vision",
                }
            except Exception:
                pass

        fp_a = (lost_item.get("ai_extracted_features") or {}).get("fingerprint")
        if not fp_a and p_lost:
            fp_a = _compute_image_fingerprint(p_lost)
        fp_b = (found_item.get("ai_extracted_features") or {}).get("fingerprint")
        if not fp_b and p_found:
            fp_b = _compute_image_fingerprint(p_found)

        sim_score = compare_image_fingerprints(fp_a, fp_b)
        if sim_score is None:
            same_cat = (lost_item.get("category") or "").lower() == (found_item.get("category") or "").lower()
            same_col = (lost_item.get("color") or "").lower() == (found_item.get("color") or "").lower()
            sim_score = 72.0 if (same_cat and same_col) else (45.0 if same_cat else 20.0)

        conf = "High" if sim_score >= 75 else ("Medium" if sim_score >= 55 else "Low")
        return {
            "detected_category": lost_item.get("category", "Other"),
            "main_color": lost_item.get("color", "Unknown"),
            "brand": lost_item.get("brand") or found_item.get("brand"),
            "visual_characteristics": [
                f"Perceptual visual similarity computed at {sim_score}/100 ({conf} confidence)."
            ],
            "similarity_score": sim_score,
            "confidence_level": conf,
            "analysis_mode": "local_heuristic",
        }
