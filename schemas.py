"""
schemas.py

Pydantic models defining the shape of API request bodies and response
payloads. Kept separate from models.py (the ORM layer) so that internal
database structure is never accidentally leaked to or dictated by the
API contract.
"""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class UserCreate(BaseModel):
    """Payload for POST /register."""

    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    """Payload for POST /login."""

    email: EmailStr
    password: str


class UserOut(BaseModel):
    """Public-facing user representation (never includes the password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    created_at: dt.datetime


class Token(BaseModel):
    """JWT bearer token returned on successful login/registration."""

    access_token: str
    token_type: str = "bearer"
    user: UserOut


class TokenData(BaseModel):
    """Decoded JWT payload used internally for auth dependency checks."""

    user_id: int | None = None


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------

class ResumeOut(BaseModel):
    """Response after a resume file has been uploaded and parsed."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    uploaded_at: dt.datetime
    text_preview: str = Field(description="First ~500 chars of extracted resume text")


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

class AnalysisRequest(BaseModel):
    """Payload for POST /analyze."""

    resume_id: int
    job_title: str | None = None
    job_description: str = Field(min_length=20)


class AnalysisResult(BaseModel):
    """
    Structured analysis output. Mirrors the exact JSON schema the Gemini
    service is instructed to return, merged with the locally-computed ATS
    engine scores. This is the single source of truth for what a "result"
    looks like across gemini_service, ats_engine, and the frontend.
    """

    ats_score: int = Field(ge=0, le=100)
    keyword_match: int = Field(ge=0, le=100)
    experience_score: int = Field(ge=0, le=100)
    education_score: int = Field(ge=0, le=100)
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    summary: str = ""
    strengths: list[str] = []
    weaknesses: list[str] = []
    suggestions: list[str] = []
    grammar: list[str] = []
    action_verb_suggestions: list[str] = []
    resume_rewrite: str = ""


class AnalysisHistoryOut(BaseModel):
    """Response shape for a single saved analysis (GET /history)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int
    job_title: str | None
    ats_score: int
    keyword_match: int
    experience_score: int
    education_score: int
    created_at: dt.datetime
    result_json: AnalysisResult


class ProfileOut(BaseModel):
    """Response shape for GET /profile, including aggregate stats."""

    user: UserOut
    total_analyses: int
    average_ats_score: float
