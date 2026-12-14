# Lab 5 – rozpoznawanie odręcznie zapisanych cyfr 8×8

Lokalny prototyp: na podstawie obrazu PNG 8×8 (skala szarości) zwraca cyfrę 0–9.
Model: scikit-learn `Pipeline` = spłaszczenie obrazu do 64 wartości i skalowanie do 0–1, potem SVM z jądrem RBF (`C=3`, `gamma="scale"`).
Działa na CPU, bez płatnych usług i zewnętrznych API.

## Struktura

```
lab5/
├── src/
│   ├── data.py               # wczytanie PNG/CSV, walidacja obrazu 8x8, weryfikacja z manifest.json
│   ├── model.py              # definicja Pipeline (cechy + klasyfikator)
│   ├── select_model.py       # wybór modelu: CV na train + potwierdzenie na validation -> config.json
│   ├── train.py              # uczenie modelu końcowego (train+validation) -> models/
│   ├── predict.py            # PNG -> cyfra (bez etykiet, bez uczenia)
│   ├── evaluate.py           # jednorazowa ocena na teście -> results/
│   └── analyze_validation.py # analiza pomyłek na validation (uzupełnienie)
├── tests/test_lab5.py        # sprawdzenia (pytest)
├── config.json               # zamrożony wybór modelu i kryterium przyjęcia
├── models/                   # model.joblib + metadata.json
├── results/                  # raporty, przewidywania, wykresy, odtwarzalność
├── sesje/                    # zapisy sesji z agentem
├── sprawozdanie.md
└── requirements.txt
```

## Przygotowanie środowiska

Zalecany Python 3.13. Uczenie, ocenę i `pytest` (14/14) wykonano na Pythonie 3.13.18 z wersjami pakietów z `requirements.txt`.
Na Windows sprawdzono też Pythona 3.12 ze scikit-learn 1.8.0 (instalacja globalna, nie z `requirements.txt`): `pytest` 14/14, ale z ostrzeżeniami `InconsistentVersionWarning`, bo model zapisano w 1.9.1.
Nie sprawdzono, czy `pip install -r requirements.txt` działa na Pythonie 3.12.

Windows, PowerShell, w katalogu `lab5/`:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux / macOS (Python 3.13): `python3.13 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`.

`models/model.joblib` wczytuj tą samą wersją scikit-learn co w `requirements.txt`. Przy innej wersji uruchom ponownie `python -m src.train`. Wynik jest deterministyczny.

## Dane

Rozpakuj ZIP z danymi tak, żeby powstał katalog `lab5/data/`:

```
lab5/data/train.csv
lab5/data/validation.csv
lab5/data/test.csv
lab5/data/manifest.json
lab5/data/images/digit-*.png   (1000 plików)
```

Katalog `data/` jest w `.gitignore`. Zgodność danych (sumy SHA-256, liczności, rozłączność zbiorów) sprawdza:

```
python -m src.data
```

## Odtworzenie całości

Wszystkie polecenia uruchamiaj z katalogu `lab5/`:

```
python -m src.data                 # 1. weryfikacja danych z manifest.json
python -m src.select_model         # 2. wybór modelu (tylko train + validation) -> config.json, results/freeze.json
python -m src.train                # 3. model końcowy -> models/model.joblib, models/metadata.json
python -m src.evaluate             # 4. ocena na teście -> results/test_*.{csv,json}, *.png
python -m src.analyze_validation   # 5. (opcjonalnie) analiza pomyłek na validation
python -m pytest -q                # 6. sprawdzenia
```

`evaluate.py` odmawia działania, jeśli `config.json` zmienił się po zamrożeniu albo model nie pochodzi z zamrożonej konfiguracji.

## Użycie modelu

```
python -m src.predict sciezka\do\obrazu.png
7
python -m src.predict a.png b.png        # kilka plików -> "ścieżka<TAB>cyfra"
```

Obraz musi mieć 8×8 pikseli i jeden kanał szarości (tło ciemne, znak jasny). Inny obraz daje komunikat błędu i kod wyjścia 2.

## Wyniki (szczegóły w `sprawozdanie.md`)

| | Wynik |
|---|---|
| Test (200 obrazów, inni autorzy pisma) | **198/200 = 99,0%** (95% CI 96,4–99,7%) |
| Walidacja (ten sam model uczony tylko na train) | 192/200 = 96,0% |
| Pomyłki na teście | 3→9, 7→9 |
| Sprawdzenia | 14/14 (`pytest`), odtworzenie od zera: identyczny model i przewidywania |

Pliki wynikowe: `results/test_predictions.csv`, `results/test_metrics.json`, `results/confusion_matrix.png`, `results/errors.png`, `results/selection_report.json`, `results/validation_errors.{json,png}`, `results/reproducibility.md`.
