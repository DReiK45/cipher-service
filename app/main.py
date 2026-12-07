"""FastAPI-приложение: шифрование, вскрытие, история и статистика.

Запуск локально:  uvicorn app.main:app --reload
Интерактивная документация:  http://127.0.0.1:8000/docs
"""
import os
import time

from fastapi import Depends, FastAPI, Header, HTTPException

from .db import add_report, get_history, get_stats
from .schemas import (BreakRequest, BreakResponse, EncryptRequest,
                      EncryptResponse, HistoryItem, StatsResponse)

import crypto_lab

app = FastAPI(
    title="cipher-service",
    description="Вскрытие классических шифров (Цезарь, Виженер, подстановка) как сервис",
    version="0.1.0",
)

MAX_LEN = 20000

_CRACKERS = {
    "caesar": "crack_caesar",
    "vigenere": "crack_vigenere",
    "substitution": "crack_substitution",
}


def check_api_key(x_api_key: str = Header(default=None, alias="X-API-Key")):
    """Если задан CRYPTO_API_KEY, без правильного X-API-Key входа нет."""
    expected = os.environ.get("CRYPTO_API_KEY")
    if expected and x_api_key != expected:
        raise HTTPException(status_code=401, detail="нужен заголовок X-API-Key")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/encrypt", response_model=EncryptResponse)
def encrypt(req: EncryptRequest):
    if len(req.text) > MAX_LEN:
        raise HTTPException(400, f"текст длиннее {MAX_LEN} символов")
    try:
        if req.cipher == "caesar":
            ciphertext = crypto_lab.caesar(req.text, int(req.key), req.lang, encrypt=True)
            key_out = f"сдвиг {req.key}"
        elif req.cipher == "vigenere":
            ciphertext = crypto_lab.vigenere(req.text, req.key, req.lang, encrypt=True)
            key_out = f"ключ {req.key}"
        else:
            import random
            alphabet = crypto_lab.ALPHABETS[req.lang]
            shuffled = list(alphabet)
            random.shuffle(shuffled)
            mapping = dict(zip(alphabet, shuffled))
            ciphertext = crypto_lab.substitution(req.text, mapping, req.lang, encrypt=True)
            key_out = "случайная карта"
    except ValueError:
        raise HTTPException(400, "для Цезаря ключ должен быть числом")
    return EncryptResponse(cipher=req.cipher, lang=req.lang, key=key_out,
                           ciphertext=ciphertext)


@app.post("/break", response_model=BreakResponse)
def break_cipher(req: BreakRequest, _=Depends(check_api_key)):
    if len(req.text) > MAX_LEN:
        raise HTTPException(400, f"текст длиннее {MAX_LEN} символов")
    started = time.perf_counter()
    try:
        if req.cipher == "auto":
            report = crypto_lab.crack_auto(req.text)
        else:
            fn = getattr(crypto_lab, _CRACKERS[req.cipher])
            report = fn(req.text, req.lang)
    except crypto_lab.CryptoError as e:
        raise HTTPException(400, str(e))
    duration_ms = int((time.perf_counter() - started) * 1000)
    report_id = add_report(report.cipher, report.lang, report.key,
                           report.confidence, len(req.text), duration_ms,
                           report.plaintext)
    return BreakResponse(id=report_id, cipher=report.cipher, lang=report.lang,
                         key=report.key, confidence=report.confidence,
                         plaintext=report.plaintext, notes=report.notes,
                         duration_ms=duration_ms)


@app.get("/history", response_model=list[HistoryItem])
def history(limit: int = 20):
    return get_history(limit)


@app.get("/stats", response_model=StatsResponse)
def stats():
    return get_stats()
