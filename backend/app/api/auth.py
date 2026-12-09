"""Authentication & profile endpoints."""

from __future__ import annotations

import secrets
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.database.repository import DatabaseRepository, get_repository
from app.schemas.models import (
    ForgotPasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.utils.security import (
    auth_rate_limiter,
    create_access_token,
    hash_password,
    require_auth_payload,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _safe_profile(profile: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": profile["id"],
        "full_name": profile["full_name"],
        "email": profile["email"],
        "phone": profile.get("phone"),
        "organization": profile.get("organization"),
        "student_id": profile.get("student_id"),
        "avatar_url": profile.get("avatar_url"),
        "role": profile.get("role", "user"),
        "created_at": profile.get("created_at"),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "unknown"
    auth_rate_limiter.check(f"register:{client_ip}")

    if repo.get_profile_by_email(payload.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    profile = repo.create_profile(
        {
            "full_name": payload.full_name.strip(),
            "email": payload.email.lower().strip(),
            "password_hash": hash_password(payload.password),
            "raw_password": payload.password,
            "phone": payload.phone,
            "organization": payload.organization.strip(),
            "student_id": payload.student_id,
            "role": "user",
        }
    )
    token = create_access_token(profile["id"], profile["email"], profile["role"])
    repo.log_audit(profile["id"], "user_registered", "profile", profile["id"], {"email": profile["email"]}, client_ip)
    return {"access_token": token, "token_type": "bearer", "user": _safe_profile(profile)}


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "unknown"
    auth_rate_limiter.check(f"login:{client_ip}")

    if getattr(repo, "uses_supabase", False):
        profile = repo.authenticate_user(payload.email, payload.password)  # type: ignore[attr-defined]
        if not profile:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    else:
        profile = repo.get_profile_by_email(payload.email)
        if not profile or not verify_password(payload.password, profile["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    token = create_access_token(profile["id"], profile["email"], profile["role"])
    repo.log_audit(profile["id"], "user_login", "profile", profile["id"], {}, client_ip)
    return {"access_token": token, "token_type": "bearer", "user": _safe_profile(profile)}


@router.post("/demo-login")
def demo_login(
    role: str = "student",
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    """One-click demo account login for evaluation and hackathon demos."""
    email_map = {
        "student": "student@campus.edu",
        "owner": "student@campus.edu",
        "finder": "finder@campus.edu",
        "admin": "admin@campus.edu",
    }
    target_email = email_map.get(role.lower(), "student@campus.edu")
    profile = repo.get_profile_by_email(target_email)
    if not profile:
        raise HTTPException(status_code=404, detail="Demo account not initialized.")
    token = create_access_token(profile["id"], profile["email"], profile["role"])
    return {"access_token": token, "token_type": "bearer", "user": _safe_profile(profile), "is_demo": True}


@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    profile = repo.get_profile_by_email(payload.email)
    if not profile:
        return {"message": "If an account exists for that email, reset instructions have been prepared."}
    if getattr(repo, "uses_supabase", False):
        repo.send_password_reset_email(payload.email)  # type: ignore[attr-defined]
        return {"message": "Password reset email dispatched via Supabase Auth."}
    reset_token = secrets.token_hex(4).upper()
    repo.update_profile(profile["id"], {"reset_token": reset_token})
    return {
        "message": "Password reset code generated.",
        "demo_reset_token": reset_token,
        "note": "In production, this token is emailed via Supabase Auth / SMTP.",
    }


@router.post("/reset-password")
def reset_password(
    payload: ResetPasswordRequest,
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    profile = repo.get_profile_by_email(payload.email)
    if not profile or not profile.get("reset_token") or profile["reset_token"] != payload.reset_token.strip():
        raise HTTPException(status_code=400, detail="Invalid or expired password reset code.")
    repo.update_profile(
        profile["id"],
        {"password_hash": hash_password(payload.new_password), "reset_token": None},
    )
    repo.log_audit(profile["id"], "password_reset", "profile", profile["id"], {})
    return {"message": "Password updated successfully. You can now sign in."}


@router.get("/me")
def get_me(
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    profile = repo.get_profile_by_id(auth["sub"])
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return {"user": _safe_profile(profile)}


@router.patch("/me")
def update_me(
    payload: ProfileUpdateRequest,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    updates = payload.model_dump(exclude_unset=True)
    updated = repo.update_profile(auth["sub"], updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return {"user": _safe_profile(updated)}
