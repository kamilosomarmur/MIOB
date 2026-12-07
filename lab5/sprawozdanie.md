# Sprawozdanie – Lab 5: rozpoznawanie odręcznie zapisanych cyfr

- **Repozytorium:** https://github.com/kamilosomarmur/MIOB (folder `lab5/`)
- **Aplikacja agenta:** Claude (aplikacja desktopowa, praca na folderze z danymi + środowisko robocze agenta)
- **Model językowy:** Claude Opus 5.5
- **Poziom rozumowania:** Medium

## 1. Podejście i najważniejsze decyzje

**Model:** `Pipeline` scikit-learn: obraz 8×8 → 64 wartości → podzielenie przez 255 → SVM z jądrem RBF (`C=3`, `gamma="scale"`).
Skalowanie jest częścią zapisanego modelu, więc `predict.py` przygotowuje obraz dokładnie tak jak przy uczeniu.

**Dlaczego SVM RBF:**
- Danych jest mało (60 obrazów na cyfrę), a obrazy są już wycięte i wyrównane. Wystarczy model działający wprost na pikselach, który tworzy nieliniowe granice i dzięki marginesowi nie przeucza się łatwo.
- Uczenie jest deterministyczne i trwa ułamek sekundy na CPU. Cały model to jeden plik `joblib`.
- W 5-krotnej walidacji krzyżowej na train miał najwyższą średnią trafność i najmniejszy rozrzut (`results/selection_report.json`):

| Model | CV na train (średnia ± odch.) | Validation |
|---|---|---|
| dummy (najczęstsza klasa) | 0,100 | 0,100 |
| regresja logistyczna | 0,940 ± 0,010 | 0,945 |
| las losowy (300 drzew) | 0,945 ± 0,021 | 0,935 |
| kNN (k=5) – najlepsze ustawienie | 0,962 ± 0,008 | 0,960 |
| **SVM RBF (C=3)** – wybrany | **0,968 ± 0,003** | 0,960 |

**Rozważana alternatywa – mała sieć konwolucyjna (CNN):** jej główne zalety, czyli uczenie lokalnych wzorów i odporność na przesunięcia, przy obrazach 8×8, które są już wyrównane, praktycznie nie mają zastosowania. Przy 600 przykładach łatwo się przeucza i wymaga wielu dodatkowych ustawień (architektura, liczba epok, learning rate). Do tego dochodzi zależność od PyTorch i losowość uczenia, a modele bazowe już osiągają ~96%. Najbliższą realną alternatywą był kNN. Przegrał nieznacznie średnią i wyraźniej stabilnością w CV.

**Procedura chroniąca test** (ustalona przed uruchomieniem, zapisana w `src/select_model.py`):
1. Wybór ustawień (siatka 20 ustawień SVM i 8 ustawień kNN) wyłącznie 5-krotną CV na train. Reguła: najwyższa średnia, przy remisie prostszy model.
2. Validation służy tylko do potwierdzenia, nie do ponownego wyboru.
3. `config.json` (model, ustawienia, dane do uczenia końcowego i **kryterium przyjęcia: trafność na teście ≥ 95%**) zamrożony sumą SHA-256 w `results/freeze.json` przed oceną na teście. `evaluate.py` odmawia działania, jeśli konfiguracja się zmieniła.
4. Model końcowy uczony na train+validation (800 obrazów). Validation spełniła już swoją rolę, a więcej danych zwykle pomaga.
5. Jedna ocena na teście.

**Przekształcenia danych:** tylko spłaszczenie i skalowanie /255, identyczne dla wszystkich zbiorów. Dostarczonych obrazów, etykiet ani podziału nie zmieniano. Sprawdza to `python -m src.data` względem sum kontrolnych z `manifest.json`.

## 2. Współpraca z agentem

Praca przebiegała w trzech etapach:
1. **Analiza i propozycja.** Agent przeczytał polecenie i README danych, sprawdził dane i policzył modele bazowe tylko na train/validation. Potem przedstawił propozycję, którą omówiliśmy, w tym uzasadnienie wyboru modelu.
2. **Realizacja.** Agent napisał kod etapami: dane → wybór modelu → uczenie i predict → ocena → testy. Każdy etap zakończył się uruchomieniem i sprawdzeniem wyniku.
3. **Weryfikacja.** Testy `pytest` i odtworzenie od zera w czystym katalogu.

**Moment, w którym wynik sprawdzenia wpłynął na decyzję.** Wstępny pomiar wskazywał SVM z `C=10` (5 błędów na walidacji wobec 7 dla kNN). Przy 200 obrazach taka różnica mieści się w przypadkowości, dlatego wybór przeniesiono na 5-krotną CV. CV wskazała `C=3`, a na walidacji SVM i kNN zremisowały (po 8 błędów). Zgodnie z regułą ustaloną wcześniej o wyborze zdecydowała CV, a nie wynik na walidacji. W przeciwnym razie dobieralibyśmy ustawienia pod 200 konkretnych obrazów.
Drugi przykład: `pytest` zgłosił, że `train.py` zawiera słowo `"test"`. Okazało się, że to zabezpieczenie odmawiające uczenia na teście, a nie przeciek. Statyczne sprawdzenie zastąpiono testem zachowania (`test_train_refuses_test_split`).

**Ograniczenie środowiska:** w środowisku na komputerze z danymi instalacja pakietów była zablokowana (PyPI poza listą dozwolonych adresów). Uczenie, ocenę i sprawdzenia agent wykonał więc w swoim środowisku roboczym (Linux, Python 3.13, scikit-learn 1.9.1), a pliki zapisał z powrotem w folderze projektu.

## 3. Wyniki oceny i omówienie pomyłek

**Test (200 obrazów):** 198 poprawnie, 2 błędy, trafność **99,0%** (95% przedział Wilsona 96,4–99,7%). Kryterium ≥ 95% spełnione (`results/test_metrics.json`). Osiem cyfr rozpoznanych 20/20, cyfry 3 i 7 po 19/20 (`results/confusion_matrix.png`).

| Obraz | Prawda → model | Miejsce prawdziwej cyfry | Komentarz (`results/errors.png`) |
|---|---|---|---|
| `digit-09e2a05d6bd2` | 7 → 9 | 2. | Siódemka z zamkniętą pętlą u góry. Wygląda jak 9, pomyłka zrozumiała. |
| `digit-4c5c0534e4b8` | 3 → 9 | 5. | Górny łuk trójki jest domknięty. Model jest wyraźnie zagubiony (prawdziwa cyfra dopiero 5.). |

Dwa błędy to za mało, żeby mówić o wzorcu. Dlatego przeanalizowano też 8 błędów na walidacji modelu uczonego tylko na train (`results/validation_errors.{json,png}`): 1→7, 1→9, 2→6, 2→9, 3→5, 4→6, 5→9, 8→1. Wnioski:
- **„9” przyciąga pomyłki:** w 4 z 10 wszystkich błędów model wskazał 9. Pionowa kreska z prawej i pętla u góry są wspólne dla kilku cyfr (7, 3, 5, 1).
- Błędne obrazy to głównie **nietypowe style**: znak przesunięty w bok, cienka kreska, „4” narysowana jak „L”, „1” z daszkiem. Przy 8×8 pikselach różnica często sprowadza się do 1–2 pikseli.
- W 5 z 10 przypadków prawdziwa cyfra była na 2. miejscu, więc model zwykle „prawie” trafia.

**Wynik niezgodny z oczekiwaniem.** Przed oceną zakładaliśmy spadek na teście, bo pochodzi od innych autorów pisma (`optdigits.tes`). Tymczasem test (99%) wypadł lepiej niż walidacja (96%). Możliwe wyjaśnienia:
1. Przedziały ufności się nakładają (walidacja 92,3–98,0%, test 96,4–99,7%). Przy 200 obrazach jeden błąd to 0,5 p.p., a różnica 6 błędów może być przypadkowa.
2. Liczba z walidacji dotyczy modelu uczonego na 600 obrazach, a test – modelu uczonego na 800.
3. Wylosowane 200 obrazów testowych może być „łatwiejsze”.

Nie da się tego rozstrzygnąć na tych danych. Wyniku z testu **nie** użyto do żadnej zmiany modelu. Bezpieczniej przyjąć, że rzeczywista trafność na nowych autorach leży raczej w przedziale ~96–99% niż dokładnie 99%.

## 4. Czy rezultat można przyjąć?

**Tak, jako prototyp w ustalonym zakresie:** przygotowane, wycięte znaki 8×8 w formacie zbioru UCI. Dowody:
- trafność na teście od innych autorów 99,0%, dolna granica 95% przedziału ufności 96,4%, kryterium ustalone przed testem spełnione,
- duża przewaga nad modelem trywialnym (10%) i prostymi modelami (94–96%),
- konfiguracja zamrożona przed testem, a kod uczenia nie korzysta z testu (`results/freeze.json`, testy w `tests/test_lab5.py`),
- 14/14 sprawdzeń: dane zgodne z manifestem, `predict.py` działa na samym PNG bez etykiet, model z dysku = model uczony od nowa, przewidywania kompletne i zgodne z modelem,
- pełne odtworzenie od zera daje identyczny model i przewidywania (`results/reproducibility.md`).

**Ograniczenia:**
- Tylko obrazy 8×8 przygotowane jak w zbiorze UCI. Brak odczytu formularzy, segmentacji, zdjęć z telefonu i innych rozdzielczości (`predict.py` odrzuca takie obrazy zamiast zgadywać).
- Mała próba testowa: 200 obrazów, po 20 na cyfrę. Trafność dla pojedynczej cyfry jest bardzo niepewna.
- Model zawsze zwraca jakąś cyfrę i nie sygnalizuje niepewności. W digitalizacji formularzy przydałoby się odsyłanie niepewnych znaków do człowieka.
- `model.joblib` jest związany z wersją scikit-learn.
