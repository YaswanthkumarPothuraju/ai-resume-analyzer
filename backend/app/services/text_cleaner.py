"""NLP text cleaner and section identifier for resume documents."""

import re
from dataclasses import dataclass


@dataclass
class CleanedResume:
    """Represents cleaned resume text and detected sections."""
    raw_text: str
    cleaned_text: str
    sections: dict[str, str]  # e.g., {"skills": "...", "experience": "..."}


class ResumeTextCleaner:
    """Cleans raw resume text and segments it into identifiable sections."""

    # Standard section headings commonly found in resumes
    SECTION_PATTERNS = {
        "skills": r"\b(technical\s+skills|core\s+competencies|skills\s*&?\s*tools|skills|technologies|expertise)\b",
        "experience": r"\b(work\s+experience|professional\s+experience|employment\s+history|experience|work\s+history)\b",
        "education": r"\b(education|academic\s+background|qualifications|academic\s+history)\b",
        "projects": r"\b(personal\s+projects|academic\s+projects|key\s+projects|projects)\b",
        "certifications": r"\b(certifications|certificates|licenses\s*&?\s*certifications|courses)\b",
    }

    @classmethod
    def clean(cls, text: str) -> str:
        """Clean whitespace and artifacts while carefully preserving technical terms, C++, C#, .NET, dates, URLs."""
        if not text:
            return ""

        # Replace non-breaking spaces and irregular whitespace characters
        cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
        cleaned = re.sub(r"[ \t]+", " ", cleaned)

        # Repair hyphenated line breaks (e.g., "imple- \n mentation" -> "implementation")
        cleaned = re.sub(r"(\w+)-\s*\n\s*(\w+)", r"\1\2", cleaned)

        # Collapse excessive newlines (max 2 consecutive)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

        return cleaned.strip()

    @classmethod
    def parse_sections(cls, cleaned_text: str) -> dict[str, str]:
        """Detect and segment standard sections within the cleaned resume text."""
        sections: dict[str, str] = {
            "skills": "",
            "experience": "",
            "education": "",
            "projects": "",
            "certifications": "",
            "other": "",
        }

        if not cleaned_text:
            return sections

        lines = cleaned_text.split("\n")
        current_section = "other"
        section_lines: dict[str, list[str]] = {k: [] for k in sections}

        for line in lines:
            line_stripped = line.strip()
            # Check if this line is a section heading
            matched_section = None
            if len(line_stripped) < 40:  # Heading lines are typically short
                for sec_key, pattern in cls.SECTION_PATTERNS.items():
                    if re.search(pattern, line_stripped, re.IGNORECASE):
                        matched_section = sec_key
                        break

            if matched_section:
                current_section = matched_section
            else:
                section_lines[current_section].append(line)

        for sec_key, l_list in section_lines.items():
            sections[sec_key] = "\n".join(l_list).strip()

        return sections

    @classmethod
    def process(cls, raw_text: str) -> CleanedResume:
        """Execute full cleaning and section separation."""
        cleaned = cls.clean(raw_text)
        sections = cls.parse_sections(cleaned)
        return CleanedResume(raw_text=raw_text, cleaned_text=cleaned, sections=sections)
