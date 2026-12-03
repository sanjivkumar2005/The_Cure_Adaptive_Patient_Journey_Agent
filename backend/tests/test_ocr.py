"""Tests for the OCR processor and validation logic."""

import io
import pytest
from pathlib import Path

from app.ocr.processor import OCRProcessor

FIXTURES = Path(__file__).parent / "fixtures"
SAMPLE_IMAGE = FIXTURES / "sample_prescription.png"
MAX_MB = 10


def _tesseract_available() -> bool:
    """Return True only if Tesseract is reachable on the system."""
    import subprocess
    import pytesseract
    try:
        subprocess.check_output(
            [pytesseract.pytesseract.tesseract_cmd, "--version"],
            stderr=subprocess.STDOUT,
            timeout=5,
        )
        return True
    except Exception:
        return False


TESSERACT_AVAILABLE = _tesseract_available()
skip_no_tesseract = pytest.mark.skipif(
    not TESSERACT_AVAILABLE,
    reason="Tesseract OCR binary not found — skipping OCR extraction tests",
)


@pytest.fixture(scope="module")
def processor():
    return OCRProcessor()


class TestValidateFile:
    def test_rejects_exe_extension(self, processor):
        with pytest.raises(ValueError, match="Unsupported file type"):
            processor.validate_file("malware.exe", b"data", MAX_MB)

    def test_rejects_oversized_file(self, processor):
        big_bytes = b"x" * (MAX_MB * 1024 * 1024 + 1)
        with pytest.raises(ValueError, match="exceeds maximum size"):
            processor.validate_file("doc.png", big_bytes, MAX_MB)

    def test_accepts_valid_png(self, processor):
        # Should not raise
        processor.validate_file("image.png", b"smalldata", MAX_MB)

    def test_accepts_valid_pdf(self, processor):
        processor.validate_file("doc.pdf", b"smalldata", MAX_MB)

    def test_rejects_unknown_extension(self, processor):
        with pytest.raises(ValueError):
            processor.validate_file("file.bmp", b"data", MAX_MB)


class TestExtractFromImage:
    @skip_no_tesseract
    @pytest.mark.skipif(
        not SAMPLE_IMAGE.exists(),
        reason="sample_prescription.png fixture missing",
    )
    def test_returns_ocr_result_with_text(self, processor):
        file_bytes = SAMPLE_IMAGE.read_bytes()
        result = processor.extract_from_image(file_bytes)
        assert result.raw_text is not None
        assert isinstance(result.words, list)
        assert isinstance(result.uncertain_fields, list)
        assert 0.0 <= result.overall_confidence <= 100.0
        assert result.page_number == 1

    @skip_no_tesseract
    def test_overall_confidence_range(self, processor):
        from PIL import Image
        img = Image.new("RGB", (200, 50), color=(255, 255, 255))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        result = processor.extract_from_image(buf.getvalue())
        assert 0.0 <= result.overall_confidence <= 100.0
