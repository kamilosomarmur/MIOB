# Lab 3 — prototyp klasyfikatora spamu (TF-IDF + Multinomial Naive Bayes)

Prototyp realizuje plan z Labu 2. Uczy się na `data/train.csv`, przewiduje etykiety `spam`/`ham` dla `data/validation.csv` i liczy miary jakości. Działa wyłącznie na plikach: nie łączy się ze skrzynką pocztową i niczego nie wysyła ani nie usuwa.

## Wymagania

- Python 3.10+ (sprawdzone na Windows z Pythonem 3.12)
- biblioteki z `requirements.txt`: `scikit-learn`, `joblib` (numpy i scipy instalują się razem z scikit-learn)

## Uruchomienie (Windows, PowerShell)

Wszystkie polecenia uruchamiaj w folderze `lab3/`.

```powershell
cd lab3
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # jeśli PowerShell blokuje skrypt: Set-ExecutionPolicy -Scope Process Bypass
python -m pip install -r requirements.txt

python run_all.py                     # uczenie -> przewidywanie -> miary
python -m unittest discover -s tests -v   # sprawdzenia etapów 1–5
```

Na Linux/macOS aktywacja środowiska to `source .venv/bin/activate`; reszta bez zmian.

### Użycie zapisanego modelu bez ponownego uczenia

```powershell
python -m src.predict                                  # przewidywania dla validation.csv -> results/predictions.csv
python -m src.predict --text "FREE money, click here"  # etykieta pojedynczej wiadomości
python -m src.evaluate                                 # miary z results/predictions.csv
```

Poszczególne etapy można też uruchomić osobno: `python -m src.train`, `python -m src.predict`, `python -m src.evaluate`.

## Przebieg

1. **Dane** (`src/data.py`): wczytanie CSV modułem `csv`; `clean_text()` — małe litery, URL-e → `url`, adresy e-mail → `email`, usunięcie znaków specjalnych.
2. **Uczenie** (`src/train.py`): `TfidfVectorizer` (pojedyncze słowa, angielskie stop-words, `clean_text` jako preprocessor) dopasowany **tylko na train**, `MultinomialNB(alpha=1.0)`.
3. **Przewidywanie** (`src/predict.py`): wczytuje zapisany wektoryzator i model, nie uczy.
4. **Ocena** (`src/evaluate.py`): accuracy oraz precision, recall i F1 dla klasy `spam`, macierz pomyłek, identyfikatory błędnie sklasyfikowanych wiadomości.

## Lokalizacje plików

| Ścieżka | Zawartość |
|---|---|
| `data/` | kopie oryginalnych `train.csv`, `validation.csv`, `manifest.json` (bez zmian; sprawdza to `tests/test_data_integrity.py`) |
| `models/vectorizer.joblib` | wytrenowany wektoryzator TF-IDF (słownik + wagi IDF) |
| `models/model.joblib` | wytrenowany model Naive Bayes |
| `models/training_info.json` | rozmiar słownika, accuracy na train, wersja scikit-learn |
| `results/predictions.csv` | `message_id, label, predicted` dla 60 wiadomości walidacyjnych |
| `results/metrics.json` | miary, macierz pomyłek, przeoczony spam i ham uznany za spam |
| `tests/` | sprawdzenia etapów 1–5 |

## Sprawdzenia

| Test | Co sprawdza |
|---|---|
| `test_data_integrity` | sumy SHA-256 danych zgodne z `manifest.json`; biblioteki się importują |
| `test_data` | 180/60 wiadomości, rozkład klas, etykiety, unikalne i rozłączne `message_id`, działanie `clean_text()` |
| `test_train` | słownik tylko z train (brak wycieku walidacji), zapis plików, oczywisty spam → `spam` |
| `test_predict_eval` | 60 przewidywań zgodnych z walidacją; miary policzone niezależnie = `metrics.json` |
| `test_reload` | model wczytany w nowym procesie daje przewidywania identyczne z zapisanymi, bez zmiany plików modelu |

`test_predict_eval` i `test_reload` wymagają wcześniejszego `python run_all.py` (w przeciwnym razie są pomijane).

## Uwagi

- `.gitattributes` oznacza pliki CSV jako `-text`, żeby git na Windows nie zmienił końców linii (zmieniłoby to sumy kontrolne).
- Pliki modelu zapisane jedną wersją scikit-learn najlepiej wczytywać tą samą wersją (jest w `models/training_info.json`).
