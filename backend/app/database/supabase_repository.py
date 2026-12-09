"""Real Supabase PostgreSQL + Supabase Auth + Supabase Storage repository."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from supabase import Client, create_client

from app.config import get_settings


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SupabaseRepository:
    """Production repository backed by Supabase Postgres, Auth, and Storage."""

    uses_supabase: bool = True

    def __init__(self, url: str, service_role_key: str, anon_key: str = "") -> None:
        self.url = url
        self.service_role_key = service_role_key
        self.anon_key = anon_key or service_role_key
        self.client: Client = create_client(url, service_role_key)

    def _auth_client(self) -> Client:
        """Create a transient client for password sign-in so service_role client session stays clean."""
        return create_client(self.url, self.anon_key)

    # ------------------------------------------------------------------
    # Profiles & Auth
    # ------------------------------------------------------------------
    def get_profile_by_email(self, email: str) -> dict[str, Any] | None:
        res = (
            self.client.table("profiles")
            .select("*")
            .ilike("email", email.strip())
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def get_profile_by_id(self, user_id: str) -> dict[str, Any] | None:
        res = self.client.table("profiles").select("*").eq("id", user_id).limit(1).execute()
        return res.data[0] if res.data else None

    def create_profile(self, data: dict[str, Any]) -> dict[str, Any]:
        email = data["email"].lower().strip()
        existing = self.get_profile_by_email(email)
        if existing:
            return existing

        raw_password = data.get("raw_password") or f"Tmp-{uuid.uuid4().hex}!"
        user_id = data.get("id")
        try:
            auth_payload: dict[str, Any] = {
                "email": email,
                "password": raw_password,
                "email_confirm": True,
                "user_metadata": {"full_name": data["full_name"]},
            }
            created_user = self.client.auth.admin.create_user(auth_payload)
            if created_user and created_user.user:
                user_id = created_user.user.id
        except Exception:
            # Look up existing auth user by listing users if already created
            try:
                users_resp = self.client.auth.admin.list_users()
                for u in users_resp or []:
                    if getattr(u, "email", "").lower() == email:
                        user_id = u.id
                        break
            except Exception:
                pass

        if not user_id:
            raise RuntimeError(f"Unable to provision Supabase Auth user for {email}")

        profile_row = {
            "id": user_id,
            "full_name": data["full_name"],
            "email": email,
            "phone": data.get("phone"),
            "organization": data.get("organization", "State University Campus"),
            "student_id": data.get("student_id"),
            "avatar_url": data.get("avatar_url"),
            "role": data.get("role", "user"),
        }
        self.client.table("profiles").upsert(profile_row, on_conflict="id").execute()

        if profile_row["role"] in ("admin", "moderator"):
            self.client.table("admin_roles").upsert(
                {"user_id": user_id, "role_name": profile_row["role"]},
                on_conflict="user_id,role_name",
            ).execute()

        return self.get_profile_by_id(user_id) or profile_row

    def authenticate_user(self, email: str, password: str) -> dict[str, Any] | None:
        try:
            auth_res = self._auth_client().auth.sign_in_with_password(
                {"email": email.lower().strip(), "password": password}
            )
            if not auth_res or not auth_res.user:
                return None
            return self.get_profile_by_id(auth_res.user.id) or self.get_profile_by_email(email)
        except Exception:
            return None

    def send_password_reset_email(self, email: str) -> bool:
        try:
            self._auth_client().auth.reset_password_for_email(email.lower().strip())
            return True
        except Exception:
            return False

    def update_user_password(self, user_id: str, new_password: str) -> bool:
        try:
            self.client.auth.admin.update_user_by_id(user_id, {"password": new_password})
            return True
        except Exception:
            return False

    def update_profile(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        allowed = {"full_name", "phone", "organization", "student_id", "avatar_url", "role"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_profile_by_id(user_id)
        self.client.table("profiles").update(fields).eq("id", user_id).execute()
        if "role" in fields:
            self.client.table("admin_roles").delete().eq("user_id", user_id).execute()
            if fields["role"] in ("admin", "moderator"):
                self.client.table("admin_roles").insert(
                    {"user_id": user_id, "role_name": fields["role"]}
                ).execute()
        return self.get_profile_by_id(user_id)

    def list_profiles(self) -> list[dict[str, Any]]:
        res = self.client.table("profiles").select("*").order("created_at", desc=True).execute()
        return list(res.data or [])

    def is_admin(self, user_id: str) -> bool:
        res = self.client.table("admin_roles").select("id").eq("user_id", user_id).limit(1).execute()
        return bool(res.data)

    # ------------------------------------------------------------------
    # Lost & Found Items
    # ------------------------------------------------------------------
    def _attach_images_batch(self, item_type: str, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not items:
            return items
        ids = [it["id"] for it in items]
        img_res = (
            self.client.table("item_images")
            .select("*")
            .eq("item_type", item_type)
            .in_("item_id", ids)
            .order("created_at", desc=False)
            .execute()
        )
        by_item: dict[str, list[dict[str, Any]]] = {}
        for img in img_res.data or []:
            by_item.setdefault(img["item_id"], []).append(img)
        for it in items:
            it["images"] = by_item.get(it["id"], [])
            it["item_type"] = item_type
        return items

    def create_lost_item(self, data: dict[str, Any]) -> dict[str, Any]:
        item_id = data.get("id") or str(uuid.uuid4())
        payload = {
            "id": item_id,
            "user_id": data["user_id"],
            "title": data["title"],
            "category": data["category"],
            "description": data["description"],
            "color": data["color"],
            "brand": data.get("brand"),
            "distinctive_features_public": data.get("distinctive_features_public"),
            "private_verification_details": data.get("private_verification_details"),
            "last_seen_date": data["last_seen_date"],
            "last_seen_time": data.get("last_seen_time") or None,
            "last_seen_location": data["last_seen_location"],
            "campus_zone": data.get("campus_zone"),
            "latitude": data.get("latitude"),
            "longitude": data.get("longitude"),
            "additional_info": data.get("additional_info"),
            "ai_extracted_features": data.get("ai_extracted_features", {}),
            "status": data.get("status", "open"),
            "is_demo": bool(data.get("is_demo", False)),
        }
        self.client.table("lost_items").upsert(payload, on_conflict="id").execute()
        return self.get_lost_item(item_id)  # type: ignore[return-value]

    def create_found_item(self, data: dict[str, Any]) -> dict[str, Any]:
        item_id = data.get("id") or str(uuid.uuid4())
        payload = {
            "id": item_id,
            "user_id": data["user_id"],
            "title": data["title"],
            "category": data["category"],
            "description": data["description"],
            "color": data["color"],
            "brand": data.get("brand"),
            "distinctive_features_public": data.get("distinctive_features_public"),
            "private_verification_details": data.get("private_verification_details"),
            "found_date": data["found_date"],
            "found_time": data.get("found_time") or None,
            "found_location": data["found_location"],
            "campus_zone": data.get("campus_zone"),
            "latitude": data.get("latitude"),
            "longitude": data.get("longitude"),
            "additional_observations": data.get("additional_observations"),
            "ai_extracted_features": data.get("ai_extracted_features", {}),
            "is_valuable_restricted": bool(data.get("is_valuable_restricted", False)),
            "status": data.get("status", "open"),
            "is_demo": bool(data.get("is_demo", False)),
        }
        self.client.table("found_items").upsert(payload, on_conflict="id").execute()
        return self.get_found_item(item_id)  # type: ignore[return-value]

    def get_lost_item(self, item_id: str) -> dict[str, Any] | None:
        res = self.client.table("lost_items").select("*").eq("id", item_id).limit(1).execute()
        if not res.data:
            return None
        return self._attach_images_batch("lost", [res.data[0]])[0]

    def get_found_item(self, item_id: str) -> dict[str, Any] | None:
        res = self.client.table("found_items").select("*").eq("id", item_id).limit(1).execute()
        if not res.data:
            return None
        return self._attach_images_batch("found", [res.data[0]])[0]

    def update_item_status(self, item_type: str, item_id: str, status: str, ai_features: dict[str, Any] | None = None) -> None:
        table = "lost_items" if item_type == "lost" else "found_items"
        updates: dict[str, Any] = {"status": status}
        if ai_features is not None:
            updates["ai_extracted_features"] = ai_features
        self.client.table(table).update(updates).eq("id", item_id).execute()

    def update_item_ai_features(self, item_type: str, item_id: str, ai_features: dict[str, Any]) -> None:
        table = "lost_items" if item_type == "lost" else "found_items"
        self.client.table(table).update({"ai_extracted_features": ai_features}).eq("id", item_id).execute()

    def list_items(
        self,
        item_type: str,
        *,
        search: str | None = None,
        category: str | None = None,
        location: str | None = None,
        date_from: str | None = None,
        color: str | None = None,
        user_id: str | None = None,
        include_removed: bool = False,
        sort: str = "newest",
        page: int = 1,
        limit: int = 12,
    ) -> dict[str, Any]:
        table = "lost_items" if item_type == "lost" else "found_items"
        date_col = "last_seen_date" if item_type == "lost" else "found_date"
        loc_col = "last_seen_location" if item_type == "lost" else "found_location"

        q = self.client.table(table).select("*", count="exact")
        if not include_removed:
            q = q.neq("status", "removed")
        if user_id:
            q = q.eq("user_id", user_id)
        if category and category != "All":
            q = q.eq("category", category)
        if color and color != "All":
            q = q.ilike("color", f"%{color}%")
        if location and location != "All":
            q = q.or_(f"{loc_col}.ilike.%{location}%,campus_zone.ilike.%{location}%")
        if date_from:
            q = q.gte(date_col, date_from)
        if search:
            s = search.replace(",", " ").strip()
            q = q.or_(f"title.ilike.%{s}%,description.ilike.%{s}%,brand.ilike.%{s}%,color.ilike.%{s}%")

        q = q.order("created_at", desc=True)
        offset = max(0, (page - 1) * limit)

        if sort == "match_score":
            all_res = q.execute()
            rows = list(all_res.data or [])
            total = all_res.count if all_res.count is not None else len(rows)
            match_fk = "lost_item_id" if item_type == "lost" else "found_item_id"
            m_res = self.client.table("item_matches").select(f"{match_fk},overall_score").execute()
            best_score: dict[str, float] = {}
            for m in m_res.data or []:
                fk_id = m.get(match_fk)
                if fk_id:
                    best_score[fk_id] = max(best_score.get(fk_id, 0.0), float(m.get("overall_score") or 0))
            rows.sort(key=lambda r: (best_score.get(r["id"], 0.0), r.get("created_at", "")), reverse=True)
            paged = rows[offset : offset + limit]
        else:
            res = q.range(offset, offset + limit - 1).execute()
            paged = list(res.data or [])
            total = res.count if res.count is not None else len(paged)

        items = self._attach_images_batch(item_type, paged)
        return {"items": items, "total": total, "page": page, "limit": limit}

    # ------------------------------------------------------------------
    # Images & Storage
    # ------------------------------------------------------------------
    def create_item_image(self, data: dict[str, Any]) -> dict[str, Any]:
        image_id = data.get("id") or str(uuid.uuid4())
        payload = {
            "id": image_id,
            "item_type": data["item_type"],
            "item_id": data["item_id"],
            "storage_path": data["storage_path"],
            "public_url": data["public_url"],
            "mime_type": data["mime_type"],
            "file_size": data["file_size"],
            "ai_vision_analysis": data.get("ai_vision_analysis", {}),
            "uploaded_by": data["uploaded_by"],
        }
        res = self.client.table("item_images").insert(payload).execute()
        return res.data[0] if res.data else payload

    def get_images_for_item(self, item_type: str, item_id: str) -> list[dict[str, Any]]:
        res = (
            self.client.table("item_images")
            .select("*")
            .eq("item_type", item_type)
            .eq("item_id", item_id)
            .order("created_at", desc=False)
            .execute()
        )
        return list(res.data or [])

    def get_image_by_id(self, image_id: str) -> dict[str, Any] | None:
        res = self.client.table("item_images").select("*").eq("id", image_id).limit(1).execute()
        return res.data[0] if res.data else None

    def delete_image(self, image_id: str) -> None:
        self.client.table("item_images").delete().eq("id", image_id).execute()

    def upload_to_supabase_storage(self, object_path: str, data: bytes, mime_type: str) -> str | None:
        settings = get_settings()
        try:
            bucket = settings.supabase_storage_bucket
            self.client.storage.from_(bucket).upload(
                object_path, data, {"content-type": mime_type, "upsert": "true"}
            )
            return self.client.storage.from_(bucket).get_public_url(object_path)
        except Exception:
            return None

    def delete_from_supabase_storage(self, object_path: str) -> None:
        settings = get_settings()
        try:
            self.client.storage.from_(settings.supabase_storage_bucket).remove([object_path])
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Matches
    # ------------------------------------------------------------------
    def upsert_match(self, data: dict[str, Any]) -> dict[str, Any]:
        existing = (
            self.client.table("item_matches")
            .select("*")
            .eq("lost_item_id", data["lost_item_id"])
            .eq("found_item_id", data["found_item_id"])
            .limit(1)
            .execute()
        )
        if existing.data:
            match_id = existing.data[0]["id"]
            updates = {
                "visual_score": data["visual_score"],
                "description_score": data["description_score"],
                "category_color_score": data["category_color_score"],
                "location_score": data["location_score"],
                "time_score": data["time_score"],
                "overall_score": data["overall_score"],
                "confidence_level": data["confidence_level"],
                "matching_reasons": data.get("matching_reasons", []),
                "conflicting_info": data.get("conflicting_info", []),
                "recommendation": data["recommendation"],
            }
            self.client.table("item_matches").update(updates).eq("id", match_id).execute()
        else:
            match_id = data.get("id") or str(uuid.uuid4())
            payload = {
                "id": match_id,
                "lost_item_id": data["lost_item_id"],
                "found_item_id": data["found_item_id"],
                "visual_score": data["visual_score"],
                "description_score": data["description_score"],
                "category_color_score": data["category_color_score"],
                "location_score": data["location_score"],
                "time_score": data["time_score"],
                "overall_score": data["overall_score"],
                "confidence_level": data["confidence_level"],
                "matching_reasons": data.get("matching_reasons", []),
                "conflicting_info": data.get("conflicting_info", []),
                "recommendation": data["recommendation"],
                "status": data.get("status", "pending"),
                "is_demo": bool(data.get("is_demo", False)),
            }
            self.client.table("item_matches").insert(payload).execute()
        return self.get_match(match_id)  # type: ignore[return-value]

    def get_match(self, match_id: str) -> dict[str, Any] | None:
        res = self.client.table("item_matches").select("*").eq("id", match_id).limit(1).execute()
        return res.data[0] if res.data else None

    def update_match_status(self, match_id: str, status: str) -> dict[str, Any] | None:
        self.client.table("item_matches").update({"status": status}).eq("id", match_id).execute()
        return self.get_match(match_id)

    def list_matches(self, user_id: str | None = None, is_admin: bool = False) -> list[dict[str, Any]]:
        res = self.client.table("item_matches").select("*").order("overall_score", desc=True).execute()
        matches = list(res.data or [])
        if is_admin or user_id is None:
            return matches

        lost_ids = {
            r["id"]
            for r in (self.client.table("lost_items").select("id").eq("user_id", user_id).execute().data or [])
        }
        found_ids = {
            r["id"]
            for r in (self.client.table("found_items").select("id").eq("user_id", user_id).execute().data or [])
        }
        return [
            m for m in matches
            if m.get("is_demo") or m["lost_item_id"] in lost_ids or m["found_item_id"] in found_ids
        ]

    # ------------------------------------------------------------------
    # Verification
    # ------------------------------------------------------------------
    def create_verification_questions(self, data: dict[str, Any]) -> dict[str, Any]:
        q_id = data.get("id") or str(uuid.uuid4())
        payload = {
            "id": q_id,
            "match_id": data["match_id"],
            "claimant_id": data["claimant_id"],
            "questions": data.get("questions", []),
            "expected_answer_criteria": data.get("expected_answer_criteria", []),
            "generated_by_agent": data.get("generated_by_agent", "OwnershipVerificationAgent"),
            "status": data.get("status", "awaiting_answers"),
        }
        res = self.client.table("verification_questions").insert(payload).execute()
        return res.data[0] if res.data else payload

    def get_verification_questions_for_match(self, match_id: str) -> dict[str, Any] | None:
        res = (
            self.client.table("verification_questions")
            .select("*")
            .eq("match_id", match_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def update_verification_questions_status(self, q_id: str, status: str) -> None:
        self.client.table("verification_questions").update({"status": status}).eq("id", q_id).execute()

    def create_verification_response(self, data: dict[str, Any]) -> dict[str, Any]:
        r_id = data.get("id") or str(uuid.uuid4())
        payload = {
            "id": r_id,
            "question_id": data["question_id"],
            "match_id": data["match_id"],
            "claimant_id": data["claimant_id"],
            "answers": data.get("answers", []),
            "ai_evaluation_score": data.get("ai_evaluation_score", 0),
            "ai_evaluation_notes": data.get("ai_evaluation_notes"),
            "suspicious_flags": data.get("suspicious_flags", []),
            "reviewer_decision": data.get("reviewer_decision", "pending"),
            "reviewed_by": data.get("reviewed_by"),
            "reviewed_at": data.get("reviewed_at"),
        }
        res = self.client.table("verification_responses").insert(payload).execute()
        return res.data[0] if res.data else payload

    def get_verification_response(self, response_id: str) -> dict[str, Any] | None:
        res = self.client.table("verification_responses").select("*").eq("id", response_id).limit(1).execute()
        return res.data[0] if res.data else None

    def get_verification_response_for_match(self, match_id: str) -> dict[str, Any] | None:
        res = (
            self.client.table("verification_responses")
            .select("*")
            .eq("match_id", match_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def list_verification_responses(self, decision: str | None = None) -> list[dict[str, Any]]:
        q = self.client.table("verification_responses").select("*")
        if decision:
            q = q.eq("reviewer_decision", decision)
        res = q.order("created_at", desc=True).execute()
        return list(res.data or [])

    def update_verification_decision(self, response_id: str, decision: str, reviewer_id: str) -> dict[str, Any] | None:
        self.client.table("verification_responses").update(
            {"reviewer_decision": decision, "reviewed_by": reviewer_id, "reviewed_at": utcnow_iso()}
        ).eq("id", response_id).execute()
        return self.get_verification_response(response_id)

    # ------------------------------------------------------------------
    # Recovery
    # ------------------------------------------------------------------
    def upsert_recovery_request(self, data: dict[str, Any]) -> dict[str, Any]:
        existing = self.get_recovery_by_match(data["match_id"])
        if existing:
            updates: dict[str, Any] = {}
            if data.get("status") is not None:
                updates["status"] = data["status"]
            if data.get("handover_location_private") is not None:
                updates["handover_location_private"] = data["handover_location_private"]
            if data.get("handover_scheduled_at") is not None:
                updates["handover_scheduled_at"] = data["handover_scheduled_at"]
            if updates:
                self.client.table("recovery_requests").update(updates).eq("id", existing["id"]).execute()
            return self.get_recovery_by_id(existing["id"]) or existing

        rec_id = data.get("id") or str(uuid.uuid4())
        payload = {
            "id": rec_id,
            "match_id": data["match_id"],
            "lost_owner_id": data["lost_owner_id"],
            "finder_id": data["finder_id"],
            "status": data.get("status", "Match Found"),
            "handover_location_private": data.get("handover_location_private"),
            "handover_scheduled_at": data.get("handover_scheduled_at"),
            "owner_confirmed": bool(data.get("owner_confirmed", False)),
            "finder_confirmed": bool(data.get("finder_confirmed", False)),
            "dispute_reason": data.get("dispute_reason"),
            "admin_resolution_notes": data.get("admin_resolution_notes"),
            "resolved_by": data.get("resolved_by"),
        }
        self.client.table("recovery_requests").insert(payload).execute()
        return self.get_recovery_by_id(rec_id) or payload

    def get_recovery_by_id(self, rec_id: str) -> dict[str, Any] | None:
        res = self.client.table("recovery_requests").select("*").eq("id", rec_id).limit(1).execute()
        return res.data[0] if res.data else None

    def get_recovery_by_match(self, match_id: str) -> dict[str, Any] | None:
        res = self.client.table("recovery_requests").select("*").eq("match_id", match_id).limit(1).execute()
        return res.data[0] if res.data else None

    def update_recovery(self, rec_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        allowed = {
            "status", "handover_location_private", "handover_scheduled_at",
            "owner_confirmed", "finder_confirmed", "dispute_reason",
            "admin_resolution_notes", "resolved_by",
        }
        fields = {k: v for k, v in updates.items() if k in allowed}
        if fields:
            self.client.table("recovery_requests").update(fields).eq("id", rec_id).execute()
        return self.get_recovery_by_id(rec_id)

    def list_recoveries(self, user_id: str | None = None, is_admin: bool = False) -> list[dict[str, Any]]:
        res = self.client.table("recovery_requests").select("*").order("updated_at", desc=True).execute()
        rows = list(res.data or [])
        if is_admin or user_id is None:
            return rows
        demo_match_ids = {
            m["id"]
            for m in (self.client.table("item_matches").select("id").eq("is_demo", True).execute().data or [])
        }
        return [
            r for r in rows
            if r["lost_owner_id"] == user_id or r["finder_id"] == user_id or r["match_id"] in demo_match_ids
        ]

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------
    def create_notification(self, data: dict[str, Any]) -> dict[str, Any] | None:
        dedup_key = data.get("dedup_key")
        if dedup_key:
            existing = (
                self.client.table("notifications")
                .select("id")
                .eq("dedup_key", dedup_key)
                .limit(1)
                .execute()
            )
            if existing.data:
                return None

        payload = {
            "id": data.get("id") or str(uuid.uuid4()),
            "user_id": data["user_id"],
            "match_id": data.get("match_id"),
            "event_type": data["event_type"],
            "title": data["title"],
            "message": data["message"],
            "channel": data.get("channel", "in_app"),
            "is_read": bool(data.get("is_read", False)),
            "dedup_key": dedup_key,
            "metadata": data.get("metadata", {}),
        }
        res = self.client.table("notifications").insert(payload).execute()
        return res.data[0] if res.data else payload

    def list_notifications(self, user_id: str, unread_only: bool = False) -> list[dict[str, Any]]:
        q = self.client.table("notifications").select("*").eq("user_id", user_id)
        if unread_only:
            q = q.eq("is_read", False)
        res = q.order("created_at", desc=True).execute()
        return list(res.data or [])

    def mark_notification_read(self, notif_id: str, user_id: str) -> dict[str, Any] | None:
        self.client.table("notifications").update({"is_read": True}).eq("id", notif_id).eq("user_id", user_id).execute()
        res = (
            self.client.table("notifications")
            .select("*")
            .eq("id", notif_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def mark_all_notifications_read(self, user_id: str) -> int:
        res = (
            self.client.table("notifications")
            .update({"is_read": True})
            .eq("user_id", user_id)
            .eq("is_read", False)
            .execute()
        )
        return len(res.data or [])

    # ------------------------------------------------------------------
    # Agent Activity, Audit Logs, Categories, Stats
    # ------------------------------------------------------------------
    def log_agent_activity(self, data: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "id": data.get("id") or str(uuid.uuid4()),
            "run_id": data["run_id"],
            "trigger_item_type": data.get("trigger_item_type"),
            "trigger_item_id": data.get("trigger_item_id"),
            "agent_name": data["agent_name"],
            "agent_role": data["agent_role"],
            "step_order": data.get("step_order", 1),
            "status": data["status"],
            "input_payload": data.get("input_payload", {}),
            "output_payload": data.get("output_payload", {}),
            "duration_ms": data.get("duration_ms", 0),
            "needs_human_approval": bool(data.get("needs_human_approval", False)),
            "is_demo": bool(data.get("is_demo", False)),
            "error_message": data.get("error_message"),
        }
        res = self.client.table("agent_activity_logs").insert(payload).execute()
        return res.data[0] if res.data else payload

    def list_agent_activity(self, run_id: str | None = None, limit: int = 80) -> list[dict[str, Any]]:
        if run_id:
            res = (
                self.client.table("agent_activity_logs")
                .select("*")
                .eq("run_id", run_id)
                .order("step_order", desc=False)
                .execute()
            )
        else:
            res = (
                self.client.table("agent_activity_logs")
                .select("*")
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )
        return list(res.data or [])

    def log_audit(
        self,
        actor_id: str | None,
        action: str,
        target_type: str,
        target_id: str | None = None,
        details: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> None:
        self.client.table("audit_logs").insert(
            {
                "id": str(uuid.uuid4()),
                "actor_id": actor_id,
                "action": action,
                "target_type": target_type,
                "target_id": target_id,
                "details": details or {},
                "ip_address": ip_address,
            }
        ).execute()

    def list_audit_logs(self, limit: int = 100) -> list[dict[str, Any]]:
        res = self.client.table("audit_logs").select("*").order("created_at", desc=True).limit(limit).execute()
        return list(res.data or [])

    def list_categories(self, active_only: bool = False) -> list[dict[str, Any]]:
        q = self.client.table("categories").select("*")
        if active_only:
            q = q.eq("is_active", True)
        res = q.order("name", desc=False).execute()
        return list(res.data or [])

    def create_category(self, name: str) -> dict[str, Any]:
        res = self.client.table("categories").insert({"name": name.strip(), "is_active": True}).execute()
        return res.data[0]

    def update_category(self, cat_id: str, is_active: bool) -> dict[str, Any] | None:
        res = self.client.table("categories").update({"is_active": is_active}).eq("id", cat_id).execute()
        return res.data[0] if res.data else None

    def get_dashboard_stats(self, user_id: str | None = None) -> dict[str, Any]:
        lost_rows = (
            self.client.table("lost_items")
            .select("id,user_id,category")
            .neq("status", "removed")
            .execute()
            .data
            or []
        )
        found_rows = (
            self.client.table("found_items")
            .select("id,user_id,category")
            .neq("status", "removed")
            .execute()
            .data
            or []
        )
        matches_count = (
            self.client.table("item_matches")
            .select("id", count="exact")
            .neq("status", "rejected")
            .execute()
            .count
            or 0
        )
        rec_rows = self.client.table("recovery_requests").select("status").execute().data or []
        users_count = self.client.table("profiles").select("id", count="exact").execute().count or 0

        recovered = sum(1 for r in rec_rows if r["status"] == "Successfully Recovered")
        pending_verif = sum(1 for r in rec_rows if r["status"] in ("Awaiting Verification", "Verification In Progress"))
        disputed = sum(1 for r in rec_rows if r["status"] == "Disputed")

        my_lost = sum(1 for r in lost_rows if user_id and r["user_id"] == user_id)
        my_found = sum(1 for r in found_rows if user_id and r["user_id"] == user_id)

        counts: dict[str, int] = {}
        for r in lost_rows + found_rows:
            cat = r.get("category") or "Other"
            counts[cat] = counts.get(cat, 0) + 1
        breakdown = [
            {"category": k, "count": v}
            for k, v in sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
        ]

        return {
            "total_lost": len(lost_rows),
            "total_found": len(found_rows),
            "potential_matches": matches_count,
            "recovered_items": recovered,
            "pending_verification": pending_verif,
            "disputed_claims": disputed,
            "total_users": users_count,
            "my_lost": my_lost,
            "my_found": my_found,
            "category_breakdown": breakdown,
        }
