"""Deterministic skill aliases and exact keyword matching utility."""

import re


class SkillMatcher:
    """Provides deterministic exact, alias, and keyword-token matching."""

    ALIASES = {
        "fastapi": ["fast api", "fastapi framework"],
        "postgresql": ["postgres", "psql", "postgre sql"],
        "docker": ["containerization", "containers", "dockerfile", "docker compose"],
        "kubernetes": ["k8s", "kube"],
        "python": ["python3", "python 3", "py"],
        "machine learning": ["ml", "predictive modeling"],
        "react": ["reactjs", "react.js"],
        "aws": ["amazon web services"],
        "degree": ["bachelor", "bachelors", "master", "masters", "b.tech", "m.tech", "b.sc", "m.sc", "bs", "ms", "phd"],
    }

    _STOPWORDS = {
        "years", "year", "yrs", "experience", "proficiency", "knowledge",
        "strong", "good", "excellent", "skills", "skill", "ability", "working",
        "familiarity", "understanding", "field", "related", "equivalent",
        "required", "preferred", "plus", "bonus", "using", "with", "and",
        "or", "in", "of", "the", "a", "an", "to", "for", "on", "as",
        "building", "developing", "development", "hands", "minimum", "at",
        "least", "demonstrated", "proven", "solid",
    }

    _WORD_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#.-]*")

    @classmethod
    def normalize_term(cls, term: str) -> str:
        """Normalize keyword for uniform comparison."""
        return re.sub(r"[^\w\s\+\#\.]", "", term.lower().strip())

    @classmethod
    def _term_in_text(cls, term: str, text_lower: str) -> bool:
        """Check word-boundary presence of a term (handles symbols like C++ / C#)."""
        escaped = re.escape(term)
        pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
        return re.search(pattern, text_lower) is not None

    @classmethod
    def _variants_for(cls, token: str) -> list[str]:
        """Return token plus any alias variants."""
        variants = [token]
        for key, aliases in cls.ALIASES.items():
            if token == key or token in aliases:
                variants.extend([key] + aliases)
        return list(dict.fromkeys(variants))

    @classmethod
    def match_exact(cls, requirement: str, candidate_text: str) -> bool:
        """Check if requirement or its aliases appear verbatim in the candidate text."""
        req_norm = cls.normalize_term(requirement)
        text_lower = candidate_text.lower()

        if req_norm and req_norm in text_lower:
            return True

        for key, aliases in cls.ALIASES.items():
            if key == req_norm or req_norm in aliases:
                if any(cls._term_in_text(var, text_lower) for var in [key] + aliases):
                    return True

        return False

    @classmethod
    def match_requirement(
        cls,
        requirement: str,
        candidate_text: str,
        category: str = "skill",
    ) -> tuple[bool, float, list[str]]:
        """
        Evaluate a multi-word requirement against candidate text.
        Returns (is_found, match_ratio, matched_terms).
        """
        if cls.match_exact(requirement, candidate_text):
            return True, 1.0, [requirement.strip()]

        text_lower = candidate_text.lower()
        raw_tokens = cls._WORD_TOKEN_RE.findall(requirement.lower())
        content_tokens: list[str] = []
        for tok in raw_tokens:
            clean_tok = tok.strip(".-")
            if not clean_tok or clean_tok.isdigit() or clean_tok.rstrip("+").isdigit():
                continue
            if clean_tok in cls._STOPWORDS and clean_tok != "degree":
                continue
            if len(clean_tok) == 1 and clean_tok not in {"c", "r"}:
                continue
            if clean_tok not in content_tokens:
                content_tokens.append(clean_tok)

        if not content_tokens:
            return False, 0.0, []

        matched: list[str] = []
        for tok in content_tokens:
            if any(cls._term_in_text(var, text_lower) for var in cls._variants_for(tok)):
                matched.append(tok)

        ratio = len(matched) / len(content_tokens)
        is_found = (len(matched) >= 1 and ratio >= 0.5) or (
            category == "education" and "degree" in matched and len(matched) >= 2
        )
        return is_found, ratio, matched
