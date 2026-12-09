"""Pydantic request and response schemas for The Lost & Found Detective."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field

ItemCategory = Literal[
    "Wallet", "Student ID", "Phone", "Laptop", "Keys", "Earphones",
    "Watch", "Bag", "Book", "Water Bottle", "Glasses", "Other"
]

RecoveryStatus = Literal[
    "Match Found",
    "Awaiting Verification",
    "Verification In Progress",
    "Verification Approved",
    "Handover Scheduled",
    "Successfully Recovered",
    "Rejected",
    "Disputed",
]


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=30)
    organization: str = Field(default="State University Campus", min_length=2, max_length=120)
    student_id: str | None = Field(default=None, max_length=60)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    reset_token: str = Field(..., min_length=4, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)
    organization: str | None = Field(default=None, min_length=2, max_length=120)
    student_id: str | None = Field(default=None, max_length=60)


class LostItemCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    category: str = Field(..., min_length=2, max_length=60)
    description: str = Field(..., min_length=10, max_length=2000)
    color: str = Field(..., min_length=2, max_length=60)
    brand: str | None = Field(default=None, max_length=80)
    distinctive_features_public: str | None = Field(default=None, max_length=500)
    private_verification_details: str | None = Field(default=None, max_length=1000)
    last_seen_date: str = Field(..., min_length=8, max_length=20)
    last_seen_time: str | None = Field(default=None, max_length=20)
    last_seen_location: str = Field(..., min_length=2, max_length=200)
    campus_zone: str | None = Field(default=None, max_length=100)
    latitude: float | None = None
    longitude: float | None = None
    additional_info: str | None = Field(default=None, max_length=1000)
    run_ai_pipeline: bool = True


class FoundItemCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    category: str = Field(..., min_length=2, max_length=60)
    description: str = Field(..., min_length=10, max_length=2000)
    color: str = Field(..., min_length=2, max_length=60)
    brand: str | None = Field(default=None, max_length=80)
    distinctive_features_public: str | None = Field(default=None, max_length=500)
    private_verification_details: str | None = Field(default=None, max_length=1000)
    found_date: str = Field(..., min_length=8, max_length=20)
    found_time: str | None = Field(default=None, max_length=20)
    found_location: str = Field(..., min_length=2, max_length=200)
    campus_zone: str | None = Field(default=None, max_length=100)
    latitude: float | None = None
    longitude: float | None = None
    additional_observations: str | None = Field(default=None, max_length=1000)
    is_valuable_restricted: bool = False
    run_ai_pipeline: bool = True


class MatchAnalyzeRequest(BaseModel):
    item_type: Literal["lost", "found"]
    item_id: str


class MatchDecisionRequest(BaseModel):
    action: Literal["reject", "report_incorrect"]
    reason: str | None = Field(default=None, max_length=500)


class VerificationStartRequest(BaseModel):
    match_id: str


class VerificationAnswerItem(BaseModel):
    question_id: str
    answer: str = Field(..., min_length=1, max_length=500)


class VerificationSubmitRequest(BaseModel):
    question_record_id: str
    match_id: str
    answers: list[VerificationAnswerItem]


class AdminVerificationDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected", "disputed"]
    notes: str | None = Field(default=None, max_length=500)


class RecoveryCreateRequest(BaseModel):
    match_id: str
    handover_location_private: str | None = Field(default="Main Campus Security Desk (Student Union Room 104)", max_length=200)
    handover_scheduled_at: str | None = None


class RecoveryStatusUpdateRequest(BaseModel):
    status: RecoveryStatus | None = None
    handover_location_private: str | None = Field(default=None, max_length=200)
    handover_scheduled_at: str | None = None
    confirm_handover: bool = False
    dispute_reason: str | None = Field(default=None, max_length=500)
    admin_resolution_notes: str | None = Field(default=None, max_length=500)


class AIDescriptionHelperRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    category: str = Field(..., min_length=2, max_length=60)
    color: str = Field(..., min_length=2, max_length=60)
    brand: str | None = None
    keywords: str | None = None


class AdminItemActionRequest(BaseModel):
    item_type: Literal["lost", "found"]
    status: Literal["open", "closed", "removed"]
    reason: str | None = Field(default=None, max_length=300)


class AdminRoleUpdateRequest(BaseModel):
    role: Literal["user", "moderator", "admin"]


class AdminCategoryCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=60)


class AdminCategoryToggleRequest(BaseModel):
    is_active: bool


class AdminMatchDecisionRequest(BaseModel):
    status: Literal["verified", "rejected", "pending"]
    notes: str | None = Field(default=None, max_length=500)


class UserItemStatusRequest(BaseModel):
    status: Literal["open", "closed"]
