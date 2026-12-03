import io
import logging
import os
from pathlib import Path
from typing import List

import pytesseract
from PIL import Image, ImageFilter
from pytesseract import Output

from app.config import settings
from app.ocr.schemas import OCRResult, OCRWord, UncertainField

logger = logging.getLogger(__name__)

# Point pytesseract at the configured executable when it differs from the default
if settings.TESSERACT_CMD and settings.TESSERACT_CMD != "tesseract":
    pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD

ALLOWED_SUFFIXES = {".png", ".jpg", ".jpeg", ".pdf"}
UNCERTAIN_THRESHOLD = 60.0


class OCRProcessor:
    @staticmethod
    def preprocess_image(img: Image.Image) -> Image.Image:
        """Convert to greyscale, resize, lightly blur, then threshold."""
        img = img.convert("L")
        # Ensure minimum height of 300px while maintaining aspect ratio
        if img.height < 300:
            factor = 300 / img.height
            img = img.resize(
                (int(img.width * factor), int(img.height * factor)),
                Image.LANCZOS,
            )
        # Light Gaussian blur to reduce noise
        img = img.filter(ImageFilter.GaussianBlur(radius=1))
        # Simple threshold: pixels above 128 → 255 (white), else → 0 (black)
        img = img.point(lambda p: 255 if p > 128 else 0)
        return img

    def extract_from_image(self, file_bytes: bytes, mime_type: str = "image/png") -> OCRResult:
        img = Image.open(io.BytesIO(file_bytes))
        img = self.preprocess_image(img)

        data = pytesseract.image_to_data(img, output_type=Output.DICT)

        words: List[OCRWord] = []
        for text, conf in zip(data["text"], data["conf"]):
            text = text.strip()
            if not text:
                continue
            try:
                conf_f = float(conf)
            except (ValueError, TypeError):
                conf_f = 0.0
            words.append(OCRWord(text=text, confidence=conf_f))

        uncertain_fields = [
            UncertainField(key=w.text, value=w.text, confidence=w.confidence)
            for w in words if w.confidence < UNCERTAIN_THRESHOLD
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
        from pdf2image import convert_from_bytes  # optional heavy import

        images = convert_from_bytes(file_bytes)
        results = []
        for page_num, img in enumerate(images, start=1):
            img = self.preprocess_image(img)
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
        return results

    @staticmethod
    def validate_file(filename: str, file_bytes: bytes, max_mb: int) -> None:
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise ValueError(
                f"Unsupported file type '{suffix}'. Allowed: {', '.join(ALLOWED_SUFFIXES)}"
            )
        max_bytes = max_mb * 1024 * 1024
        if len(file_bytes) > max_bytes:
            raise ValueError(f"File exceeds maximum size of {max_mb} MB")


ocr_processor = OCRProcessor()
