"""Rozpoznaje cyfrę na obrazie PNG 8x8 przy użyciu zapisanego modelu.

Użycie (z katalogu lab5/):
    python -m src.predict ścieżka/do/obrazu.png [kolejny.png ...]

Nie czyta plików CSV ani etykiet i niczego nie uczy: wczytuje
models/model.joblib i przewiduje na podstawie samego obrazu.
"""
from __future__ import annotations

import argparse
import sys
from functools import lru_cache
from pathlib import Path

import joblib

from .data import LAB_DIR, InvalidImageError, load_image

DEFAULT_MODEL = LAB_DIR / "models" / "model.joblib"


@lru_cache(maxsize=4)
def load_model(model_path: str | Path = DEFAULT_MODEL):
    model_path = Path(model_path)
    if not model_path.is_file():
        raise FileNotFoundError(
            f"Brak zapisanego modelu: {model_path}. Uruchom najpierw: python -m src.train")
    return joblib.load(model_path)


def predict_digit(image_path: str | Path, model_path: str | Path = DEFAULT_MODEL) -> int:
    model = load_model(str(model_path))
    image = load_image(image_path)
    return int(model.predict(image[None, ...])[0])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Rozpoznaje cyfrę 0-9 na obrazie PNG 8x8.")
    parser.add_argument("images", nargs="+", help="ścieżka do obrazu PNG 8x8")
    parser.add_argument("--model", default=str(DEFAULT_MODEL), help="ścieżka do model.joblib")
    args = parser.parse_args(argv)

    status = 0
    for path in args.images:
        try:
            digit = predict_digit(path, args.model)
        except (FileNotFoundError, InvalidImageError) as e:
            print(f"BŁĄD: {e}", file=sys.stderr)
            status = 2
            continue
        print(digit if len(args.images) == 1 else f"{path}\t{digit}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
