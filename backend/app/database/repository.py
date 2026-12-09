"""SQLite + optional Supabase repository implementing all 12 Lost & Found tables."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.config import get_settings

JSON_FIELDS = {
    "ai_extracted_features",
    "ai_vision_analysis",
    "matching_reasons",
    "conflicting_info",
    "questions",
    "expected_answer_criteria",
    "answers",
    "suspicious_flags",
    "metadata",
    "input_payload",
    "output_payload",
    "details",
}

BOOL_FIELDS = {"is_valuable_restricted", "is_demo", "is_read", "owner_confirmed", "finder_confirmed", "needs_human_approval"}


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _serialize_row(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    out = dict(row)
    for k in JSON_FIELDS:
        if k in out and isinstance(out[k], str):
            try:
                out[k] = json.loads(out[k])
            except json.JSONDecodeError:
                pass
    for k in BOOL_FIELDS:
        if k in out and isinstance(out[k], int):
            out[k] = bool(out[k])
    return out


class DatabaseRepository:
    """Thread-safe SQLite repository with optional Supabase sync hooks."""

    def __init__(self, db_path: Path | None = None) -> None:
        settings = get_settings()
        self.db_path = db_path or settings.sqlite_db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._supabase_client = None
        if settings.is_supabase_configured:
            try:
                from supabase import create_client
                self._supabase_client = create_client(settings.supabase_url, settings.supabase_service_role_key)
            except Exception:
                self._supabase_client = None
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS profiles (
                    id TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    phone TEXT,
                    organization TEXT NOT NULL DEFAULT 'State University Campus',
                    student_id TEXT,
                    avatar_url TEXT,
                    role TEXT NOT NULL DEFAULT 'user',
                    reset_token TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS admin_roles (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                    role_name TEXT NOT NULL,
                    granted_by TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, role_name)
                );

                CREATE TABLE IF NOT EXISTS lost_items (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    color TEXT NOT NULL,
                    brand TEXT,
                    distinctive_features_public TEXT,
                    private_verification_details TEXT,
                    last_seen_date TEXT NOT NULL,
                    last_seen_time TEXT,
                    last_seen_location TEXT NOT NULL,
                    campus_zone TEXT,
                    latitude REAL,
                    longitude REAL,
                    additional_info TEXT,
                    ai_extracted_features TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL DEFAULT 'open',
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS found_items (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    color TEXT NOT NULL,
                    brand TEXT,
                    distinctive_features_public TEXT,
                    private_verification_details TEXT,
                    found_date TEXT NOT NULL,
                    found_time TEXT,
                    found_location TEXT NOT NULL,
                    campus_zone TEXT,
                    latitude REAL,
                    longitude REAL,
                    additional_observations TEXT,
                    ai_extracted_features TEXT NOT NULL DEFAULT '{}',
                    is_valuable_restricted INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'open',
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS item_images (
                    id TEXT PRIMARY KEY,
                    item_type TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    storage_path TEXT NOT NULL,
                    public_url TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    ai_vision_analysis TEXT NOT NULL DEFAULT '{}',
                    uploaded_by TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS item_matches (
                    id TEXT PRIMARY KEY,
                    lost_item_id TEXT NOT NULL REFERENCES lost_items(id) ON DELETE CASCADE,
                    found_item_id TEXT NOT NULL REFERENCES found_items(id) ON DELETE CASCADE,
                    visual_score REAL NOT NULL DEFAULT 0,
                    description_score REAL NOT NULL DEFAULT 0,
                    category_color_score REAL NOT NULL DEFAULT 0,
                    location_score REAL NOT NULL DEFAULT 0,
                    time_score REAL NOT NULL DEFAULT 0,
                    overall_score REAL NOT NULL DEFAULT 0,
                    confidence_level TEXT NOT NULL,
                    matching_reasons TEXT NOT NULL DEFAULT '[]',
                    conflicting_info TEXT NOT NULL DEFAULT '[]',
                    recommendation TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(lost_item_id, found_item_id)
                );

                CREATE TABLE IF NOT EXISTS verification_questions (
                    id TEXT PRIMARY KEY,
                    match_id TEXT NOT NULL REFERENCES item_matches(id) ON DELETE CASCADE,
                    claimant_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                    questions TEXT NOT NULL DEFAULT '[]',
                    expected_answer_criteria TEXT NOT NULL DEFAULT '[]',
                    generated_by_agent TEXT NOT NULL DEFAULT 'OwnershipVerificationAgent',
                    status TEXT NOT NULL DEFAULT 'awaiting_answers',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS verification_responses (
                    id TEXT PRIMARY KEY,
                    question_id TEXT NOT NULL REFERENCES verification_questions(id) ON DELETE CASCADE,
                    match_id TEXT NOT NULL REFERENCES item_matches(id) ON DELETE CASCADE,
                    claimant_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                    answers TEXT NOT NULL DEFAULT '[]',
                    ai_evaluation_score REAL NOT NULL DEFAULT 0,
                    ai_evaluation_notes TEXT,
                    suspicious_flags TEXT NOT NULL DEFAULT '[]',
                    reviewer_decision TEXT NOT NULL DEFAULT 'pending',
                    reviewed_by TEXT,
                    reviewed_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS recovery_requests (
                    id TEXT PRIMARY KEY,
                    match_id TEXT NOT NULL UNIQUE REFERENCES item_matches(id) ON DELETE CASCADE,
                    lost_owner_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                    finder_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                    status TEXT NOT NULL DEFAULT 'Match Found',
                    handover_location_private TEXT,
                    handover_scheduled_at TEXT,
                    owner_confirmed INTEGER NOT NULL DEFAULT 0,
                    finder_confirmed INTEGER NOT NULL DEFAULT 0,
                    dispute_reason TEXT,
                    admin_resolution_notes TEXT,
                    resolved_by TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS notifications (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                    match_id TEXT,
                    event_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    channel TEXT NOT NULL DEFAULT 'in_app',
                    is_read INTEGER NOT NULL DEFAULT 0,
                    dedup_key TEXT UNIQUE,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS agent_activity_logs (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    trigger_item_type TEXT,
                    trigger_item_id TEXT,
                    agent_name TEXT NOT NULL,
                    agent_role TEXT NOT NULL,
                    step_order INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL,
                    input_payload TEXT NOT NULL DEFAULT '{}',
                    output_payload TEXT NOT NULL DEFAULT '{}',
                    duration_ms INTEGER NOT NULL DEFAULT 0,
                    needs_human_approval INTEGER NOT NULL DEFAULT 0,
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    error_message TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    id TEXT PRIMARY KEY,
                    actor_id TEXT,
                    action TEXT NOT NULL,
                    target_type TEXT NOT NULL,
                    target_id TEXT,
                    details TEXT NOT NULL DEFAULT '{}',
                    ip_address TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS categories (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );
                """
            )
            default_categories = [
                "Wallet", "Student ID", "Phone", "Laptop", "Keys", "Earphones",
                "Watch", "Bag", "Book", "Water Bottle", "Glasses", "Other"
            ]
            now = utcnow_iso()
            for cat in default_categories:
                conn.execute(
                    "INSERT OR IGNORE INTO categories (id, name, is_active, created_at) VALUES (?, ?, 1, ?)",
                    (str(uuid.uuid4()), cat, now),
                )

    # ------------------------------------------------------------------
    # Profiles & Auth
    # ------------------------------------------------------------------
    def get_profile_by_email(self, email: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM profiles WHERE LOWER(email) = LOWER(?)", (email,)).fetchone()
            return _serialize_row(row)

    def get_profile_by_id(self, user_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM profiles WHERE id = ?", (user_id,)).fetchone()
            return _serialize_row(row)

    def create_profile(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utcnow_iso()
        profile_id = data.get("id") or str(uuid.uuid4())
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO profiles (id, full_name, email, password_hash, phone, organization, student_id, avatar_url, role, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    data["full_name"],
                    data["email"].lower(),
                    data["password_hash"],
                    data.get("phone"),
                    data.get("organization", "State University Campus"),
                    data.get("student_id"),
                    data.get("avatar_url"),
                    data.get("role", "user"),
                    now,
                    now,
                ),
            )
            if data.get("role") in ("admin", "moderator"):
                conn.execute(
                    "INSERT OR IGNORE INTO admin_roles (id, user_id, role_name, created_at) VALUES (?, ?, ?, ?)",
                    (str(uuid.uuid4()), profile_id, data["role"], now),
                )
        return self.get_profile_by_id(profile_id)  # type: ignore[return-value]

    def update_profile(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        allowed = {"full_name", "phone", "organization", "student_id", "avatar_url", "password_hash", "reset_token", "role"}
        fields = {k: v for k, v in updates.items() if k in allowed}
        if not fields:
            return self.get_profile_by_id(user_id)
        fields["updated_at"] = utcnow_iso()
        assignments = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [user_id]
        with self._lock, self._connect() as conn:
            conn.execute(f"UPDATE profiles SET {assignments} WHERE id = ?", values)
            if "role" in fields:
                conn.execute("DELETE FROM admin_roles WHERE user_id = ?", (user_id,))
                if fields["role"] in ("admin", "moderator"):
                    conn.execute(
                        "INSERT INTO admin_roles (id, user_id, role_name, created_at) VALUES (?, ?, ?, ?)",
                        (str(uuid.uuid4()), user_id, fields["role"], utcnow_iso()),
                    )
        return self.get_profile_by_id(user_id)

    def list_profiles(self) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM profiles ORDER BY created_at DESC").fetchall()
            return [_serialize_row(r) for r in rows if r]  # type: ignore[misc]

    def is_admin(self, user_id: str) -> bool:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT 1 FROM admin_roles WHERE user_id = ? LIMIT 1", (user_id,)).fetchone()
            return row is not None

    # ------------------------------------------------------------------
    # Lost & Found Items
    # ------------------------------------------------------------------
    def create_lost_item(self, data: dict[str, Any]) -> dict[str, Any]:
        item_id = data.get("id") or str(uuid.uuid4())
        now = data.get("created_at") or utcnow_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO lost_items (
                    id, user_id, title, category, description, color, brand,
                    distinctive_features_public, private_verification_details,
                    last_seen_date, last_seen_time, last_seen_location, campus_zone,
                    latitude, longitude, additional_info, ai_extracted_features,
                    status, is_demo, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    data["user_id"],
                    data["title"],
                    data["category"],
                    data["description"],
                    data["color"],
                    data.get("brand"),
                    data.get("distinctive_features_public"),
                    data.get("private_verification_details"),
                    data["last_seen_date"],
                    data.get("last_seen_time"),
                    data["last_seen_location"],
                    data.get("campus_zone"),
                    data.get("latitude"),
                    data.get("longitude"),
                    data.get("additional_info"),
                    json.dumps(data.get("ai_extracted_features", {})),
                    data.get("status", "open"),
                    1 if data.get("is_demo") else 0,
                    now,
                    now,
                ),
            )
        return self.get_lost_item(item_id)  # type: ignore[return-value]

    def create_found_item(self, data: dict[str, Any]) -> dict[str, Any]:
        item_id = data.get("id") or str(uuid.uuid4())
        now = data.get("created_at") or utcnow_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO found_items (
                    id, user_id, title, category, description, color, brand,
                    distinctive_features_public, private_verification_details,
                    found_date, found_time, found_location, campus_zone,
                    latitude, longitude, additional_observations, ai_extracted_features,
                    is_valuable_restricted, status, is_demo, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    data["user_id"],
                    data["title"],
                    data["category"],
                    data["description"],
                    data["color"],
                    data.get("brand"),
                    data.get("distinctive_features_public"),
                    data.get("private_verification_details"),
                    data["found_date"],
                    data.get("found_time"),
                    data["found_location"],
                    data.get("campus_zone"),
                    data.get("latitude"),
                    data.get("longitude"),
                    data.get("additional_observations"),
                    json.dumps(data.get("ai_extracted_features", {})),
                    1 if data.get("is_valuable_restricted") else 0,
                    data.get("status", "open"),
                    1 if data.get("is_demo") else 0,
                    now,
                    now,
                ),
            )
        return self.get_found_item(item_id)  # type: ignore[return-value]

    def get_lost_item(self, item_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM lost_items WHERE id = ?", (item_id,)).fetchone()
            item = _serialize_row(row)
            if item:
                item["images"] = self.get_images_for_item("lost", item_id)
            return item

    def get_found_item(self, item_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM found_items WHERE id = ?", (item_id,)).fetchone()
            item = _serialize_row(row)
            if item:
                item["images"] = self.get_images_for_item("found", item_id)
            return item

    def update_item_status(self, item_type: str, item_id: str, status: str, ai_features: dict[str, Any] | None = None) -> None:
        table = "lost_items" if item_type == "lost" else "found_items"
        with self._lock, self._connect() as conn:
            if ai_features is not None:
                conn.execute(
                    f"UPDATE {table} SET status = ?, ai_extracted_features = ?, updated_at = ? WHERE id = ?",
                    (status, json.dumps(ai_features), utcnow_iso(), item_id),
                )
            else:
                conn.execute(
                    f"UPDATE {table} SET status = ?, updated_at = ? WHERE id = ?",
                    (status, utcnow_iso(), item_id),
                )

    def update_item_ai_features(self, item_type: str, item_id: str, ai_features: dict[str, Any]) -> None:
        table = "lost_items" if item_type == "lost" else "found_items"
        with self._lock, self._connect() as conn:
            conn.execute(
                f"UPDATE {table} SET ai_extracted_features = ?, updated_at = ? WHERE id = ?",
                (json.dumps(ai_features), utcnow_iso(), item_id),
            )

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
        clauses: list[str] = []
        params: list[Any] = []

        if not include_removed:
            clauses.append("t.status != 'removed'")
        if user_id:
            clauses.append("t.user_id = ?")
            params.append(user_id)
        if category and category != "All":
            clauses.append("t.category = ?")
            params.append(category)
        if color and color != "All":
            clauses.append("LOWER(t.color) LIKE ?")
            params.append(f"%{color.lower()}%")
        if location and location != "All":
            clauses.append(f"(LOWER(t.{loc_col}) LIKE ? OR LOWER(COALESCE(t.campus_zone, '')) LIKE ?)")
            params.extend([f"%{location.lower()}%", f"%{location.lower()}%"])
        if date_from:
            clauses.append(f"t.{date_col} >= ?")
            params.append(date_from)
        if search:
            q = f"%{search.lower()}%"
            clauses.append(
                "(LOWER(t.title) LIKE ? OR LOWER(t.description) LIKE ? OR LOWER(COALESCE(t.brand, '')) LIKE ? OR LOWER(t.color) LIKE ?)"
            )
            params.extend([q, q, q, q])

        where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        offset = max(0, (page - 1) * limit)

        with self._lock, self._connect() as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM {table} t {where_sql}", params).fetchone()[0]
            if sort == "match_score":
                match_fk = "lost_item_id" if item_type == "lost" else "found_item_id"
                rows = conn.execute(
                    f"""
                    SELECT t.*, COALESCE(MAX(m.overall_score), 0) AS top_match_score
                    FROM {table} t
                    LEFT JOIN item_matches m ON m.{match_fk} = t.id
                    {where_sql}
                    GROUP BY t.id
                    ORDER BY top_match_score DESC, t.created_at DESC
                    LIMIT ? OFFSET ?
                    """,
                    params + [limit, offset],
                ).fetchall()
            else:
                rows = conn.execute(
                    f"SELECT t.* FROM {table} t {where_sql} ORDER BY t.created_at DESC LIMIT ? OFFSET ?",
                    params + [limit, offset],
                ).fetchall()

            items = []
            for r in rows:
                d = _serialize_row(r)
                if d:
                    d["images"] = self.get_images_for_item(item_type, d["id"])
                    d["item_type"] = item_type
                    items.append(d)

        return {"items": items, "total": total, "page": page, "limit": limit}

    # ------------------------------------------------------------------
    # Images
    # ------------------------------------------------------------------
    def create_item_image(self, data: dict[str, Any]) -> dict[str, Any]:
        image_id = data.get("id") or str(uuid.uuid4())
        now = utcnow_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO item_images (id, item_type, item_id, storage_path, public_url, mime_type, file_size, ai_vision_analysis, uploaded_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    image_id,
                    data["item_type"],
                    data["item_id"],
                    data["storage_path"],
                    data["public_url"],
                    data["mime_type"],
                    data["file_size"],
                    json.dumps(data.get("ai_vision_analysis", {})),
                    data["uploaded_by"],
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM item_images WHERE id = ?", (image_id,)).fetchone()
            return _serialize_row(row)  # type: ignore[return-value]

    def get_images_for_item(self, item_type: str, item_id: str) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM item_images WHERE item_type = ? AND item_id = ? ORDER BY created_at ASC",
                (item_type, item_id),
            ).fetchall()
            return [_serialize_row(r) for r in rows if r]  # type: ignore[misc]

    def get_image_by_id(self, image_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM item_images WHERE id = ?", (image_id,)).fetchone()
            return _serialize_row(row)

    def delete_image(self, image_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM item_images WHERE id = ?", (image_id,))

    # ------------------------------------------------------------------
    # Matches
    # ------------------------------------------------------------------
    def upsert_match(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utcnow_iso()
        with self._lock, self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM item_matches WHERE lost_item_id = ? AND found_item_id = ?",
                (data["lost_item_id"], data["found_item_id"]),
            ).fetchone()
            if existing:
                match_id = existing["id"]
                conn.execute(
                    """
                    UPDATE item_matches SET
                        visual_score = ?, description_score = ?, category_color_score = ?,
                        location_score = ?, time_score = ?, overall_score = ?,
                        confidence_level = ?, matching_reasons = ?, conflicting_info = ?,
                        recommendation = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        data["visual_score"],
                        data["description_score"],
                        data["category_color_score"],
                        data["location_score"],
                        data["time_score"],
                        data["overall_score"],
                        data["confidence_level"],
                        json.dumps(data.get("matching_reasons", [])),
                        json.dumps(data.get("conflicting_info", [])),
                        data["recommendation"],
                        now,
                        match_id,
                    ),
                )
            else:
                match_id = data.get("id") or str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO item_matches (
                        id, lost_item_id, found_item_id, visual_score, description_score,
                        category_color_score, location_score, time_score, overall_score,
                        confidence_level, matching_reasons, conflicting_info, recommendation,
                        status, is_demo, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        match_id,
                        data["lost_item_id"],
                        data["found_item_id"],
                        data["visual_score"],
                        data["description_score"],
                        data["category_color_score"],
                        data["location_score"],
                        data["time_score"],
                        data["overall_score"],
                        data["confidence_level"],
                        json.dumps(data.get("matching_reasons", [])),
                        json.dumps(data.get("conflicting_info", [])),
                        data["recommendation"],
                        data.get("status", "pending"),
                        1 if data.get("is_demo") else 0,
                        now,
                        now,
                    ),
                )
        return self.get_match(match_id)  # type: ignore[return-value]

    def get_match(self, match_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM item_matches WHERE id = ?", (match_id,)).fetchone()
            return _serialize_row(row)

    def update_match_status(self, match_id: str, status: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE item_matches SET status = ?, updated_at = ? WHERE id = ?",
                (status, utcnow_iso(), match_id),
            )
        return self.get_match(match_id)

    def list_matches(self, user_id: str | None = None, is_admin: bool = False) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if is_admin or user_id is None:
                rows = conn.execute("SELECT * FROM item_matches ORDER BY overall_score DESC, created_at DESC").fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT m.* FROM item_matches m
                    JOIN lost_items li ON li.id = m.lost_item_id
                    JOIN found_items fi ON fi.id = m.found_item_id
                    WHERE li.user_id = ? OR fi.user_id = ? OR m.is_demo = 1
                    ORDER BY m.overall_score DESC, m.created_at DESC
                    """,
                    (user_id, user_id),
                ).fetchall()
            return [_serialize_row(r) for r in rows if r]  # type: ignore[misc]

    # ------------------------------------------------------------------
    # Verification
    # ------------------------------------------------------------------
    def create_verification_questions(self, data: dict[str, Any]) -> dict[str, Any]:
        q_id = data.get("id") or str(uuid.uuid4())
        now = utcnow_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO verification_questions (
                    id, match_id, claimant_id, questions, expected_answer_criteria,
                    generated_by_agent, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    q_id,
                    data["match_id"],
                    data["claimant_id"],
                    json.dumps(data.get("questions", [])),
                    json.dumps(data.get("expected_answer_criteria", [])),
                    data.get("generated_by_agent", "OwnershipVerificationAgent"),
                    data.get("status", "awaiting_answers"),
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM verification_questions WHERE id = ?", (q_id,)).fetchone()
            return _serialize_row(row)  # type: ignore[return-value]

    def get_verification_questions_for_match(self, match_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM verification_questions WHERE match_id = ? ORDER BY created_at DESC LIMIT 1",
                (match_id,),
            ).fetchone()
            return _serialize_row(row)

    def update_verification_questions_status(self, q_id: str, status: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE verification_questions SET status = ? WHERE id = ?", (status, q_id))

    def create_verification_response(self, data: dict[str, Any]) -> dict[str, Any]:
        r_id = data.get("id") or str(uuid.uuid4())
        now = utcnow_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO verification_responses (
                    id, question_id, match_id, claimant_id, answers,
                    ai_evaluation_score, ai_evaluation_notes, suspicious_flags,
                    reviewer_decision, reviewed_by, reviewed_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r_id,
                    data["question_id"],
                    data["match_id"],
                    data["claimant_id"],
                    json.dumps(data.get("answers", [])),
                    data.get("ai_evaluation_score", 0),
                    data.get("ai_evaluation_notes"),
                    json.dumps(data.get("suspicious_flags", [])),
                    data.get("reviewer_decision", "pending"),
                    data.get("reviewed_by"),
                    data.get("reviewed_at"),
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM verification_responses WHERE id = ?", (r_id,)).fetchone()
            return _serialize_row(row)  # type: ignore[return-value]

    def get_verification_response(self, response_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM verification_responses WHERE id = ?", (response_id,)).fetchone()
            return _serialize_row(row)

    def get_verification_response_for_match(self, match_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM verification_responses WHERE match_id = ? ORDER BY created_at DESC LIMIT 1",
                (match_id,),
            ).fetchone()
            return _serialize_row(row)

    def list_verification_responses(self, decision: str | None = None) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if decision:
                rows = conn.execute(
                    "SELECT * FROM verification_responses WHERE reviewer_decision = ? ORDER BY created_at DESC",
                    (decision,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM verification_responses ORDER BY created_at DESC").fetchall()
            return [_serialize_row(r) for r in rows if r]  # type: ignore[misc]

    def update_verification_decision(self, response_id: str, decision: str, reviewer_id: str) -> dict[str, Any] | None:
        now = utcnow_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE verification_responses SET reviewer_decision = ?, reviewed_by = ?, reviewed_at = ? WHERE id = ?",
                (decision, reviewer_id, now, response_id),
            )
        return self.get_verification_response(response_id)

    # ------------------------------------------------------------------
    # Recovery
    # ------------------------------------------------------------------
    def upsert_recovery_request(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utcnow_iso()
        with self._lock, self._connect() as conn:
            existing = conn.execute("SELECT * FROM recovery_requests WHERE match_id = ?", (data["match_id"],)).fetchone()
            if existing:
                rec_id = existing["id"]
                conn.execute(
                    """
                    UPDATE recovery_requests SET
                        status = COALESCE(?, status),
                        handover_location_private = COALESCE(?, handover_location_private),
                        handover_scheduled_at = COALESCE(?, handover_scheduled_at),
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        data.get("status"),
                        data.get("handover_location_private"),
                        data.get("handover_scheduled_at"),
                        now,
                        rec_id,
                    ),
                )
            else:
                rec_id = data.get("id") or str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO recovery_requests (
                        id, match_id, lost_owner_id, finder_id, status,
                        handover_location_private, handover_scheduled_at,
                        owner_confirmed, finder_confirmed, dispute_reason,
                        admin_resolution_notes, resolved_by, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rec_id,
                        data["match_id"],
                        data["lost_owner_id"],
                        data["finder_id"],
                        data.get("status", "Match Found"),
                        data.get("handover_location_private"),
                        data.get("handover_scheduled_at"),
                        1 if data.get("owner_confirmed") else 0,
                        1 if data.get("finder_confirmed") else 0,
                        data.get("dispute_reason"),
                        data.get("admin_resolution_notes"),
                        data.get("resolved_by"),
                        now,
                        now,
                    ),
                )
        return self.get_recovery_by_id(rec_id)  # type: ignore[return-value]

    def get_recovery_by_id(self, rec_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM recovery_requests WHERE id = ?", (rec_id,)).fetchone()
            return _serialize_row(row)

    def get_recovery_by_match(self, match_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM recovery_requests WHERE match_id = ?", (match_id,)).fetchone()
            return _serialize_row(row)

    def update_recovery(self, rec_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        allowed = {
            "status", "handover_location_private", "handover_scheduled_at",
            "owner_confirmed", "finder_confirmed", "dispute_reason",
            "admin_resolution_notes", "resolved_by",
        }
        fields: dict[str, Any] = {}
        for k, v in updates.items():
            if k in allowed:
                fields[k] = (1 if v else 0) if k in ("owner_confirmed", "finder_confirmed") else v
        if not fields:
            return self.get_recovery_by_id(rec_id)
        fields["updated_at"] = utcnow_iso()
        assignments = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [rec_id]
        with self._lock, self._connect() as conn:
            conn.execute(f"UPDATE recovery_requests SET {assignments} WHERE id = ?", values)
        return self.get_recovery_by_id(rec_id)

    def list_recoveries(self, user_id: str | None = None, is_admin: bool = False) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if is_admin or user_id is None:
                rows = conn.execute("SELECT * FROM recovery_requests ORDER BY updated_at DESC").fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT r.* FROM recovery_requests r
                    JOIN item_matches m ON m.id = r.match_id
                    WHERE r.lost_owner_id = ? OR r.finder_id = ? OR m.is_demo = 1
                    ORDER BY r.updated_at DESC
                    """,
                    (user_id, user_id),
                ).fetchall()
            return [_serialize_row(r) for r in rows if r]  # type: ignore[misc]

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------
    def create_notification(self, data: dict[str, Any]) -> dict[str, Any] | None:
        dedup_key = data.get("dedup_key")
        with self._lock, self._connect() as conn:
            if dedup_key:
                existing = conn.execute("SELECT * FROM notifications WHERE dedup_key = ?", (dedup_key,)).fetchone()
                if existing:
                    return None  # Deduplicated!
            notif_id = data.get("id") or str(uuid.uuid4())
            now = utcnow_iso()
            conn.execute(
                """
                INSERT INTO notifications (id, user_id, match_id, event_type, title, message, channel, is_read, dedup_key, metadata, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    notif_id,
                    data["user_id"],
                    data.get("match_id"),
                    data["event_type"],
                    data["title"],
                    data["message"],
                    data.get("channel", "in_app"),
                    1 if data.get("is_read") else 0,
                    dedup_key,
                    json.dumps(data.get("metadata", {})),
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM notifications WHERE id = ?", (notif_id,)).fetchone()
            return _serialize_row(row)

    def list_notifications(self, user_id: str, unread_only: bool = False) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if unread_only:
                rows = conn.execute(
                    "SELECT * FROM notifications WHERE user_id = ? AND is_read = 0 ORDER BY created_at DESC",
                    (user_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC",
                    (user_id,),
                ).fetchall()
            return [_serialize_row(r) for r in rows if r]  # type: ignore[misc]

    def mark_notification_read(self, notif_id: str, user_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
                (notif_id, user_id),
            )
            row = conn.execute("SELECT * FROM notifications WHERE id = ? AND user_id = ?", (notif_id, user_id)).fetchone()
            return _serialize_row(row)

    def mark_all_notifications_read(self, user_id: str) -> int:
        with self._lock, self._connect() as conn:
            cur = conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0", (user_id,))
            return cur.rowcount

    # ------------------------------------------------------------------
    # Agent Activity & Audit Logs
    # ------------------------------------------------------------------
    def log_agent_activity(self, data: dict[str, Any]) -> dict[str, Any]:
        log_id = data.get("id") or str(uuid.uuid4())
        now = data.get("created_at") or utcnow_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO agent_activity_logs (
                    id, run_id, trigger_item_type, trigger_item_id, agent_name, agent_role,
                    step_order, status, input_payload, output_payload, duration_ms,
                    needs_human_approval, is_demo, error_message, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    log_id,
                    data["run_id"],
                    data.get("trigger_item_type"),
                    data.get("trigger_item_id"),
                    data["agent_name"],
                    data["agent_role"],
                    data.get("step_order", 1),
                    data["status"],
                    json.dumps(data.get("input_payload", {})),
                    json.dumps(data.get("output_payload", {})),
                    data.get("duration_ms", 0),
                    1 if data.get("needs_human_approval") else 0,
                    1 if data.get("is_demo") else 0,
                    data.get("error_message"),
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM agent_activity_logs WHERE id = ?", (log_id,)).fetchone()
            return _serialize_row(row)  # type: ignore[return-value]

    def list_agent_activity(self, run_id: str | None = None, limit: int = 80) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if run_id:
                rows = conn.execute(
                    "SELECT * FROM agent_activity_logs WHERE run_id = ? ORDER BY step_order ASC, created_at ASC",
                    (run_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM agent_activity_logs ORDER BY created_at DESC, step_order DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [_serialize_row(r) for r in rows if r]  # type: ignore[misc]

    def log_audit(
        self,
        actor_id: str | None,
        action: str,
        target_type: str,
        target_id: str | None = None,
        details: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (id, actor_id, action, target_type, target_id, details, ip_address, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), actor_id, action, target_type, target_id, json.dumps(details or {}), ip_address, utcnow_iso()),
            )

    def list_categories(self, active_only: bool = False) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if active_only:
                rows = conn.execute("SELECT * FROM categories WHERE is_active = 1 ORDER BY name ASC").fetchall()
            else:
                rows = conn.execute("SELECT * FROM categories ORDER BY name ASC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["is_active"] = bool(d["is_active"])
                out.append(d)
            return out

    def create_category(self, name: str) -> dict[str, Any]:
        cat_id = str(uuid.uuid4())
        now = utcnow_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO categories (id, name, is_active, created_at) VALUES (?, ?, 1, ?)",
                (cat_id, name.strip(), now),
            )
            row = conn.execute("SELECT * FROM categories WHERE id = ?", (cat_id,)).fetchone()
            d = dict(row)
            d["is_active"] = bool(d["is_active"])
            return d

    def update_category(self, cat_id: str, is_active: bool) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE categories SET is_active = ? WHERE id = ?", (1 if is_active else 0, cat_id))
            row = conn.execute("SELECT * FROM categories WHERE id = ?", (cat_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["is_active"] = bool(d["is_active"])
            return d

    def upload_to_supabase_storage(self, object_path: str, data: bytes, mime_type: str) -> str | None:
        if not self._supabase_client:
            return None
        settings = get_settings()
        try:
            bucket = settings.supabase_storage_bucket
            self._supabase_client.storage.from_(bucket).upload(
                object_path, data, {"content-type": mime_type, "upsert": "true"}
            )
            return self._supabase_client.storage.from_(bucket).get_public_url(object_path)
        except Exception:
            return None

    def delete_from_supabase_storage(self, object_path: str) -> None:
        if not self._supabase_client:
            return
        settings = get_settings()
        try:
            self._supabase_client.storage.from_(settings.supabase_storage_bucket).remove([object_path])
        except Exception:
            pass

    def list_audit_logs(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
            return [_serialize_row(r) for r in rows if r]  # type: ignore[misc]

    def get_dashboard_stats(self, user_id: str | None = None) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            total_lost = conn.execute("SELECT COUNT(*) FROM lost_items WHERE status != 'removed'").fetchone()[0]
            total_found = conn.execute("SELECT COUNT(*) FROM found_items WHERE status != 'removed'").fetchone()[0]
            total_matches = conn.execute("SELECT COUNT(*) FROM item_matches WHERE status != 'rejected'").fetchone()[0]
            recovered = conn.execute(
                "SELECT COUNT(*) FROM recovery_requests WHERE status = 'Successfully Recovered'"
            ).fetchone()[0]
            pending_verification = conn.execute(
                "SELECT COUNT(*) FROM recovery_requests WHERE status IN ('Awaiting Verification', 'Verification In Progress')"
            ).fetchone()[0]
            disputed = conn.execute(
                "SELECT COUNT(*) FROM recovery_requests WHERE status = 'Disputed'"
            ).fetchone()[0]
            total_users = conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]

            my_lost = 0
            my_found = 0
            if user_id:
                my_lost = conn.execute("SELECT COUNT(*) FROM lost_items WHERE user_id = ? AND status != 'removed'", (user_id,)).fetchone()[0]
                my_found = conn.execute("SELECT COUNT(*) FROM found_items WHERE user_id = ? AND status != 'removed'", (user_id,)).fetchone()[0]

            category_rows = conn.execute(
                """
                SELECT category, COUNT(*) as count FROM (
                    SELECT category FROM lost_items WHERE status != 'removed'
                    UNION ALL
                    SELECT category FROM found_items WHERE status != 'removed'
                ) GROUP BY category ORDER BY count DESC
                """
            ).fetchall()

            return {
                "total_lost": total_lost,
                "total_found": total_found,
                "potential_matches": total_matches,
                "recovered_items": recovered,
                "pending_verification": pending_verification,
                "disputed_claims": disputed,
                "total_users": total_users,
                "my_lost": my_lost,
                "my_found": my_found,
                "category_breakdown": [{"category": r["category"], "count": r["count"]} for r in category_rows],
            }


_repo_instance: Any = None


def get_repository() -> Any:
    global _repo_instance
    if _repo_instance is None:
        settings = get_settings()
        if settings.is_supabase_configured and settings.app_mode != "local":
            from app.database.supabase_repository import SupabaseRepository

            _repo_instance = SupabaseRepository(
                url=settings.supabase_url,
                service_role_key=settings.supabase_service_role_key,
                anon_key=settings.supabase_anon_key,
            )
        else:
            _repo_instance = DatabaseRepository()
    return _repo_instance
