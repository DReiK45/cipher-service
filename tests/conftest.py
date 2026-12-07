import pytest

from fastapi.testclient import TestClient

import app.db as db
from app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db.set_path(str(tmp_path / "test.db"))
    return TestClient(app)


def _corpus(lang, n=430):
    from importlib import resources
    from crypto_lab import data
    return (resources.files(data) / f"corpus_{lang}.txt").read_text(
        encoding="utf-8")[:n]


@pytest.fixture()
def corpus_es():
    return _corpus("es")


@pytest.fixture()
def corpus_ru():
    return _corpus("ru")
