"""Pydantic-модели запросов и ответов."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

Lang = Literal["ru", "es", "en"]
CipherName = Literal["auto", "caesar", "vigenere", "substitution"]


class EncryptRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    cipher: Literal["caesar", "vigenere", "substitution"]
    key: str
    lang: Lang = "ru"


class EncryptResponse(BaseModel):
    cipher: str
    lang: str
    key: str
    ciphertext: str


class BreakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    lang: Optional[Lang] = None
    cipher: CipherName = "auto"


class BreakResponse(BaseModel):
    id: Optional[int] = None
    cipher: str
    lang: str
    key: str = ""
    confidence: float = 0.0
    plaintext: str
    notes: list = []
    duration_ms: int = 0


class HistoryItem(BaseModel):
    id: int
    created_at: str
    cipher: str
    lang: str
    key: str
    confidence: float
    text_len: int


class StatsResponse(BaseModel):
    total: int
    by_cipher: dict
    avg_confidence: Optional[float] = None
    avg_duration_ms: Optional[float] = None
