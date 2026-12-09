"""Agent 2: Smart Matching Agent - Lost and Found Matching Specialist."""

from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any

from app.agents.image_detective import compare_image_fingerprints

SYSTEM_INSTRUCTION = (
    "You are the Smart Matching Agent (Lost and Found Matching Specialist). "
    "Compare lost and found reports using weighted signals: visual similarity (35%), "
    "description similarity (25%), category & color (15%), location proximity (15%), and time compatibility (10%). "
    "Explain matching reasons and conflicting information clearly. Never declare ownership solely from match scores."
)

# Configurable initial weights (sum = 1.0)
MATCH_WEIGHTS = {
    "visual": 0.35,
    "description": 0.25,
    "category_color": 0.15,
    "location": 0.15,
    "time": 0.10,
}

STOPWORDS = {
    "the", "a", "an", "and", "or", "in", "on", "at", "near", "with", "of", "to", "for", "was", "is", "left", "found", "lost"
}


def _tokenize(text: str | None) -> set[str]:
    if not text:
        return set()
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 1 and w not in STOPWORDS}


def _jaccard_percent(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return round(100.0 * inter / max(1, union), 1)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _score_location(lost_item: dict[str, Any], found_item: dict[str, Any]) -> tuple[float, str | None, str | None]:
    zone_l = (lost_item.get("campus_zone") or "").strip().lower()
    zone_f = (found_item.get("campus_zone") or "").strip().lower()
    loc_l = (lost_item.get("last_seen_location") or "").strip().lower()
    loc_f = (found_item.get("found_location") or "").strip().lower()

    if zone_l and zone_f and zone_l == zone_f:
        return 95.0, f"Both reports occurred in the same campus zone ({lost_item.get('campus_zone')}).", None

    lat1, lon1 = lost_item.get("latitude"), lost_item.get("longitude")
    lat2, lon2 = found_item.get("latitude"), found_item.get("longitude")
    if lat1 is not None and lon1 is not None and lat2 is not None and lon2 is not None:
        dist_km = _haversine_km(lat1, lon1, lat2, lon2)
        if dist_km <= 0.15:
            return 92.0, "GPS / campus coordinates are within ~150 meters of each other.", None
        if dist_km <= 0.4:
            return 78.0, f"Reported locations are nearby (~{int(dist_km * 1000)}m apart).", None
        return max(25.0, round(100.0 - dist_km * 35.0, 1)), None, f"Locations are ~{dist_km:.2f} km apart."

    tok_sim = _jaccard_percent(_tokenize(loc_l), _tokenize(loc_f))
    if tok_sim >= 50:
        return min(92.0, tok_sim + 25.0), "Location descriptions share key campus landmarks.", None
    if tok_sim > 0:
        return max(45.0, tok_sim + 15.0), "Locations show partial overlap.", None
    return 30.0, None, f"Different campus locations reported ({lost_item.get('last_seen_location')} vs {found_item.get('found_location')})."


def _score_time(lost_date_str: str, found_date_str: str) -> tuple[float, str | None, str | None]:
    try:
        d_lost = datetime.fromisoformat(lost_date_str[:10]).date()
        d_found = datetime.fromisoformat(found_date_str[:10]).date()
    except Exception:
        return 60.0, None, None

    delta_days = (d_found - d_lost).days
    if 0 <= delta_days <= 1:
        return 95.0, "Reported dates are tightly compatible (found within 24 hours of loss).", None
    if 2 <= delta_days <= 4:
        return 82.0, f"Found {delta_days} days after the lost report.", None
    if 5 <= delta_days <= 14:
        return 60.0, f"Found {delta_days} days after loss.", None
    if delta_days < 0:
        return 20.0, None, f"Found date ({found_date_str}) precedes lost date ({lost_date_str}) by {abs(delta_days)} day(s)."
    return 35.0, None, f"Large gap ({delta_days} days) between lost and found dates."


class SmartMatchingAgent:
    """Agent 2: Lost and Found Matching Specialist."""

    name = "Smart Matching Agent"
    role = "Lost and Found Matching Specialist"

    def evaluate_candidates(
        self,
        source_type: str,
        source_item: dict[str, Any],
        source_vision: dict[str, Any],
        candidates: list[dict[str, Any]],
        min_threshold: float = 48.0,
        max_candidates: int = 5,
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []

        for cand in candidates:
            if cand.get("status") in ("removed", "recovered", "closed"):
                continue

            lost_item = source_item if source_type == "lost" else cand
            found_item = cand if source_type == "lost" else source_item

            reasons: list[str] = []
            conflicts: list[str] = []

            # 1. Category & Color (15%)
            same_cat = (lost_item.get("category") or "").lower() == (found_item.get("category") or "").lower()
            color_tokens_l = _tokenize(lost_item.get("color"))
            color_tokens_f = _tokenize(found_item.get("color"))
            color_overlap = _jaccard_percent(color_tokens_l, color_tokens_f)

            brand_l = (lost_item.get("brand") or "").strip().lower()
            brand_f = (found_item.get("brand") or "").strip().lower()
            brand_match = bool(brand_l and brand_f and (brand_l in brand_f or brand_f in brand_l))

            if same_cat:
                cat_score = 55.0
                reasons.append(f"Both reports belong to the {lost_item.get('category')} category.")
            else:
                cat_score = 10.0
                conflicts.append(
                    f"Category mismatch ({lost_item.get('category')} vs {found_item.get('category')})."
                )

            if color_overlap >= 50:
                cat_score += 35.0
                reasons.append(f"Matching color profile ({lost_item.get('color')} / {found_item.get('color')}).")
            elif color_overlap > 0:
                cat_score += 20.0
            else:
                conflicts.append(f"Color differs ({lost_item.get('color')} vs {found_item.get('color')}).")

            if brand_match:
                cat_score = min(100.0, cat_score + 15.0)
                reasons.append(f"Same reported brand ({lost_item.get('brand')}).")
            elif brand_l and brand_f and brand_l != brand_f:
                conflicts.append(f"Different brands reported ({lost_item.get('brand')} vs {found_item.get('brand')}).")

            cat_color_score = round(min(100.0, cat_score), 1)

            # 2. Description Similarity (25%)
            text_l = " ".join(
                filter(None, [lost_item.get("title"), lost_item.get("description"), lost_item.get("distinctive_features_public"), lost_item.get("brand")])
            )
            text_f = " ".join(
                filter(None, [found_item.get("title"), found_item.get("description"), found_item.get("distinctive_features_public"), found_item.get("brand")])
            )
            tok_l = _tokenize(text_l)
            tok_f = _tokenize(text_f)
            raw_desc = _jaccard_percent(tok_l, tok_f)
            description_score = round(min(100.0, raw_desc * 1.45 + (25.0 if same_cat else 0.0)), 1)
            shared_terms = sorted(list(tok_l & tok_f))[:5]
            if shared_terms:
                reasons.append(f"Shared descriptive attributes: {', '.join(shared_terms)}.")

            # 3. Visual Similarity (35%)
            fp_src = source_vision.get("fingerprint")
            cand_vision = cand.get("ai_extracted_features") or {}
            fp_cand = cand_vision.get("fingerprint") if isinstance(cand_vision, dict) else None
            pixel_sim = compare_image_fingerprints(fp_src, fp_cand)

            if pixel_sim is not None:
                visual_score = round(0.6 * pixel_sim + 0.4 * cat_color_score, 1)
                reasons.append(f"Visual comparison yielded {visual_score}/100 similarity across color & structure.")
            else:
                # Honest visual fallback derived from visual attributes when only one or zero images exist
                visual_score = round(0.65 * cat_color_score + 0.35 * description_score, 1)

            # 4. Location Proximity (15%)
            location_score, loc_reason, loc_conflict = _score_location(lost_item, found_item)
            if loc_reason:
                reasons.append(loc_reason)
            if loc_conflict:
                conflicts.append(loc_conflict)

            # 5. Time Compatibility (10%)
            time_score, time_reason, time_conflict = _score_time(
                lost_item.get("last_seen_date", ""),
                found_item.get("found_date", ""),
            )
            if time_reason:
                reasons.append(time_reason)
            if time_conflict:
                conflicts.append(time_conflict)

            overall_score = round(
                visual_score * MATCH_WEIGHTS["visual"]
                + description_score * MATCH_WEIGHTS["description"]
                + cat_color_score * MATCH_WEIGHTS["category_color"]
                + location_score * MATCH_WEIGHTS["location"]
                + time_score * MATCH_WEIGHTS["time"],
                1,
            )

            if overall_score < min_threshold:
                continue

            if overall_score >= 78:
                confidence = "High"
                recommendation = "Strong multi-signal alignment. Initiate Ownership Verification before disclosing private handover details."
            elif overall_score >= 60:
                confidence = "Medium"
                recommendation = "Moderate alignment. Claimant should answer item-specific verification questions for review."
            else:
                confidence = "Low"
                recommendation = "Weak candidate match; requires manual inspection or additional evidence."

            results.append(
                {
                    "lost_item_id": lost_item["id"],
                    "found_item_id": found_item["id"],
                    "visual_score": visual_score,
                    "description_score": description_score,
                    "category_color_score": cat_color_score,
                    "location_score": location_score,
                    "time_score": time_score,
                    "overall_score": overall_score,
                    "confidence_level": confidence,
                    "matching_reasons": reasons[:6],
                    "conflicting_info": conflicts[:4],
                    "recommendation": recommendation,
                }
            )

        results.sort(key=lambda r: r["overall_score"], reverse=True)
        return results[:max_candidates]
