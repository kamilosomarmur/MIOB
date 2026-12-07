"""Wczytywanie obrazów cyfr 8x8 i sprawdzanie integralności danych.

Jedno miejsce, w którym obraz PNG zamienia się w wektor cech. Z tej samej
funkcji (`load_image`) korzystają uczenie, ocena i predict.py, więc
przygotowanie obrazu jest zawsze identyczne.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

LAB_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = LAB_DIR / "data"
IMAGE_SIZE = (8, 8)
SPLITS = ("train", "validation", "test")


class InvalidImageError(ValueError):
    """Obraz nie jest pojedynczym znakiem 8x8 w skali szarości."""


def load_image(path: str | Path) -> np.ndarray:
    """Zwraca obraz jako tablicę 8x8 uint8 (0 = tło, 255 = znak).

    Odrzuca obrazy o innym rozmiarze lub trybie zamiast po cichu je
    przekształcać: prototyp obejmuje tylko przygotowane znaki 8x8.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Nie ma pliku: {path}")
    with Image.open(path) as img:
        if img.size != IMAGE_SIZE:
            raise InvalidImageError(
                f"{path.name}: oczekiwano obrazu 8x8, jest {img.size[0]}x{img.size[1]}"
            )
        if img.mode != "L":
            raise InvalidImageError(
                f"{path.name}: oczekiwano jednego kanału w skali szarości (tryb L), jest tryb {img.mode}"
            )
        return np.asarray(img, dtype=np.uint8).copy()


def read_split(split: str, data_dir: Path = DATA_DIR) -> list[dict]:
    """Wiersze CSV danego zbioru: image_id, image_path, label (int)."""
    if split not in SPLITS:
        raise ValueError(f"Nieznany zbiór: {split}")
    with open(data_dir / f"{split}.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["label"] = int(r["label"])
    return rows


def load_split(split: str, data_dir: Path = DATA_DIR):
    """Zwraca (ids, X, y): X ma kształt (n, 8, 8), wartości 0-255."""
    rows = read_split(split, data_dir)
    ids = [r["image_id"] for r in rows]
    X = np.stack([load_image(data_dir / r["image_path"]) for r in rows])
    y = np.array([r["label"] for r in rows], dtype=int)
    return ids, X, y


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_data(data_dir: Path = DATA_DIR) -> dict:
    """Sprawdza dane względem manifest.json. Zwraca raport; nie rzuca wyjątków.

    - sumy SHA-256 plików CSV i wszystkich obrazów,
    - liczności zbiorów i klas,
    - brak wspólnych identyfikatorów i identycznych obrazów między zbiorami,
    - zgodność etykiet i przypisania do zbiorów z manifestem.
    """
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    problems: list[str] = []

    for split, info in manifest["splits"].items():
        actual = _sha256(data_dir / f"{split}.csv")
        if actual != info["sha256"]:
            problems.append(f"{split}.csv: suma kontrolna inna niż w manifeście")

    by_id = {im["image_id"]: im for im in manifest["images"]}
    for im in manifest["images"]:
        p = data_dir / "images" / f"{im['image_id']}.png"
        if not p.is_file():
            problems.append(f"brak obrazu {p.name}")
        elif _sha256(p) != im["sha256"]:
            problems.append(f"{p.name}: suma kontrolna inna niż w manifeście")

    ids_per_split, hashes_per_split, counts = {}, {}, {}
    for split in SPLITS:
        rows = read_split(split, data_dir)
        ids_per_split[split] = {r["image_id"] for r in rows}
        hashes_per_split[split] = {_sha256(data_dir / r["image_path"]) for r in rows}
        per_class = {d: 0 for d in range(10)}
        for r in rows:
            per_class[r["label"]] += 1
            m = by_id.get(r["image_id"])
            if m is None:
                problems.append(f"{r['image_id']} nie występuje w manifeście")
            else:
                if m["label"] != r["label"]:
                    problems.append(f"{r['image_id']}: etykieta niezgodna z manifestem")
                if m["split"] != split:
                    problems.append(f"{r['image_id']}: zbiór niezgodny z manifestem")
        counts[split] = {"rows": len(rows), "per_class": per_class}
        expected = manifest["splits"][split]
        if len(rows) != expected["rows"] or set(per_class.values()) != {expected["per_class"]}:
            problems.append(f"{split}: liczności inne niż w manifeście")

    for i, a in enumerate(SPLITS):
        for b in SPLITS[i + 1:]:
            if ids_per_split[a] & ids_per_split[b]:
                problems.append(f"wspólne identyfikatory w {a} i {b}")
            if hashes_per_split[a] & hashes_per_split[b]:
                problems.append(f"identyczne pliki obrazów w {a} i {b}")

    return {"ok": not problems, "problems": problems, "counts": counts,
            "images_checked": len(manifest["images"])}


if __name__ == "__main__":
    report = verify_data()
    print(json.dumps(report, indent=2, ensure_ascii=False))
    raise SystemExit(0 if report["ok"] else 1)
