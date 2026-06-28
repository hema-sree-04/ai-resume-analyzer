"""
gemini_service.py

Wraps all interaction with Google's Gemini API. Responsible for building
the analysis prompt, calling the model, and parsing its JSON response
into a plain dict that matches the AnalysisResult schema shape.

This module deliberately does NOT compute the final ATS score itself --
that responsibility belongs to ats_engine.py. Gemini is used for the
qualitative/judgement parts of the analysis (summary, strengths,
weaknesses, suggestions, grammar, rewrite) plus its own opinion on the
quantitative scores, which downstream code blends with the local engine.
"""

from __future__ import annotations

import logging

import google.generativeai as genai

from config import settings
from utils import extract_json_from_text

logger = logging.getLogger(__name__)

_configured = False


class GeminiServiceError(Exception):
    """Raised when the Gemini API call fails or returns unparseable output."""


def _ensure_configured() -> None:
    """Lazily configure the genai SDK with the API key on first use."""
    global _configured
    if not _configured:
        if not settings.GEMINI_API_KEY:
            raise GeminiServiceError(
                "GEMINI_API_KEY is not set. Add it to your .env file."
            )
        genai.configure(api_key=settings.GEMINI_API_KEY)
        _configured = True


# Required keys in Gemini's JSON response -- used to validate before
# returning to the caller, so malformed output fails fast and loudly
# rather than silently propagating missing fields to the frontend.
_REQUIRED_KEYS = (
    "ats_score", "keyword_match", "experience_score", "education_score",
    "matched_skills", "missing_skills", "summary", "strengths",
    "weaknesses", "suggestions", "grammar", "resume_rewrite",
)


def _build_prompt(resume_text: str, job_description: str, job_title: str | None) -> str:
    """Construct the instruction prompt sent to Gemini."""
    title_line = f"Target Job Title: {job_title}\n" if job_title else ""

    return f"""You are an expert ATS (Applicant Tracking System) and professional resume
reviewer with deep hiring experience across the tech industry.

Analyze the RESUME below against the JOB DESCRIPTION and return your analysis
as a SINGLE valid JSON object and NOTHING else -- no markdown fences, no
commentary, no preamble.

The JSON object MUST have exactly this structure and types:
{{
  "ats_score": <int 0-100, your overall ATS compatibility score>,
  "keyword_match": <int 0-100, percentage of JD keywords present in resume>,
  "experience_score": <int 0-100, how well experience matches the JD>,
  "education_score": <int 0-100, how well education matches the JD>,
  "matched_skills": [<list of skill strings found in both resume and JD>],
  "missing_skills": [<list of skill strings required by JD but absent from resume>],
  "summary": "<2-4 sentence professional summary of the candidate>",
  "strengths": [<list of specific strength strings>],
  "weaknesses": [<list of specific weakness strings>],
  "suggestions": [<list of concrete, actionable improvement suggestions>],
  "grammar": [<list of specific grammar/clarity issues found, empty list if none>],
  "resume_rewrite": "<a rewritten version of the resume's summary/objective section, optimized for this JD, 3-5 sentences>"
}}

Rules:
- Be specific and concrete -- reference actual content from the resume and JD.
- Skills should be concise strings (e.g. "React", "AWS", "Project Management").
- All scores must be realistic and well-calibrated, not always high.
- Return ONLY the JSON object.

{title_line}
JOB DESCRIPTION:
\"\"\"
{job_description}
\"\"\"

RESUME:
\"\"\"
{resume_text}
\"\"\"
"""


def analyze_with_gemini(
    resume_text: str,
    job_description: str,
    job_title: str | None = None,
) -> dict:
    """
    Send the resume + job description to Gemini and return the parsed
    analysis as a dict matching the AnalysisResult schema fields.

    Raises:
        GeminiServiceError: if the API call fails or the response cannot
            be parsed/validated.
    """
    _ensure_configured()

    model = genai.GenerativeModel(settings.GEMINI_MODEL)
    prompt = _build_prompt(resume_text, job_description, job_title)

    try:
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": 0.4,
                "max_output_tokens": 2048,
            },
        )
        raw_text = response.text
    except Exception as exc:  # noqa: BLE001
        logger.exception("Gemini API call failed")
        raise GeminiServiceError(f"Gemini API call failed: {exc}") from exc

    try:
        data = extract_json_from_text(raw_text)
    except ValueError as exc:
        logger.error("Failed to parse Gemini response: %s\nRaw: %s", exc, raw_text)
        raise GeminiServiceError(f"Could not parse Gemini response as JSON: {exc}") from exc

    missing = [key for key in _REQUIRED_KEYS if key not in data]
    if missing:
        raise GeminiServiceError(
            f"Gemini response is missing required fields: {missing}"
        )

    return data
