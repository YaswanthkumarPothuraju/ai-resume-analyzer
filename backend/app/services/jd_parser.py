"""Job Description parsing orchestrator using Gemini with deterministic regex fallback."""

import re
from app.schemas.llm_outputs import ParsedJobDescriptionOutput, ParsedRequirementItem
from app.services.llm_base import LLMClient


class JobDescriptionParser:
    """Parses raw JD text into structured requirements."""

    @classmethod
    def parse_with_llm_or_fallback(
        cls,
        raw_text: str,
        llm_client: LLMClient | None = None,
    ) -> ParsedJobDescriptionOutput:
        """Parse using LLM if available, otherwise execute robust heuristic extraction."""
        if llm_client:
            try:
                parsed = llm_client.parse_job_description(raw_text)
                if parsed.requirements:
                    return parsed
            except Exception:
                pass

        # Deterministic regex-based fallback parser
        requirements: list[ParsedRequirementItem] = []
        lines = [line.strip("- *• \t") for line in raw_text.split("\n") if line.strip()]

        for line in lines:
            lower = line.lower()
            # Skip pure section headers (e.g., "Requirements:", "Job Title: ...")
            if line.endswith(":") or lower.startswith(("job title:", "role:", "position:", "title:")):
                continue
            if len(line) < 10 or len(line) > 250:
                continue
            category = "skill"
            if any(w in lower for w in ["year", "years", "experience", "lead", "track record"]):
                category = "experience"
            elif any(w in lower for w in ["degree", "bachelor", "master", "phd", "b.tech", "m.tech", "bs"]):
                category = "education"
            elif any(w in lower for w in ["ci/cd", "agile", "scrum", "rest", "architecture"]):
                category = "keyword"

            priority = "preferred" if any(w in lower for w in ["preferred", "plus", "bonus", "nice to have"]) else "required"

            # Create simple normalized key
            key = re.sub(r"[^\w\s]", "", lower)[:30].strip().replace(" ", "_")

            requirements.append(
                ParsedRequirementItem(
                    category=category,
                    priority=priority,
                    requirement_text=line,
                    normalized_key=key,
                )
            )

        title = "Software Engineer"
        first_line = lines[0] if lines else "Position"
        if len(first_line) < 50:
            title = first_line

        return ParsedJobDescriptionOutput(title=title, requirements=requirements[:15])
