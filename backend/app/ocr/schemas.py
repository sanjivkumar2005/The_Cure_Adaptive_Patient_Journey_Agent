from pydantic import BaseModel
from typing import List


class OCRWord(BaseModel):
    text: str
    confidence: float


class OCRResult(BaseModel):
    raw_text: str
    words: List[OCRWord]
    uncertain_fields: List[str]
    page_number: int
    overall_confidence: float
