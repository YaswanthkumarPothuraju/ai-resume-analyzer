"""Deterministic Python ATS-style compatibility scoring engine."""

from dataclasses import dataclass


@dataclass
class ScoreCalculationResult:
    """Detailed score result with explicit category contributions."""
    is_score_available: bool
    unavailable_reason: str | None
    total_score: float | None
    skills_score: float | None
    experience_score: float | None
    education_score: float | None
    keyword_context_score: float | None
    readability_structure_score: float | None
    categories: list[dict]


class ATSScoringEngine:
    """Computes transparent, weighted compatibility score in Python (never by free-form LLM math)."""

    # Weights defined in Master Document
    WEIGHT_SKILLS = 40.0
    WEIGHT_EXPERIENCE = 25.0
    WEIGHT_KEYWORD_CONTEXT = 15.0
    WEIGHT_EDUCATION = 10.0
    WEIGHT_READABILITY = 10.0

    @classmethod
    def calculate_score(
        cls,
        assessments: list[dict],
        extraction_quality: float = 1.0,
    ) -> ScoreCalculationResult:
        """Calculate score based on verified assessment statuses:

        - Found: 1.0 point
        - Needs verification: 0.5 point
        - Not evidenced: 0.0 points
        - Insufficient evidence / Error: triggers score unavailable if widespread
        """
        if not assessments:
            return ScoreCalculationResult(
                is_score_available=False,
                unavailable_reason="Insufficient evidence — no requirements available for evaluation.",
                total_score=None,
                skills_score=None,
                experience_score=None,
                education_score=None,
                keyword_context_score=None,
                readability_structure_score=None,
                categories=[],
            )

        # Check for widespread extraction or evidence failure
        error_count = sum(1 for a in assessments if a.get("status") in ["Extraction error", "Insufficient evidence"])
        if error_count > len(assessments) * 0.5 or extraction_quality < 0.2:
            return ScoreCalculationResult(
                is_score_available=False,
                unavailable_reason="Insufficient evidence — score unavailable due to low extraction quality.",
                total_score=None,
                skills_score=None,
                experience_score=None,
                education_score=None,
                keyword_context_score=None,
                readability_structure_score=None,
                categories=[],
            )

        # Categorize assessments
        cat_scores: dict[str, list[float]] = {
            "skill": [],
            "experience": [],
            "education": [],
            "keyword": [],
        }

        for item in assessments:
            cat = item.get("category", "skill")
            status = item.get("status", "Not evidenced")

            val = 0.0
            if status == "Found":
                val = 1.0
            elif status == "Needs verification":
                val = 0.5

            if cat in cat_scores:
                cat_scores[cat].append(val)
            else:
                cat_scores["skill"].append(val)

        def avg_category(vals: list[float]) -> float:
            return sum(vals) / len(vals) if vals else 0.5

        skills_ratio = avg_category(cat_scores["skill"])
        exp_ratio = avg_category(cat_scores["experience"])
        edu_ratio = avg_category(cat_scores["education"])
        kw_ratio = avg_category(cat_scores["keyword"])
        read_ratio = max(0.0, min(1.0, extraction_quality))

        earned_skills = round(skills_ratio * cls.WEIGHT_SKILLS, 1)
        earned_exp = round(exp_ratio * cls.WEIGHT_EXPERIENCE, 1)
        earned_kw = round(kw_ratio * cls.WEIGHT_KEYWORD_CONTEXT, 1)
        earned_edu = round(edu_ratio * cls.WEIGHT_EDUCATION, 1)
        earned_read = round(read_ratio * cls.WEIGHT_READABILITY, 1)

        total = round(earned_skills + earned_exp + earned_kw + earned_edu + earned_read, 1)

        categories_breakdown = [
            {"name": "Skills Match", "weight_pct": int(cls.WEIGHT_SKILLS), "earned_pct": earned_skills},
            {"name": "Experience Match", "weight_pct": int(cls.WEIGHT_EXPERIENCE), "earned_pct": earned_exp},
            {"name": "Keyword & Context Match", "weight_pct": int(cls.WEIGHT_KEYWORD_CONTEXT), "earned_pct": earned_kw},
            {"name": "Education", "weight_pct": int(cls.WEIGHT_EDUCATION), "earned_pct": earned_edu},
            {"name": "Readability & Structure", "weight_pct": int(cls.WEIGHT_READABILITY), "earned_pct": earned_read},
        ]

        return ScoreCalculationResult(
            is_score_available=True,
            unavailable_reason=None,
            total_score=total,
            skills_score=earned_skills,
            experience_score=earned_exp,
            education_score=earned_edu,
            keyword_context_score=earned_kw,
            readability_structure_score=earned_read,
            categories=categories_breakdown,
        )
