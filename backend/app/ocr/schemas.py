from pydantic import BaseModel
from typing import List


class OCRWord(BaseModel):
    text: str
    confidence: float


class UncertainField(BaseModel):
    key: str
    value: str
    confidence: float


class OCRResult(BaseModel):
    raw_text: str
    words: List[OCRWord]
    uncertain_fields: List[UncertainField]
    page_number: int
    overall_confidence: float
