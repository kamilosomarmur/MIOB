"""Etap 3: TF-IDF dopasowany tylko na train + Multinomial Naive Bayes; zapis do models/."""
import json
from pathlib import Path

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB

from src.data import ROOT, clean_text, load_train

MODELS_DIR = ROOT / "models"
VECTORIZER_FILE = "vectorizer.joblib"
MODEL_FILE = "model.joblib"
ALPHA = 1.0


def build_vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(preprocessor=clean_text, stop_words="english", ngram_range=(1, 1))


def train(models_dir: Path = MODELS_DIR) -> dict:
    rows = load_train()
    texts = [r["text"] for r in rows]
    labels = [r["label"] for r in rows]

    vectorizer = build_vectorizer()
    X = vectorizer.fit_transform(texts)  # fit wyłącznie na danych treningowych
    model = MultinomialNB(alpha=ALPHA).fit(X, labels)

    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(vectorizer, models_dir / VECTORIZER_FILE)
    joblib.dump(model, models_dir / MODEL_FILE)

    info = {
        "train_messages": len(rows),
        "vocabulary_size": len(vectorizer.vocabulary_),
        "alpha": ALPHA,
        "train_accuracy": float((model.predict(X) == labels).mean()),
        "scikit_learn_version": sklearn.__version__,
    }
    (models_dir / "training_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
