"""Agent 3: Ownership Verification Agent - Security and Ownership Verification Specialist."""

from __future__ import annotations

import json
import re
from typing import Any

from app.config import get_settings

SYSTEM_INSTRUCTION = (
    "You are the Ownership Verification Agent (Security & Ownership Verification Specialist). "
    "Generate 3 specific ownership verification questions based on private item details that are NOT shown in public listings. "
    "Evaluate claimant responses carefully against protected records, flag suspicious or generic answers, "
    "and NEVER reveal expected answers in any output. Never auto-approve ownership without sufficient evidence or admin approval."
)


class OwnershipVerificationAgent:
    """Agent 3: Security and Ownership Verification Specialist."""

    name = "Ownership Verification Agent"
    role = "Security & Ownership Verification Specialist"

    def generate_questions(
        self,
        lost_item: dict[str, Any],
        found_item: dict[str, Any],
    ) -> dict[str, Any]:
        """Generate 3 verification questions from protected details without leaking expected answers."""
        settings = get_settings()
        private_found = (found_item.get("private_verification_details") or "").strip()
        private_lost = (lost_item.get("private_verification_details") or "").strip()
        category = found_item.get("category") or lost_item.get("category") or "Item"
        reference_secret = private_found or private_lost

        if settings.is_gemini_configured and reference_secret:
            try:
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=settings.gemini_api_key)
                prompt = (
                    f"{SYSTEM_INSTRUCTION}\n\n"
                    f"Item Category: {category}\n"
                    f"Public Description: {found_item.get('description')}\n"
                    f"Protected Finder/Owner Notes (DO NOT LEAK ANSWERS): {reference_secret}\n\n"
                    "Return JSON with:\n"
                    "- questions: array of 3 objects {id: 'q1'|'q2'|'q3', prompt: string, hint: string}\n"
                    "- expected_keywords: array of 3 short reference strings for server-side scoring only."
                )
                resp = client.models.generate_content(
                    model=settings.gemini_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
                )
                parsed = json.loads(resp.text)
                if parsed.get("questions"):
                    return {
                        "questions": parsed["questions"][:3],
                        "expected_answer_criteria": parsed.get("expected_keywords", []),
                        "mode": "gemini_ai",
                    }
            except Exception:
                pass

        # Deterministic category-aware private verification questions
        if category == "Wallet":
            questions = [
                {
                    "id": "q1",
                    "prompt": "Name one specific card, pass, or document stored inside the wallet (include color or last digits if known).",
                    "hint": "Do not enter full sensitive card numbers; partial identifiers or card type suffice.",
                },
                {
                    "id": "q2",
                    "prompt": "Mention any non-standard item, bookmark, receipt, or keepsake tucked inside the compartments.",
                    "hint": "Describe personal items not visible from the outside.",
                },
                {
                    "id": "q3",
                    "prompt": "Are there any initials, monograms, or hidden inner markings inside the wallet?",
                    "hint": "Specify exact letters or placement.",
                },
            ]
        elif category in ("Phone", "Laptop", "Earphones"):
            questions = [
                {
                    "id": "q1",
                    "prompt": "Describe the lock screen wallpaper, paired Bluetooth device name, or inner engraving.",
                    "hint": "Provide details only the device owner would know.",
                },
                {
                    "id": "q2",
                    "prompt": "Provide the last 4 characters of the serial number, sticker placement, or hidden protective markings.",
                    "hint": "Partial serial or personal engraving.",
                },
                {
                    "id": "q3",
                    "prompt": "Describe any accessory, cable, or case interior detail not mentioned in the public listing.",
                    "hint": "Example: contact label or subtle scuff location.",
                },
            ]
        else:
            questions = [
                {
                    "id": "q1",
                    "prompt": f"Describe a private marking, name label, or hidden detail inside/underneath this {category.lower()}.",
                    "hint": "Something not visible in the public listing photo.",
                },
                {
                    "id": "q2",
                    "prompt": f"What specific contents, numbers, or personal accessories accompanied the {category.lower()}?",
                    "hint": "Be as specific as possible.",
                },
                {
                    "id": "q3",
                    "prompt": "Confirm the approximate time window and exact spot where you last had it in your possession.",
                    "hint": "Helps verify timeline consistency.",
                },
            ]

        # Extract protected server-side keywords (never returned to claimant!)
        criteria_tokens = re.findall(r"[a-zA-Z0-9\.\-]{3,}", reference_secret)
        criteria = [t for t in criteria_tokens if t.lower() not in {"the", "and", "with", "inside", "contains", "has", "for"}][:8]
        if not criteria:
            criteria = [lost_item.get("color", ""), lost_item.get("brand") or "", lost_item.get("last_seen_location", "")]

        return {
            "questions": questions,
            "expected_answer_criteria": criteria,
            "mode": "local_rule_engine",
        }

    def evaluate_answers(
        self,
        answers: list[dict[str, str]],
        expected_criteria: list[str],
        protected_found_notes: str | None,
        protected_lost_notes: str | None,
    ) -> dict[str, Any]:
        """Score claimant answers against protected reference records and flag suspicious claims."""
        combined_answers = " ".join(a.get("answer", "") for a in answers).strip()
        answer_lower = combined_answers.lower()
        suspicious_flags: list[str] = []

        if len(combined_answers) < 12 or any(len(a.get("answer", "").strip()) < 2 for a in answers):
            suspicious_flags.append("Incomplete or overly brief verification response.")

        generic_phrases = {"i don't know", "not sure", "maybe", "forgot", "black", "mine", "yes"}
        if answer_lower in generic_phrases:
            suspicious_flags.append("Generic non-specific answer detected.")

        reference_text = " ".join(filter(None, [protected_found_notes or "", protected_lost_notes or "", " ".join(expected_criteria)])).lower()
        ref_tokens = {
            t for t in re.findall(r"[a-z0-9]{3,}", reference_text)
            if t not in {"the", "and", "with", "near", "inside", "contains", "blue", "black", "white"}
        }
        ans_tokens = set(re.findall(r"[a-z0-9]{2,}", answer_lower))

        matched_tokens = ref_tokens & ans_tokens
        if ref_tokens:
            overlap_ratio = len(matched_tokens) / min(len(ref_tokens), 5)
            score = round(min(98.0, max(15.0, overlap_ratio * 85.0 + (15.0 if len(combined_answers) > 25 else 0.0))), 1)
        else:
            score = 62.0 if len(combined_answers) >= 25 else 30.0

        if score < 45:
            suspicious_flags.append("Claimant answers showed low alignment with protected item observations.")

        # Never auto-approve outright when suspicious flags exist; high scores still go through review/confirmation
        if score >= 70 and not suspicious_flags:
            recommended_decision = "ready_for_admin_approval"
            needs_admin = True
            notes = (
                f"Claimant demonstrated strong alignment ({score}/100) with protected verification criteria. "
                "Queued for explicit administrator approval before handover scheduling."
            )
        elif score >= 45:
            recommended_decision = "needs_admin_review"
            needs_admin = True
            notes = (
                f"Partial alignment ({score}/100). Human administrator review is required to confirm ownership."
            )
        else:
            recommended_decision = "needs_admin_review"
            needs_admin = True
            notes = (
                f"Low verification score ({score}/100). Flagged for administrator inspection or rejection."
            )

        return {
            "ai_evaluation_score": score,
            "ai_evaluation_notes": notes,
            "suspicious_flags": suspicious_flags,
            "recommended_decision": recommended_decision,
            "needs_human_approval": needs_admin,
        }
