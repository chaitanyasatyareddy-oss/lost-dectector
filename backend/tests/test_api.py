"""End-to-end API & Multi-Agent integration tests for The Lost & Found Detective."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.database.repository import DatabaseRepository
from app.database.seed_data import seed_demo_data
from main import create_app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_detective.db"
    fresh_repo = DatabaseRepository(db_path=db_file)
    seed_demo_data(fresh_repo)

    import app.database.repository as repo_mod
    monkeypatch.setattr(repo_mod, "_repo_instance", fresh_repo)

    fastapi_app = create_app()
    fastapi_app.dependency_overrides[repo_mod.get_repository] = lambda: fresh_repo
    with TestClient(fastapi_app) as test_client:
        yield test_client


def _make_png_bytes(color: tuple[int, int, int] = (20, 20, 25)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (120, 90), color).save(buf, format="PNG")
    return buf.getvalue()


def test_health_and_demo_seed(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    lost = client.get("/api/items/lost?limit=20").json()
    found = client.get("/api/items/found?limit=20").json()
    assert lost["total"] == 10
    assert found["total"] == 10
    # Privacy check: private_verification_details & user_id must not leak publicly
    for item in lost["items"] + found["items"]:
        assert "private_verification_details" not in item
        assert "user_id" not in item


def test_auth_register_login_and_password_reset(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Detective",
            "email": "detective.test@campus.edu",
            "password": "StrongPassword123!",
            "organization": "State University",
            "student_id": "STU-9001",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "user"

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "detective.test@campus.edu"

    forgot = client.post("/api/auth/forgot-password", json={"email": "detective.test@campus.edu"})
    assert forgot.status_code == 200
    reset_code = forgot.json()["demo_reset_token"]

    reset = client.post(
        "/api/auth/reset-password",
        json={"email": "detective.test@campus.edu", "reset_token": reset_code, "new_password": "NewPassword123!"},
    )
    assert reset.status_code == 200

    login = client.post(
        "/api/auth/login",
        json={"email": "detective.test@campus.edu", "password": "NewPassword123!"},
    )
    assert login.status_code == 200


def test_full_lost_found_multiagent_verification_recovery_flow(client: TestClient):
    owner_login = client.post("/api/auth/demo-login?role=student").json()
    finder_login = client.post("/api/auth/demo-login?role=finder").json()
    admin_login = client.post("/api/auth/demo-login?role=admin").json()

    owner_headers = {"Authorization": f"Bearer {owner_login['access_token']}"}
    finder_headers = {"Authorization": f"Bearer {finder_login['access_token']}"}
    admin_headers = {"Authorization": f"Bearer {admin_login['access_token']}"}

    # 1. Owner submits a lost Sony headphones report
    lost_resp = client.post(
        "/api/items/lost",
        headers=owner_headers,
        json={
            "title": "Sony WH-1000XM5 Headphones",
            "category": "Earphones",
            "description": "Matte midnight blue Sony over-ear wireless headphones in gray zip case.",
            "color": "Navy Blue",
            "brand": "Sony",
            "distinctive_features_public": "Small silver zipper pull on case.",
            "private_verification_details": "Sticker with initials AR inside the right earcup and 3.5mm braided cable inside pouch.",
            "last_seen_date": "2026-12-08",
            "last_seen_time": "14:00",
            "last_seen_location": "Science Building Room 302",
            "campus_zone": "Science Building",
        },
    )
    assert lost_resp.status_code == 201
    lost_id = lost_resp.json()["item"]["id"]

    # 2. Upload image for lost item
    up_lost = client.post(
        f"/api/items/lost/{lost_id}/images",
        headers=owner_headers,
        files={"file": ("headphones.png", _make_png_bytes((20, 40, 95)), "image/png")},
    )
    assert up_lost.status_code == 201
    assert up_lost.json()["vision_analysis"]["detected_category"] == "Earphones"

    # 3. Finder submits matching found headphones
    found_resp = client.post(
        "/api/items/found",
        headers=finder_headers,
        json={
            "title": "Midnight Blue Sony Headphones in Case",
            "category": "Earphones",
            "description": "Found Sony WH-1000XM5 matte blue wireless headphones in gray case.",
            "color": "Navy Blue",
            "brand": "Sony",
            "distinctive_features_public": "Silver zipper pull on hard shell case.",
            "private_verification_details": "Right earcup has sticker AR and braided aux cable in mesh pouch.",
            "found_date": "2026-12-08",
            "found_time": "15:10",
            "found_location": "Science Building Study Lounge",
            "campus_zone": "Science Building",
        },
    )
    assert found_resp.status_code == 201
    orchestration = found_resp.json()["orchestration"]
    assert orchestration is not None
    assert len(orchestration["matches"]) >= 1
    top_match = orchestration["matches"][0]
    assert top_match["lost_item_id"] == lost_id
    assert top_match["overall_score"] >= 70

    # 4. Non-admin cannot access admin dashboard
    forbidden = client.get("/api/admin/dashboard", headers=owner_headers)
    assert forbidden.status_code == 403

    # 5. Start / retrieve verification questions (must NEVER leak expected_answer_criteria)
    verif_state = client.get(f"/api/verification/{top_match['id']}", headers=owner_headers)
    assert verif_state.status_code == 200
    v_rec = verif_state.json()["verification"]
    assert v_rec is not None
    assert "expected_answer_criteria" not in v_rec
    assert len(v_rec["questions"]) == 3

    # 6. Claimant submits verification answers
    submit_v = client.post(
        "/api/verification/answer",
        headers=owner_headers,
        json={
            "question_record_id": v_rec["id"],
            "match_id": top_match["id"],
            "answers": [
                {"question_id": q["id"], "answer": "Sticker AR inside right earcup and braided 3.5mm cable in pouch."}
                for q in v_rec["questions"]
            ],
        },
    )
    assert submit_v.status_code == 200
    vr_id = submit_v.json()["response"]["id"]

    # 7. Admin approves verification
    approve = client.post(
        f"/api/admin/verifications/{vr_id}/decision",
        headers=admin_headers,
        json={"decision": "approved", "notes": "Verified sticker AR and braided cable."},
    )
    assert approve.status_code == 200

    # 8. Schedule handover & confirm by both parties
    recoveries = client.get("/api/recovery", headers=owner_headers).json()["recoveries"]
    target_rec = next(r for r in recoveries if r["match_id"] == top_match["id"])

    sched = client.patch(
        f"/api/recovery/{target_rec['id']}/status",
        headers=owner_headers,
        json={"handover_scheduled_at": "2026-12-10T14:00:00Z"},
    )
    assert sched.status_code == 200
    assert sched.json()["recovery"]["status"] == "Handover Scheduled"

    c1 = client.patch(
        f"/api/recovery/{target_rec['id']}/status",
        headers=owner_headers,
        json={"confirm_handover": True},
    )
    assert c1.status_code == 200
    assert c1.json()["recovery"]["status"] == "Handover Scheduled"

    c2 = client.patch(
        f"/api/recovery/{target_rec['id']}/status",
        headers=finder_headers,
        json={"confirm_handover": True},
    )
    assert c2.status_code == 200
    assert c2.json()["recovery"]["status"] == "Successfully Recovered"


def test_demo_black_wallet_scenario(client: TestClient):
    resp = client.post("/api/agents/demo-scenario")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_demo"] is True
    assert len(data["matches"]) >= 1
    assert len(data["timeline"]) >= 4
