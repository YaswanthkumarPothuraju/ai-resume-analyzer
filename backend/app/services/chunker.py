"""Section-aware resume chunking service with page & section metadata."""

from dataclasses import dataclass


@dataclass
class ResumeChunk:
    """Represents a chunk of resume text with rich metadata for retrieval."""
    chunk_id: str
    text: str
    section: str
    page_number: int | None = None


class ResumeChunker:
    """Splits cleaned resume text into section-aware chunks."""

    TARGET_CHUNK_SIZE = 400  # Character length target
    CHUNK_OVERLAP = 80       # Character overlap to preserve boundary context

    @classmethod
    def chunk_by_sections(
        cls,
        sections: dict[str, str],
        candidate_id: str,
    ) -> list[ResumeChunk]:
        """Create section-aware chunks keeping section headings and boundaries respected."""
        chunks: list[ResumeChunk] = []
        chunk_idx = 0

        for sec_name, sec_text in sections.items():
            if not sec_text:
                continue

            # If section text is compact enough, keep it as a single chunk
            if len(sec_text) <= cls.TARGET_CHUNK_SIZE:
                chunk_idx += 1
                chunks.append(
                    ResumeChunk(
                        chunk_id=f"{candidate_id}_{sec_name}_{chunk_idx}",
                        text=f"[{sec_name.upper()}]\n{sec_text}",
                        section=sec_name,
                    )
                )
            else:
                # Break large sections with overlap
                start = 0
                while start < len(sec_text):
                    end = min(start + cls.TARGET_CHUNK_SIZE, len(sec_text))
                    chunk_text = sec_text[start:end].strip()
                    if chunk_text:
                        chunk_idx += 1
                        chunks.append(
                            ResumeChunk(
                                chunk_id=f"{candidate_id}_{sec_name}_{chunk_idx}",
                                text=f"[{sec_name.upper()}]\n{chunk_text}",
                                section=sec_name,
                            )
                        )
                    if end >= len(sec_text):
                        break
                    start += cls.TARGET_CHUNK_SIZE - cls.CHUNK_OVERLAP

        return chunks
