# Sprawdzenie odtwarzalności

Data: 2026-12-07. Środowisko: Python 3.13.18, scikit-learn 1.9.1, numpy 2.5.3, Pillow 13.0.0, Linux x86_64.

Procedura: skopiowano `src/`, `tests/` i `data/` do pustego katalogu (bez `config.json`, `models/`, `results/`)
i uruchomiono kolejno `src.data`, `src.select_model`, `src.train`, `src.evaluate`, `pytest`.

| Element | Wynik porównania z oddaną wersją |
|---|---|
| weryfikacja danych (`src.data`) | ok, 1000 obrazów zgodnych z manifestem |
| `config.json` (wybrany model i ustawienia) | identyczny bajt w bajt |
| wyniki walidacji krzyżowej wszystkich 28 ustawień | identyczne |
| `models/model.joblib` (SHA-256) | identyczny |
| `results/test_predictions.csv` | identyczny bajt w bajt |
| `pytest` | 14 passed |
| `results/selection_report.json` | różni się wyłącznie polem `created_utc` |

Wniosek: uczenie i ocena są deterministyczne (stałe `random_state`, SVM bez losowości),
więc wyniki dotyczą dokładnie oddawanego kodu i zapisanego modelu.

Uwaga: plik `model.joblib` należy wczytywać tą samą wersją scikit-learn (zob. `models/metadata.json`).
Na innej wersji bibliotek trzeba uruchomić `src.train` ponownie.

## Sprawdzenie na komputerze użytkownika (Windows)

Data: 2026-12-07. Python 3.12, scikit-learn 1.8.0 (instalacja globalna, nie z `requirements.txt`).
`python -m pytest -q`: **14 passed**, 3 ostrzeżenia `InconsistentVersionWarning` (model zapisany w 1.9.1).
Testy porównujące model z dysku z modelem uczonym od nowa oraz z zapisanymi przewidywaniami przeszły,
więc dla tej pary wersji przewidywania są identyczne. Zalecane środowisko: `requirements.txt`.
