"""
models.py

SQLAlchemy ORM models defining the database schema:

- User: registered account, holds hashed credentials and profile info.
- Resume: an uploaded resume file (metadata + extracted raw text).
- AnalysisHistory: the result of running a Resume through the AI/ATS
  pipeline against a specific Job Description.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class User(Base):
    """A registered user of the platform."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=lambda: dt.datetime.now(dt.timezone.utc)
    )
    is_active: Mapped[bool] = mapped_column(default=True)

    resumes: Mapped[list["Resume"]] = relationship(
        "Resume", back_populates="owner", cascade="all, delete-orphan"
    )
    analyses: Mapped[list["AnalysisHistory"]] = relationship(
        "AnalysisHistory", back_populates="owner", cascade="all, delete-orphan"
    )


class Resume(Base):
    """An uploaded resume file belonging to a user."""

    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    uploaded_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=lambda: dt.datetime.now(dt.timezone.utc)
    )

    owner: Mapped["User"] = relationship("User", back_populates="resumes")
    analyses: Mapped[list["AnalysisHistory"]] = relationship(
        "AnalysisHistory", back_populates="resume", cascade="all, delete-orphan"
    )


class AnalysisHistory(Base):
    """
    The stored result of analyzing a Resume against a Job Description.

    `result_json` stores the full structured AI + ATS engine output
    (scores, matched/missing skills, suggestions, rewrite, etc.) so the
    full report can be reconstructed later without re-calling the AI.
    """

    __tablename__ = "analysis_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id"), nullable=False)

    job_title: Mapped[str] = mapped_column(String(255), nullable=True)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)

    ats_score: Mapped[int] = mapped_column(Integer, default=0)
    keyword_match: Mapped[int] = mapped_column(Integer, default=0)
    experience_score: Mapped[int] = mapped_column(Integer, default=0)
    education_score: Mapped[int] = mapped_column(Integer, default=0)

    result_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=lambda: dt.datetime.now(dt.timezone.utc)
    )

    owner: Mapped["User"] = relationship("User", back_populates="analyses")
    resume: Mapped["Resume"] = relationship("Resume", back_populates="analyses")
