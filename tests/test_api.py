import crypto_lab


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_encrypt_caesar(client):
    r = client.post("/encrypt", json={"text": "привет мир", "cipher": "caesar",
                                      "key": "7", "lang": "ru"})
    assert r.status_code == 200
    body = r.json()
    assert body["ciphertext"] == crypto_lab.caesar("привет мир", 7, "ru", True)


def test_encrypt_caesar_bad_key(client):
    r = client.post("/encrypt", json={"text": "привет", "cipher": "caesar",
                                      "key": "abc", "lang": "ru"})
    assert r.status_code == 400


def test_break_caesar_roundtrip(client, corpus_es):
    enc = client.post("/encrypt", json={"text": corpus_es, "cipher": "caesar",
                                        "key": "7", "lang": "es"}).json()
    r = client.post("/break", json={"text": enc["ciphertext"], "cipher": "caesar",
                                    "lang": "es"})
    assert r.status_code == 200
    body = r.json()
    assert body["cipher"] == "Цезарь" and body["key"] == "7"
    assert body["confidence"] >= 0.3
    assert body["plaintext"] == crypto_lab.normalize(corpus_es, "es")
    assert body["id"] >= 1 and body["duration_ms"] >= 0


def test_break_auto_picks_vigenere(client, corpus_ru):
    enc = client.post("/encrypt", json={"text": corpus_ru, "cipher": "vigenere",
                                        "key": "ЛИМОН", "lang": "ru"}).json()
    r = client.post("/break", json={"text": enc["ciphertext"]})
    assert r.status_code == 200
    body = r.json()
    assert body["cipher"] == "Виженер" and body["key"] == "лимон"
    assert body["confidence"] >= 0.3


def test_break_too_short_is_400(client):
    r = client.post("/break", json={"text": "абв"})
    assert r.status_code == 400
    assert "короткий" in r.json()["detail"]


def test_break_invalid_lang_is_422(client, corpus_es):
    r = client.post("/break", json={"text": corpus_es, "lang": "de"})
    assert r.status_code == 422


def test_history_and_stats(client, corpus_es):
    for shift in ("7", "11"):
        enc = client.post("/encrypt", json={"text": corpus_es,
                                            "cipher": "caesar", "key": shift,
                                            "lang": "es"}).json()
        client.post("/break", json={"text": enc["ciphertext"], "lang": "es"})
    hist = client.get("/history").json()
    assert len(hist) == 2 and hist[0]["id"] > hist[1]["id"]
    stats = client.get("/stats").json()
    assert stats["total"] == 2
    assert stats["by_cipher"] == {"Цезарь": 2}
    assert stats["avg_confidence"] is not None


def test_api_key_gate(client, monkeypatch):
    monkeypatch.setenv("CRYPTO_API_KEY", "secret-123")
    r = client.post("/break", json={"text": "абвгд ежзик лмноп"})
    assert r.status_code == 401
    r = client.post("/break", json={"text": "абвгд ежзик лмноп"},
                    headers={"X-API-Key": "secret-123"})
    assert r.status_code in (200, 400)  # без ключа бы не дошло дальше


def test_break_limit(client):
    r = client.post("/break", json={"text": "а" * 30000})
    assert r.status_code == 422  # pydantic обрезает до 20000 на валидации
