"""
ats_engine.py

A deterministic, rule-based ATS (Applicant Tracking System) scoring
engine. This runs entirely locally -- no AI calls -- so it always
produces a result even if the Gemini API is unavailable, and it acts as
a sanity-check / blend against the LLM's own self-reported scores.

The final ATS score is a weighted combination of:
    - Keyword match           (30%)
    - Skill match              (25%)
    - Experience indicators    (20%)
    - Education indicators     (15%)
    - Action verb usage        (5%)
    - Formatting indicators    (5%)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

STOPWORDS: set[str] = {
    "a", "an", "the", "and", "or", "but", "if", "of", "at", "by", "for",
    "with", "about", "against", "between", "into", "through", "during",
    "to", "from", "in", "on", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "shall", "should", "can", "could", "may", "might", "must", "this",
    "that", "these", "those", "as", "it", "its", "we", "you", "your",
    "our", "their", "i", "he", "she", "they", "them", "his", "her",
    "etc", "such", "via", "per", "using", "use",
}

SKILL_BANK: set[str] = {
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "ruby", "php", "swift", "kotlin", "sql", "html", "css", "r", "scala",
    # Web / Frontend
    "react", "redux", "vue", "angular", "next.js", "tailwindcss", "tailwind",
    "bootstrap", "webpack", "vite",
    # Backend / Frameworks
    "fastapi", "django", "flask", "node.js", "express", "spring", "spring boot",
    ".net", "graphql", "rest api", "rest", "grpc",
    # Data / AI
    "machine learning", "deep learning", "nlp", "tensorflow", "pytorch",
    "scikit-learn", "pandas", "numpy", "data analysis", "data science",
    "computer vision", "llm", "generative ai",
    # Databases
    "postgresql", "mysql", "mongodb", "sqlite", "redis", "elasticsearch",
    "oracle", "dynamodb",
    # Cloud / DevOps
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "jenkins",
    "ci/cd", "linux", "git", "github", "gitlab", "ansible", "nginx",
    # Project / Soft skills
    "agile", "scrum", "jira", "leadership", "communication", "teamwork",
    "problem solving", "project management", "stakeholder management",
    "time management", "critical thinking",
}

STRONG_ACTION_VERBS: set[str] = {
    "achieved", "improved", "designed", "developed", "led", "managed",
    "built", "created", "launched", "implemented", "optimized", "automated",
    "engineered", "architected", "delivered", "increased", "reduced",
    "negotiated", "streamlined", "spearheaded", "mentored", "drove",
    "transformed", "scaled", "executed", "analyzed", "resolved",
}

WEAK_VERBS_TO_AVOID: set[str] = {
    "helped", "worked on", "responsible for", "involved in", "assisted",
    "did", "handled", "participated in", "was part of",
}

EDUCATION_KEYWORDS: set[str] = {
    "bachelor", "master", "phd", "doctorate", "b.sc", "m.sc", "b.tech",
    "m.tech", "mba", "university", "college", "degree", "diploma",
    "graduated", "gpa",
}

SECTION_HEADERS: set[str] = {
    "experience", "work experience", "education", "skills", "projects",
    "certifications", "summary", "objective", "contact",
}


def _tokenize(text: str) -> list[str]:
    """Lowercase and split text into alphanumeric word tokens."""
    return re.findall(r"[a-zA-Z0-9+#.]+", text.lower())


def _meaningful_keywords(text: str) -> set[str]:
    """Tokenize text and strip stopwords / very short tokens."""
    tokens = _tokenize(text)
    return {t for t in tokens if t not in STOPWORDS and len(t) > 2}


def _find_skills(text: str) -> set[str]:
    """Find which skills from SKILL_BANK appear in the given text."""
    lowered = text.lower()
    return {skill for skill in SKILL_BANK if skill in lowered}


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class AtsEngineResult:
    """Structured output of the local ATS engine, prior to AI augmentation."""

    ats_score: int = 0
    keyword_match: int = 0
    experience_score: int = 0
    education_score: int = 0
    matched_skills: list[str] = field(default_factory=list)
    missing_skills: list[str] = field(default_factory=list)
    action_verb_suggestions: list[str] = field(default_factory=list)
    formatting_score: int = 0


# ---------------------------------------------------------------------------
# Scoring sub-functions
# ---------------------------------------------------------------------------

def score_keyword_match(resume_text: str, job_description: str) -> int:
    """
    Percentage of meaningful job-description keywords that also appear
    in the resume text. This is the classic "ATS keyword density" check.
    """
    jd_keywords = _meaningful_keywords(job_description)
    if not jd_keywords:
        return 0
    resume_keywords = _meaningful_keywords(resume_text)
    overlap = jd_keywords & resume_keywords
    return round((len(overlap) / len(jd_keywords)) * 100)


def score_skill_match(resume_text: str, job_description: str) -> tuple[int, list[str], list[str]]:
    """
    Compare known skills mentioned in the job description against skills
    found in the resume. Returns (score, matched_skills, missing_skills).
    """
    jd_skills = _find_skills(job_description)
    if not jd_skills:
        return 0, [], []
    resume_skills = _find_skills(resume_text)
    matched = sorted(jd_skills & resume_skills)
    missing = sorted(jd_skills - resume_skills)
    score = round((len(matched) / len(jd_skills)) * 100)
    return score, matched, missing


def score_experience(resume_text: str) -> int:
    """
    Heuristic experience score based on:
    - Presence of an explicit "X years" / "X+ years" mention.
    - Presence of date ranges (e.g. "2019 - 2022", "Jan 2020 - Present").
    - Presence of an "experience" section header.
    """
    text = resume_text.lower()
    score = 0

    years_match = re.search(r"(\d+)\+?\s*(?:years|yrs)", text)
    if years_match:
        years = int(years_match.group(1))
        score += min(50, years * 8)

    date_ranges = re.findall(
        r"(19|20)\d{2}\s*(?:-|to|–)\s*(?:(19|20)\d{2}|present|current)", text
    )
    score += min(30, len(date_ranges) * 10)

    if "experience" in text:
        score += 20

    return min(100, score)


def score_education(resume_text: str) -> int:
    """Heuristic education score based on presence of degree/institution keywords."""
    text = resume_text.lower()
    hits = sum(1 for kw in EDUCATION_KEYWORDS if kw in text)
    return min(100, hits * 25)


def score_action_verbs(resume_text: str) -> tuple[int, list[str]]:
    """
    Score resume bullet language: rewards strong action verbs, flags
    weak/passive phrasing for the suggestions list.

    Returns (score, suggestions).
    """
    text = resume_text.lower()
    strong_hits = sum(1 for verb in STRONG_ACTION_VERBS if verb in text)
    weak_hits = [phrase for phrase in WEAK_VERBS_TO_AVOID if phrase in text]

    score = min(100, strong_hits * 12)
    suggestions = [
        f"Replace passive phrasing like \"{phrase}\" with a strong action verb "
        f"(e.g. \"led\", \"built\", \"delivered\")."
        for phrase in weak_hits
    ]
    return score, suggestions


def score_formatting(resume_text: str) -> int:
    """
    Heuristic formatting score based on ATS-friendliness signals:
    - Reasonable length (not too short, not excessively long).
    - Presence of standard section headers.
    - Use of bullet points.
    """
    score = 0
    word_count = len(resume_text.split())

    if 200 <= word_count <= 1200:
        score += 40
    elif word_count > 0:
        score += 15

    headers_found = sum(1 for h in SECTION_HEADERS if h in resume_text.lower())
    score += min(40, headers_found * 10)

    bullet_count = resume_text.count("•") + len(re.findall(r"^\s*[-*]\s", resume_text, re.MULTILINE))
    if bullet_count >= 3:
        score += 20

    return min(100, score)


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def run_ats_engine(resume_text: str, job_description: str) -> AtsEngineResult:
    """
    Run the full local ATS pipeline and return a weighted final score.

    Weights: keyword 30%, skills 25%, experience 20%, education 15%,
    action verbs 5%, formatting 5%.
    """
    keyword_score = score_keyword_match(resume_text, job_description)
    skill_score, matched_skills, missing_skills = score_skill_match(resume_text, job_description)
    experience_score = score_experience(resume_text)
    education_score = score_education(resume_text)
    action_score, verb_suggestions = score_action_verbs(resume_text)
    formatting_score = score_formatting(resume_text)

    final_score = round(
        keyword_score * 0.30
        + skill_score * 0.25
        + experience_score * 0.20
        + education_score * 0.15
        + action_score * 0.05
        + formatting_score * 0.05
    )

    return AtsEngineResult(
        ats_score=min(100, final_score),
        keyword_match=keyword_score,
        experience_score=experience_score,
        education_score=education_score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        action_verb_suggestions=verb_suggestions,
        formatting_score=formatting_score,
    )
