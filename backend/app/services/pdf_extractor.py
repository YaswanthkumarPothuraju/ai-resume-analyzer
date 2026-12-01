"""PDF extraction service with page-wise character density checks and Tesseract OCR fallback."""

import io
from dataclasses import dataclass
from pathlib import Path
import fitz  # PyMuPDF
from PIL import Image
import pytesseract

from app.core.config import settings

# Configure tesseract executable if path is provided in config
if settings.tesseract_cmd and Path(settings.tesseract_cmd).exists():
    pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd


@dataclass
class PageExtractionResult:
    """Represents extraction results for a single PDF page."""
    page_number: int
    text: str
    ocr_used: bool
    character_count: int
    quality_score: float  # 0.0 to 1.0


@dataclass
class DocumentExtractionResult:
    """Full extraction result for a resume document."""
    raw_text: str
    page_count: int
    ocr_used_any: bool
    average_quality_score: float
    pages: list[PageExtractionResult]


class PDFExtractor:
    """Extracts text from PDFs with automatic OCR fallback for scanned pages."""

    MIN_TEXT_CHARS_THRESHOLD = 50  # Pages with fewer characters trigger OCR fallback

    @classmethod
    def extract_from_bytes(cls, pdf_bytes: bytes) -> DocumentExtractionResult:
        """Extract text page by page from raw PDF bytes."""
        if not pdf_bytes or len(pdf_bytes) == 0:
            raise ValueError("Empty PDF byte stream provided.")

        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        except Exception as e:
            raise ValueError(f"Failed to parse PDF document: {e}") from e

        pages_result: list[PageExtractionResult] = []
        full_text_parts: list[str] = []
        any_ocr_used = False

        for page_idx in range(len(doc)):
            page_num = page_idx + 1
            page = doc[page_idx]

            # 1. Attempt selectable text extraction using PyMuPDF
            extracted_text = page.get_text("text").strip()
            char_count = len(extracted_text)
            ocr_used = False

            # 2. If character count is too low, page is likely a scan/image -> run Tesseract OCR
            if char_count < cls.MIN_TEXT_CHARS_THRESHOLD:
                try:
                    pix = page.get_pixmap(dpi=200)
                    img = Image.open(io.BytesIO(pix.tobytes("png")))
                    ocr_text = pytesseract.image_to_string(img).strip()
                    if len(ocr_text) > char_count:
                        extracted_text = ocr_text
                        char_count = len(ocr_text)
                        ocr_used = True
                        any_ocr_used = True
                except Exception:
                    # If OCR fails or Tesseract is not installed, keep PyMuPDF text
                    pass

            # Compute a heuristic quality score based on extracted text length and readability
            quality_score = min(1.0, char_count / 300.0) if char_count > 0 else 0.0

            page_result = PageExtractionResult(
                page_number=page_num,
                text=extracted_text,
                ocr_used=ocr_used,
                character_count=char_count,
                quality_score=quality_score,
            )
            pages_result.append(page_result)
            if extracted_text:
                full_text_parts.append(extracted_text)

        doc.close()

        combined_text = "\n\n".join(full_text_parts)
        avg_quality = (
            sum(p.quality_score for p in pages_result) / len(pages_result)
            if pages_result
            else 0.0
        )

        return DocumentExtractionResult(
            raw_text=combined_text,
            page_count=len(pages_result),
            ocr_used_any=any_ocr_used,
            average_quality_score=avg_quality,
            pages=pages_result,
        )
