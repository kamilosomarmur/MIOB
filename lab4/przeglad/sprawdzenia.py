"""Lab 4 - niezależne sprawdzenia projektu z Labu 3 (tylko odczyt, niczego nie zapisuje w lab3/).

Uruchomienie (z folderu lab4/):  python przeglad/sprawdzenia.py ../lab3
Działa ze scikit-learn albo bez niego: wtedy pliki .joblib są wczytywane bez klas sklearn,
a TF-IDF i Naive Bayes są przeliczane ręcznie w numpy z zapisanych wag.

Sprawdzenia:
  A. sumy SHA-256 danych vs manifest.json
  B. predictions.csv vs validation.csv (te same wiadomości i etykiety), macierz pomyłek vs metrics.json
  C. słownik odtworzony z samych danych treningowych (bez sklearn) vs training_info.json
  D. ZAPISANE pliki .joblib: parametry, słownik tylko z train, przewidywania przeliczone w numpy vs predictions.csv
  E. podobne wiadomości między train i validation (Jaccard zbiorów słów) i recall bez nich
"""
import csv
import hashlib
import json
import platform
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

LAB = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "lab3").resolve()
sys.path.insert(0, str(LAB))

import numpy as np  # noqa: E402

from src.data import clean_text, load_train, load_validation  # noqa: E402

try:
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
    import sklearn
    SK = sklearn.__version__
except ImportError:  # bez sklearn: lista stop-words z pliku źródłowego biblioteki w .venv projektu
    import importlib.util
    sw = next(LAB.glob(".venv/**/sklearn/feature_extraction/_stop_words.py"))
    spec = importlib.util.spec_from_file_location("sw", sw)
    mod_sw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod_sw)
    ENGLISH_STOP_WORDS = mod_sw.ENGLISH_STOP_WORDS
    SK = None

print(f"Data: {datetime.now().astimezone():%Y-%m-%d %H:%M %Z}  Python {platform.python_version()}  numpy {np.__version__}  "
      f"scikit-learn {SK or 'brak (pliki .joblib czytane bez sklearn)'}")
print(f"Projekt: {LAB.name}/\n")

train, val = load_train(), load_validation()

print("== A. Integralność danych")
manifest = json.loads((LAB / "data/manifest.json").read_text(encoding="utf-8"))
for name in ("train.csv", "validation.csv"):
    ok = hashlib.sha256((LAB / "data" / name).read_bytes()).hexdigest() == manifest["files"][name]["sha256"]
    print(f"{name}: SHA-256 zgodna z manifest.json: {ok}")

print("\n== B. Przewidywania vs etykiety tych samych wiadomości")
with open(LAB / "results/predictions.csv", encoding="utf-8", newline="") as f:
    preds = list(csv.DictReader(f))
print("liczba przewidywań:", len(preds))
print("te same message_id w tej samej kolejności:", [p["message_id"] for p in preds] == [r["message_id"] for r in val])
print("te same etykiety:", [p["label"] for p in preds] == [r["label"] for r in val])
cm = Counter((p["label"], p["predicted"]) for p in preds)
tp, fn, fp, tn = cm[("spam", "spam")], cm[("spam", "ham")], cm[("ham", "spam")], cm[("ham", "ham")]
metrics = json.loads((LAB / "results/metrics.json").read_text(encoding="utf-8"))
print(f"macierz pomyłek z predictions.csv: TN={tn} FP={fp} FN={fn} TP={tp}")
print("zgodna z metrics.json:", metrics["confusion_matrix"] ==
      {"tn_ham_as_ham": tn, "fp_ham_as_spam": fp, "fn_spam_as_ham": fn, "tp_spam_as_spam": tp})

print("\n== C. Słownik odtworzony bez sklearn")
TOKEN = re.compile(r"(?u)\b\w\w+\b")  # domyślny token_pattern TfidfVectorizer


def analyze(text):
    return [w for w in TOKEN.findall(clean_text(text)) if w not in ENGLISH_STOP_WORDS]


voc_train = {w for r in train for w in analyze(r["text"])}
voc_all = voc_train | {w for r in val for w in analyze(r["text"])}
info = json.loads((LAB / "models/training_info.json").read_text(encoding="utf-8"))
print(f"słownik z samego train: {len(voc_train)}  z train+validation: {len(voc_all)}  "
      f"training_info.json: {info['vocabulary_size']}")

print("\n== D. Zapisane pliki modelu")
if SK:
    import joblib
    vec, model = joblib.load(LAB / "models/vectorizer.joblib"), joblib.load(LAB / "models/model.joblib")
else:
    sys.path.insert(1, str(next(LAB.glob(".venv/**/site-packages"))))  # czysto pythonowy joblib z .venv
    import joblib.numpy_pickle as jnp

    class _Stub:
        def __setstate__(self, state):
            self.__dict__.update(state)

    _stubs, _orig = {}, jnp.NumpyUnpickler.find_class

    def _find_class(self, module, name):
        if module.startswith("sklearn"):
            return _stubs.setdefault((module, name), type(name, (_Stub,), {}))
        return _orig(self, module, name)

    jnp.NumpyUnpickler.find_class = _find_class
    vec, model = jnp.load(LAB / "models/vectorizer.joblib"), jnp.load(LAB / "models/model.joblib")

params = {k: vec.__dict__.get(k) for k in ("stop_words", "ngram_range", "norm", "use_idf", "smooth_idf",
                                            "sublinear_tf", "min_df", "max_df")}
print("klasy:", type(vec).__name__, type(model).__name__)
print("parametry wektoryzatora:", params)
print("preprocessor:", f"{vec.preprocessor.__module__}.{vec.preprocessor.__name__}")
print("model:", {k: model.__dict__.get(k) for k in ("alpha", "fit_prior")},
      "liczebności klas w uczeniu:", dict(zip(map(str, model.classes_), model.class_count_.tolist())))
print("słownik w pliku == słownik z samego train:", set(vec.vocabulary_) == voc_train)
print("słowa występujące tylko w walidacji, obecne w słowniku pliku:", len((voc_all - voc_train) & set(vec.vocabulary_)))

voc, idf = vec.vocabulary_, vec._tfidf.idf_
classes = [str(c) for c in model.classes_]


def predict(rows):
    X = np.zeros((len(rows), len(voc)))
    for i, r in enumerate(rows):
        for w, k in Counter(analyze(r["text"])).items():
            if w in voc:
                X[i, voc[w]] = k
    X = X * idf
    n = np.linalg.norm(X, axis=1, keepdims=True)
    n[n == 0] = 1
    scores = (X / n) @ model.feature_log_prob_.T + model.class_log_prior_
    return [classes[j] for j in scores.argmax(1)]


mine = predict(val)
same = sum(a == p["predicted"] for a, p in zip(mine, preds))
print(f"przewidywania przeliczone w numpy z zapisanych wag == predictions.csv: {same}/{len(preds)}")
print("accuracy na train (z zapisanego modelu):", np.mean([a == r["label"] for a, r in zip(predict(train), train)]))

print("\n== E. Podobne wiadomości między train i validation")
sets_train = [(r, set(analyze(r["text"]))) for r in train]
near = []
for r in val:
    s = set(analyze(r["text"]))
    best = max(((len(s & t) / len(s | t) if s | t else 0.0, q["message_id"], q["label"]) for q, t in sets_train))
    if best[0] >= 0.5:
        near.append((r, best))
pred_by_id = {p["message_id"]: p["predicted"] for p in preds}
print("pary o podobieństwie Jaccarda >= 0.5:", len(near))
for r, (j, tid, tlab) in sorted(near, key=lambda x: -x[1][0]):
    print(f"  {j:.2f}  val {r['message_id']} ({r['label']}, przewidziano {pred_by_id[r['message_id']]})"
          f"  ~ train {tid} ({tlab})")
near_ids = {r["message_id"] for r, _ in near}
rest = [r for r in val if r["label"] == "spam" and r["message_id"] not in near_ids]
hit = sum(pred_by_id[r["message_id"]] == "spam" for r in rest)
print(f"recall spamu bez prawie-duplikatów: {hit}/{len(rest)} = {hit / len(rest):.2f} (z nimi: {tp}/{tp + fn} = {tp / (tp + fn):.2f})")
