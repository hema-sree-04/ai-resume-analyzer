"""
utils.py

Small, reusable helper functions shared across services and routers:
- Upload file validation (extension + size).
- Safe/unique filename generation to prevent path traversal or collisions.
- Robust JSON extraction from raw LLM text output.
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from config import settings


def validate_upload_file(file: UploadFile, contents: bytes) -> None:
    """
    Validate an uploaded resume file's extension and size.

    Raises:
        HTTPException(400): if the extension is not allowed.
        HTTPException(413): if the file exceeds MAX_UPLOAD_SIZE_MB.
    """
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported file type '{suffix}'. "
                f"Allowed types: {', '.join(settings.ALLOWED_EXTENSIONS)}"
            ),
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.MAX_UPLOAD_SIZE_MB}MB upload limit.",
        )

    if len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )


def generate_safe_filename(original_filename: str, user_id: int) -> str:
    """
    Build a collision-free, path-traversal-safe filename for storage on
    disk: `{user_id}_{uuid4_hex}{extension}`. The original filename is
    never trusted directly as a path.
    """
    suffix = Path(original_filename).suffix.lower()
    unique_id = uuid.uuid4().hex
    return f"{user_id}_{unique_id}{suffix}"


def extract_json_from_text(raw_text: str) -> dict:
    """
    Extract a JSON object from raw LLM text output.

    LLMs frequently wrap JSON in markdown code fences (```json ... ```)
    or add stray commentary before/after the object. This strips fences
    and greedily extracts the outermost {...} block before parsing, so
    callers don't need to assume a perfectly clean response.

    Raises:
        ValueError: if no valid JSON object can be parsed.
    """
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(json)?", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()

    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if not match:
        raise ValueError("No JSON object found in model output.")

    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Failed to parse JSON from model output: {exc}") from exc


def truncate_text(text: str, max_chars: int = 500) -> str:
    """Return `text` truncated to `max_chars`, appending an ellipsis if cut."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + "..."
