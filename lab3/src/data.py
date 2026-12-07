"""Etap 2: wczytanie danych i czyszczenie tekstu.

clean_text() jest jedyną funkcją czyszczącą. Wektoryzator używa jej jako
preprocessora, więc ten sam krok działa przy uczeniu, ocenie i nowych wiadomościach.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TRAIN_PATH = DATA_DIR / "train.csv"
VALIDATION_PATH = DATA_DIR / "validation.csv"
MANIFEST_PATH = DATA_DIR / "manifest.json"
LABELS = ("ham", "spam")
COLUMNS = ("message_id", "text", "label")

_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_NON_ALNUM_RE = re.compile(r"[\W_]+")


def clean_text(text: str) -> str:
    """Małe litery, URL -> 'url', e-mail -> 'email', bez znaków specjalnych."""
    text = text.lower()
    text = _URL_RE.sub(" url ", text)
    text = _EMAIL_RE.sub(" email ", text)
    text = _NON_ALNUM_RE.sub(" ", text)
    return " ".join(text.split())


def load_messages(path: Path) -> list[dict]:
    """Wczytuje CSV modułem csv (treści zawierają przecinki i nowe linie)."""
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError(f"{path.name}: oczekiwano kolumn {COLUMNS}, są {reader.fieldnames}")
        return list(reader)


def load_train() -> list[dict]:
    return load_messages(TRAIN_PATH)


def load_validation() -> list[dict]:
    return load_messages(VALIDATION_PATH)
