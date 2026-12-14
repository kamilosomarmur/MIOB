# Sprawozdanie – Lab 5: rozpoznawanie odręcznie zapisanych cyfr

- **Repozytorium:** https://github.com/kamilosomarmur/MIOB (folder `lab5/`)
- **Aplikacja agenta:** Claude (aplikacja desktopowa, praca na folderze z danymi + środowisko robocze agenta)
- **Model językowy:** Claude Opus 5.5
- **Poziom rozumowania:** Medium

## 1. Podejście i porównanie z alternatywą

**Dane** (`data/manifest.json`): zbiór UCI *Optical Recognition of Handwritten Digits* (CC BY 4.0). Do train trafiło 60 obrazów na cyfrę (600), a do validation 20 na cyfrę (200), wszystkie z `optdigits.tra`. Test to 20 obrazów na cyfrę (200) z `optdigits.tes`, czyli od innych autorów pisma. Obrazy to PNG 8×8 w skali szarości (piksel = round(wartość · 255 / 16)). Dostarczonych obrazów, etykiet ani podziału nie zmieniano. `python -m src.data` sprawdza je z sumami SHA-256 z manifestu i potwierdza 1000 zgodnych obrazów (`results/selection_report.json`, pole `data_check`).

**Model** (`config.json`, `models/metadata.json`): `Pipeline` scikit-learn: obraz 8×8 → wektor 64 wartości → dzielenie przez 255 (zakres 0–1) → SVM z jądrem RBF (`C=3`, `gamma="scale"`). Skalowanie jest częścią zapisanego modelu, więc `predict.py` przygotowuje obraz dokładnie tak samo jak przy uczeniu. Model końcowy uczono na train + validation (600 + 200 obrazów). Trafność na danych uczących wynosi 0,9975, a model ma 425 wektorów nośnych.

**Wybór modelu** (`src/select_model.py`, `results/selection_report.json`): 5-krotna stratyfikowana CV wyłącznie na train. Siatka obejmowała 20 ustawień SVM (`C` ∈ {1, 3, 10, 30, 100} × `gamma` ∈ {scale, 0,01, 0,03, 0,1}) i 8 ustawień kNN (`k` ∈ {1, 3, 5, 7} × wagi {uniform, distance}), razem 28 ustawień. Reguła z `config.json` brzmi: najwyższa średnia trafność CV, a przy remisie prostszy model lub mniejsze `C`. Validation służyła tylko do potwierdzenia wyboru.

| Model | CV na train (średnia ± odch.) | Validation |
|---|---|---|
| dummy (najczęstsza klasa) | 0,100 ± 0,000 | 0,100 |
| regresja logistyczna | 0,940 ± 0,010 | 0,945 |
| las losowy (300 drzew) | 0,945 ± 0,021 | 0,935 |
| kNN (`k=5`, uniform) – najlepsze ustawienie kNN | 0,962 ± 0,008 | 0,960 (8 błędów) |
| **SVM RBF (`C=3`, `gamma="scale"`)** – wybrany | **0,968 ± 0,003** | 0,960 (8 błędów) |

**Porównanie z alternatywą – kNN.** kNN był najbliższym konkurentem, bo również działa wprost na pikselach i nie wymaga uczenia wag. W CV przegrał nieznacznie średnią (0,962 wobec 0,968) i wyraźniej stabilnością. Odchylenie między foldami wyniosło u niego 0,008, a u SVM 0,003 (foldy SVM: 0,975 / 0,967 / 0,967 / 0,967 / 0,967; foldy kNN: 0,958 / 0,975 / 0,967 / 0,950 / 0,958). Na validation oba zrobiły po 8 błędów, więc to nie validation rozstrzygnęła wybór. Za SVM przemawiało też to, że kNN trzyma cały zbiór uczący i jest wrażliwszy na pojedyncze nietypowe przykłady. SVM opiera decyzję na marginesie i, przy obrazach już wyrównanych, nie potrzebuje dodatkowych przekształceń. Mała sieć konwolucyjna nie była porównywana. Przy 600 obrazach 8×8 i wynikach modeli bazowych na poziomie ~94–96% wymagałaby wielu dodatkowych ustawień i zależności od PyTorch, a jej główna zaleta, odporność na przesunięcia, ma tu małe znaczenie.

**Procedura chroniąca test:**
1. Wybór ustawień tylko w CV na train, validation tylko do potwierdzenia.
2. `config.json` (model, ustawienia, dane do uczenia końcowego i **kryterium przyjęcia: trafność na teście ≥ 0,95**) zamrożono sumą SHA-256 w `results/freeze.json` (2026-12-07 20:12:19 UTC) przed oceną na teście (`results/test_metrics.json`: `evaluated_utc` 20:13:27 UTC). `src/evaluate.py` odmawia działania, jeśli konfiguracja się zmieniła. Uzgodniony plan zakładał zamrożenie commitem w git. Suma kontrolna dowodzi tylko, że plik się nie zmienił, a nie kiedy go zapisano.
3. Jedna ocena na teście, bez późniejszych zmian modelu.

## 2. Współpraca z agentem

Praca przebiegała w trzech etapach:
1. **Analiza i propozycja.** Agent przeczytał polecenie i opis danych, sprawdził dane i policzył modele bazowe tylko na train/validation. Potem przedstawił propozycję, którą omówiliśmy.
2. **Realizacja.** Agent pisał kod etapami: dane → wybór modelu → uczenie i `predict` → ocena → testy. Każdy etap kończył się uruchomieniem i sprawdzeniem wyniku.
3. **Weryfikacja.** `pytest` i odtworzenie od zera w czystym katalogu (`results/reproducibility.md`).

**Zlecenie przekazane agentowi** (`sesje/01-analiza-realizacja-mini-obrona.json`, 2026-12-07 20:10 UTC):

> „dobrze jest ok, przechodzimy do realizacji - chciałbym zebyś sam wszystko instalował”

**Dlaczego zlecenie miało taki zakres.** Zlecenie jest krótkie, bo odwołuje się do propozycji, którą agent przedstawił wcześniej w tej samej sesji. Agent przeanalizował polecenie i dane, a modele bazowe policzył tylko na train/validation (SVM `C=10`: 5 błędów, kNN `k=3`: 7 błędów, na 200 obrazach). Zaproponował plan: `Pipeline` ze skalowaniem /255 i SVM RBF, siatkę `C` × `gamma` wybieraną 5-krotną CV na train, zamrożenie `config.json` commitem w git przed testem, model końcowy na train+validation, jedną ocenę na teście i listę sprawdzeń w `pytest`. Na moją prośbę wyjaśnił potem rozwiązanie krok po kroku i uzasadnił wybór SVM oraz odrzucenie CNN. Słowa „przechodzimy do realizacji” oznaczały więc wykonanie tego uzgodnionego planu, z jego kolejnością kroków i granicą, że test wolno użyć dopiero po zamrożeniu konfiguracji. Druga część zlecenia przekazała agentowi także przygotowanie środowiska.

Zakres okazał się szerszy niż to, co faktycznie ustaliłem. Zaakceptowałem propozycję w całości, więc agent rozstrzygnął sprawy, które propozycja podawała jako przykład lub wariant:
- kryterium przyjęcia ≥ 0,95 (w propozycji z dopiskiem „np.”),
- uczenie końcowe na train+validation (propozycja dopuszczała też sam train),
- regułę rozstrzygania remisu.

W trakcie realizacji agent bez mojej decyzji zastąpił commit w git sumą kontrolną w `results/freeze.json`. Dodał też elementy spoza propozycji: `src/analyze_validation.py`, przedział Wilsona, statyczny test kodu (AST) i pozycję prawdziwej cyfry liczoną z `decision_function`. W oddawanej wersji wszystkie te elementy (razem z `results/freeze.json`) zostają bez zmian. Instalacja pakietów na moim komputerze się nie udała, więc agent uruchomił wszystko w swoim środowisku (zob. niżej).

**Moment, w którym wynik sprawdzenia zmienił decyzję.** Wstępny pomiar na validation (model uczony na train) wskazywał SVM z `C=10`, `gamma="scale"`: 5 błędów na 200 obrazach wobec 7 dla kNN z `k=3`. Pomiar jest w `sesje/01-analiza-realizacja-mini-obrona.json` (2026-12-07). Przy 200 obrazach różnica 2 błędów (1 p.p.) mieści się w przypadkowości, a wybieranie ustawień po wyniku na validation oznaczałoby dopasowanie ich do 200 konkretnych obrazów. Dlatego wybór przeniesiono na 5-krotną CV na train. CV wskazała `C=3` (0,968), a `C=10` dała 0,960. Na validation `C=3` zrobiło 8 błędów, czyli **więcej** niż `C=10`. Mimo to, zgodnie z regułą ustaloną przed sprawdzeniem, wybrano `C=3`, a validation nie zmieniła decyzji.

Drugi przypadek: test statyczny sprawdzający, czy kod uczenia nie nazywa zbioru `"test"`, zgłosił `src/train.py`. Okazało się, że to słowo występuje w zabezpieczeniu `FORBIDDEN_SPLITS = {"test"}`, które odmawia uczenia na teście, a nie w przecieku. Dla `train.py` sprawdzenie statyczne zastąpiono testem zachowania `test_train_refuses_test_split`. Test statyczny objął pozostałe skrypty: `select_model.py`, `predict.py` i `analyze_validation.py` (`tests/test_lab5.py`).

**Ograniczenie środowiska:** agent miał dostęp do mojego komputera przez środowisko Linux z Pythonem 3.10.12 i bez scikit-learn. Instalację pakietów odrzucał tam serwer pośredniczący, bo PyPI nie było na liście dozwolonych adresów. Uczenie, ocenę i sprawdzenia agent wykonał więc w swoim środowisku roboczym (Linux, Python 3.13.18, scikit-learn 1.9.1, `models/metadata.json`), a pliki zapisał z powrotem w folderze projektu.

## 3. Wyniki oceny i omówienie pomyłek

**Test (200 obrazów, inni autorzy pisma):** 198 poprawnie, 2 błędy, trafność **0,990** (95% przedział Wilsona 0,964–0,997), `results/test_metrics.json`. Osiem cyfr rozpoznano 20/20, a cyfry 3 i 7 po 19/20. Oba błędy to przewidziana „9”, więc precyzja dla 9 wynosi 20/22 = 0,909 (`results/confusion_matrix.png`).

| Obraz | Prawda → model | Druga klasa | Miejsce prawdziwej cyfry | Komentarz (`results/errors.png`) |
|---|---|---|---|---|
| `digit-09e2a05d6bd2` | 7 → 9 | 7 | 2. | Górna część siódemki prawie domknięta w pętlę, co przypomina 9. Prawdziwa cyfra tuż za wybraną. |
| `digit-4c5c0534e4b8` | 3 → 9 | 2 | 5. | Górny łuk trójki domknięty, dolna część krótka. Model jest tu wyraźnie zagubiony (prawdziwa cyfra dopiero na 5. miejscu). |

Dwa błędy to za mało, żeby mówić o wzorcu. Dlatego przeanalizowano też 8 błędów na validation dla modelu z tymi samymi ustawieniami, uczonego tylko na train (192/200 = 0,960, przedział Wilsona 0,923–0,980; `results/validation_errors.{json,png}`): 1→7, 1→9, 2→6, 2→9, 3→5, 4→6, 5→9, 8→1. Wnioski z 10 błędów łącznie:
- **„9” przyciąga pomyłki:** w 5 z 10 błędów model wskazał 9 (3 z 8 na validation, 2 z 2 na teście). Pętla u góry i pionowa kreska z prawej występują w kilku cyfrach (1, 2, 3, 5, 7).
- **Błędne obrazy mają nietypowy styl:** „4” narysowana jak „L” (→ 6), „1” z daszkiem (→ 9), pochylona „1” (→ 7), cienka lub przesunięta kreska. Przy 8×8 pikselach różnica często sprowadza się do 1–2 pikseli.
- **Często „prawie” trafienie:** w 6 z 10 błędów prawdziwa cyfra była na 2. miejscu (5 z 8 na validation, 1 z 2 na teście). W pozostałych 4 była dopiero na 4. lub 5. miejscu.

**Wynik niezgodny z oczekiwaniem.** Przed oceną agent przewidział w propozycji spadek na teście, bo test pochodzi od innych autorów pisma (adnotacja w `config.json`). Tymczasem test (0,990) wypadł lepiej niż validation (0,960). Możliwe wyjaśnienia:
1. Przedziały ufności się nakładają (validation 0,923–0,980, test 0,964–0,997). Przy 200 obrazach jeden błąd to 0,5 p.p., a różnica 6 błędów może być przypadkowa.
2. Wynik z validation dotyczy modelu uczonego na 600 obrazach, a test modelu uczonego na 800.
3. Wylosowane 200 obrazów testowych może być „łatwiejsze”.

Nie da się tego rozstrzygnąć na tych danych. Wyniku z testu **nie** użyto do żadnej zmiany modelu. Bezpieczniej przyjąć, że rzeczywista trafność dla nowych autorów leży raczej w przedziale ~0,96–0,99 niż dokładnie na poziomie 0,99.

## 4. Czy rezultat można przyjąć?

**Tak, jako prototyp w ustalonym zakresie:** przygotowane, wycięte znaki 8×8 w formacie zbioru UCI. Dowody:
- trafność na teście od innych autorów 0,990, a dolna granica 95% przedziału 0,964 jest powyżej kryterium 0,95 ustalonego przed testem (`meets_criterion: true`),
- duża przewaga nad modelem trywialnym (0,100) i prostymi modelami (0,935–0,945 na validation),
- konfiguracja zamrożona przed testem (`results/freeze.json`), a sumy SHA-256 `config.json` i `models/model.joblib` są zgodne z `models/metadata.json`,
- 14/14 sprawdzeń `pytest`: dane zgodne z manifestem, `predict.py` działa na samym PNG bez etykiet i odrzuca złe obrazy, model z dysku = model uczony od nowa, przewidywania kompletne i zgodne z metrykami, kod wyboru i uczenia nie korzysta z testu,
- odtworzenie od zera dało identyczny model i przewidywania (`results/reproducibility.md`).

**Ograniczenia:**
- Tylko obrazy 8×8 przygotowane jak w zbiorze UCI. Brak odczytu formularzy, segmentacji, zdjęć z telefonu i innych rozdzielczości (`predict.py` odrzuca takie obrazy z kodem wyjścia 2, zamiast zgadywać).
- Mała próba testowa: 200 obrazów, po 20 na cyfrę. Trafność dla pojedynczej cyfry jest bardzo niepewna.
- Model zawsze zwraca jakąś cyfrę i nie sygnalizuje niepewności. W digitalizacji formularzy warto by odsyłać niepewne znaki do człowieka.
- `model.joblib` jest związany z wersją scikit-learn (1.9.1).

## 5. Niewykonane sprawdzenia

**Stan środowiska.** `requirements.txt` przypina: numpy 2.5.3, pillow 13.0.0, scikit-learn 1.9.1, joblib 1.6.0, matplotlib 3.11.2, pytest 9.1.1. Faktycznie sprawdzono trzy rzeczy:

| Gdzie | Python | Pakiety | Wynik `pytest` |
|---|---|---|---|
| środowisko robocze agenta, 2026-12-07 (uczenie, ocena, odtworzenie od zera) | 3.13.18 | scikit-learn 1.9.1, numpy 2.5.3, Pillow 13.0.0, joblib 1.6.0, matplotlib 3.11.2, pytest 9.1.1 (`models/metadata.json`, `results/reproducibility.md`, wersje odczytane w sesji 01) | 14 passed |
| komputer użytkownika (Windows), 2026-12-07 | 3.12 | scikit-learn 1.8.0, instalacja globalna, **nie** z `requirements.txt` | 14 passed, 3 ostrzeżenia `InconsistentVersionWarning` (model zapisany w 1.9.1) |

Wniosek: `pytest` przeszedł w środowisku o wersjach identycznych z `requirements.txt`, bo plik spisano z wersji tego środowiska. Pakiety były tam jednak preinstalowane, a nie instalowane poleceniem `pip install -r requirements.txt`.

Czego **nie** sprawdzono:
- **Instalacji `pip install -r requirements.txt` na komputerze użytkownika.** Na moim komputerze (Windows, Python 3.12) pakietów z `requirements.txt` nie zainstalowano, a testy z 2026-12-07 działały na instalacji globalnej. Nie wiadomo więc, czy te wersje instalują się na Pythonie 3.12. Dlatego README zaleca Pythona 3.13.
- **Wpływu niezgodności wersji poza testami.** Na 3.12 + scikit-learn 1.8.0 testy porównujące model z dysku z modelem uczonym od nowa i z zapisanymi przewidywaniami przeszły. Nie sprawdzono jednak innych kombinacji wersji, a scikit-learn nie gwarantuje zgodności plików `joblib` między wersjami.
- **Trafności na danych spoza zbioru UCI** (inne skanery, inne przygotowanie znaków) i trafności dla poszczególnych cyfr z wiarygodną precyzją (po 20 obrazów na cyfrę).
- **Zamrożenia konfiguracji commitem w git.** Taki był pierwotny plan, ale w chwili oceny `lab5/` nie był repozytorium. Jedynym dowodem kolejności jest `results/freeze.json`, który powstał tym samym skryptem co reszta wyników.
- **Kalibracji pewności.** Model nie zwraca prawdopodobieństw, więc nie sprawdzono, czy niski margines decyzji pozwala wykrywać błędy.
