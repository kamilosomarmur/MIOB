"""Etap 1: dane nietknięte (SHA-256 jak w manifest.json) i środowisko gotowe."""
import hashlib
import json
import unittest

from src.data import DATA_DIR, MANIFEST_PATH


class TestDataIntegrity(unittest.TestCase):
    def test_csv_checksums_match_manifest(self):
        files = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))["files"]
        for name in ("train.csv", "validation.csv"):
            with self.subTest(file=name):
                digest = hashlib.sha256((DATA_DIR / name).read_bytes()).hexdigest()
                self.assertEqual(digest, files[name]["sha256"],
                                 f"{name} różni się od oryginału (zmiana treści lub końców linii)")


class TestEnvironment(unittest.TestCase):
    def test_required_libraries_import(self):
        import joblib  # noqa: F401
        import sklearn  # noqa: F401
