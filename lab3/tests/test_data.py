"""Etap 2: wczytanie danych i clean_text()."""
import unittest
from collections import Counter

from src.data import LABELS, clean_text, load_train, load_validation


class TestLoadedData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train, cls.val = load_train(), load_validation()

    def test_row_counts(self):
        self.assertEqual(len(self.train), 180)
        self.assertEqual(len(self.val), 60)

    def test_class_distribution(self):
        self.assertEqual(Counter(r["label"] for r in self.train), {"ham": 120, "spam": 60})
        self.assertEqual(Counter(r["label"] for r in self.val), {"ham": 40, "spam": 20})

    def test_labels_only_spam_ham(self):
        for r in self.train + self.val:
            self.assertIn(r["label"], LABELS)

    def test_no_empty_texts(self):
        for r in self.train + self.val:
            self.assertTrue(r["text"].strip(), r["message_id"])

    def test_ids_unique_and_disjoint(self):
        tr = [r["message_id"] for r in self.train]
        va = [r["message_id"] for r in self.val]
        self.assertEqual(len(set(tr)), len(tr))
        self.assertEqual(len(set(va)), len(va))
        self.assertFalse(set(tr) & set(va), "te same wiadomości w train i validation")


class TestCleanText(unittest.TestCase):
    def test_url_replaced_with_token(self):
        out = clean_text("Visit HTTP://Example.com/offer?id=1 NOW!").split()
        self.assertIn("url", out)
        self.assertIn("now", out)
        self.assertNotIn("http", out)
        self.assertNotIn("example", out)

    def test_email_replaced_with_token(self):
        out = clean_text("Write to John.Doe+x@mail.example.org today").split()
        self.assertIn("email", out)
        self.assertNotIn("john", out)

    def test_lowercase_and_no_special_chars(self):
        out = clean_text("FREE $$$ Money!!! -- 100% __guaranteed__")
        self.assertEqual(out, out.lower())
        self.assertRegex(out, r"^[\w ]*$")
        self.assertNotIn("_", out)
        self.assertEqual(out.split(), ["free", "money", "100", "guaranteed"])
