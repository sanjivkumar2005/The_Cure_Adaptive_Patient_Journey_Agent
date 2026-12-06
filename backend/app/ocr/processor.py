import io
import logging
import os
import shutil
from pathlib import Path
from typing import List

import pytesseract
from PIL import Image, ImageFilter, ImageOps
from pytesseract import Output

from app.config import settings
from app.ocr.schemas import OCRResult, OCRWord, UncertainField

logger = logging.getLogger(__name__)


def _resolve_tesseract_cmd() -> str:
    cfg = (settings.TESSERACT_CMD or "").strip()
    if cfg and cfg != "tesseract" and Path(cfg).exists():
        return cfg
    if shutil.which("tesseract"):
        return "tesseract"
    for candidate in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        "/usr/bin/tesseract",
        "/usr/local/bin/tesseract",
    ):
        if Path(candidate).exists():
            return candidate
    return cfg or "tesseract"


_RESOLVED_TESSERACT = _resolve_tesseract_cmd()
if _RESOLVED_TESSERACT != "tesseract":
    pytesseract.pytesseract.tesseract_cmd = _RESOLVED_TESSERACT

ALLOWED_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".pdf"}
UNCERTAIN_THRESHOLD = 60.0


class OCRProcessor:
    @staticmethod
    def preprocess_image(img: Image.Image) -> Image.Image:
        """Normalize orientation, greyscale, upscale small scans, sharpen/threshold."""
        img = ImageOps.exif_transpose(img).convert("L")
        if img.height < 600:
            factor = 600 / max(img.height, 1)
            img = img.resize(
                (int(img.width * factor), int(img.height * factor)),
                Image.LANCZOS,
            )
        img = ImageOps.autocontrast(img)
        img = img.filter(ImageFilter.MedianFilter(size=3))
        return img

    def extract_from_image(self, file_bytes: bytes, mime_type: str = "image/png") -> OCRResult:
        img = Image.open(io.BytesIO(file_bytes))
        img = self.preprocess_image(img)

        data = pytesseract.image_to_data(img, output_type=Output.DICT)

        words: List[OCRWord] = []
        for text, conf in zip(data.get("text", []), data.get("conf", [])):
            text = (text or "").strip()
            if not text:
                continue
            try:
                conf_f = max(0.0, float(conf))
            except (ValueError, TypeError):
                conf_f = 0.0
            words.append(OCRWord(text=text, confidence=conf_f))

        uncertain_fields = [
            UncertainField(key=w.text, value=w.text, confidence=w.confidence)
            for w in words
            if w.confidence < UNCERTAIN_THRESHOLD
        ]
        overall_confidence = (
            sum(w.confidence for w in words) / len(words) if words else 0.0
        )
        raw_text = " ".join(w.text for w in words)

        return OCRResult(
            raw_text=raw_text,
            words=words,
            uncertain_fields=uncertain_fields,
            page_number=1,
            overall_confidence=round(overall_confidence, 2),
        )

    def extract_from_pdf(self, file_bytes: bytes) -> List[OCRResult]:
        # Try embedded text extraction via pypdf if present, else pdf2image
        try:
            from pdf2image import convert_from_bytes
            images = convert_from_bytes(file_bytes)
            results = []
            for page_num, img in enumerate(images, start=1):
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                result = self.extract_from_image(buf.getvalue())
                results.append(
                    OCRResult(
                        raw_text=result.raw_text,
                        words=result.words,
                        uncertain_fields=result.uncertain_fields,
                        page_number=page_num,
                        overall_confidence=result.overall_confidence,
                    )
                )
            if results:
                return results
        except Exception as exc:
            logger.warning("pdf2image conversion failed (%s); attempting text fallback", exc)

        # Fallback: extract ASCII/UTF-8 text streams from simple PDFs if poppler is missing
        decoded = file_bytes.decode("latin-1", errors="ignore")
        import re
        chunks = re.findall(r"\(([^()]{2,})\)", decoded)
        text = " ".join(c.strip() for c in chunks if any(ch.isalpha() for ch in c)).strip()
        if not text:
            raise ValueError(
                "Could not extract text from PDF. Please ensure Poppler is installed or upload a PNG/JPG prescription image."
            )
        words = [OCRWord(text=w, confidence=75.0) for w in text.split()]
        return [
            OCRResult(
                raw_text=text,
                words=words,
                uncertain_fields=[],
                page_number=1,
                overall_confidence=75.0,
            )
        ]

    @staticmethod
    def validate_file(filename: str, file_bytes: bytes, max_mb: int) -> None:
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise ValueError(
                f"Unsupported file type '{suffix}'. Allowed: {', '.join(sorted(ALLOWED_SUFFIXES))}"
            )
        if not file_bytes:
            raise ValueError("Uploaded file is empty")
        max_bytes = max_mb * 1024 * 1024
        if len(file_bytes) > max_bytes:
            raise ValueError(f"File exceeds maximum size of {max_mb} MB")


ocr_processor = OCRProcessor()
