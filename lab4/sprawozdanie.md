# Sprawozdanie — Laboratorium 4. Przegląd i odbiór rozwiązania

**Repozytorium:** https://github.com/kamilosomarmur/MIOB (folder `lab4/`)
**Aplikacja agenta:** Claude (aplikacja desktopowa claude.ai, foldery projektu podłączone do sesji)
**Model językowy:** Claude Opus 5.5
**Poziom rozumowania:** Medium

## 1. Cel i oceniany rezultat

Prototyp miał na podstawie plików CSV nauczyć się rozpoznawać spam i zwracać etykietę `spam` lub `ham` dla wiadomości walidacyjnych. Działa wyłącznie lokalnie na plikach, bez połączenia ze skrzynką pocztową. Podejście: czyszczenie tekstu → TF-IDF → Multinomial Naive Bayes, a następnie ocena na `validation.csv` (accuracy oraz precision, recall i F1 dla klasy `spam`). Określona jakość klasyfikacji nie była wymagana.

Najważniejsze uzgodnione zachowania:
1. Wektoryzator i model są dopasowywane wyłącznie na `train.csv`; walidacja służy tylko do oceny.
2. Zapisany model i wektoryzator można wczytać i użyć do przewidywania bez ponownego uczenia.
3. Przewidywania są porównywane z etykietami tych samych wiadomości (`message_id`), a miary odpowiadają faktycznym przewidywaniom.
4. Dane wejściowe pozostają niezmienione.
5. Cały przebieg da się uruchomić według README.

Uzgodnione odstępstwa od planu (opisane w Labie 3): URL-e i adresy e-mail są zamieniane na tokeny `url`/`email` zamiast usuwania; angielskie stop-words bez stemmingu.

Dokumenty źródłowe:
- plan z Labu 2: [`lab2/sprawozdanie.md`](../lab2/sprawozdanie.md) [SPRAWDŹ ścieżkę w repozytorium]
- delegacja z Labu 3: [`lab3/delegacja.md`](../lab3/delegacja.md)
- projekt: [`lab3/`](../lab3/), [`README.md`](../lab3/README.md), [`podsumowanie.md`](../lab3/podsumowanie.md), [`sprawozdanie.md` z Labu 3](../lab3/sprawozdanie.md)
- wyniki: [`results/predictions.csv`](../lab3/results/predictions.csv), [`results/metrics.json`](../lab3/results/metrics.json), [`models/training_info.json`](../lab3/models/training_info.json)

## 2. Ustalenia code review

Przegląd objął kod (`src/`), testy (`tests/`), zapisane pliki modelu i wyników oraz dane. W środowisku agenta nie było scikit-learn, więc zamiast powtarzać testy agent sprawdził zapisane pliki niezależnie: wczytał `.joblib` bez klas sklearn i przeliczył TF-IDF oraz Naive Bayes w numpy z zapisanych wag. Skrypt: [`przeglad/sprawdzenia.py`](przeglad/sprawdzenia.py), wynik: [`przeglad/wynik_sprawdzen.txt`](przeglad/wynik_sprawdzen.txt). Żaden plik w `lab3/` nie został zmieniony.

**Potwierdzone błędy wpływające na wymagane działanie: nie znaleziono.**

Ustalenia:

| # | Ustalenie | Status | Skutek | Podstawa |
|---|---|---|---|---|
| 1 | 6 z 20 spamów walidacyjnych to prawie kopie spamów z train (podobieństwo zbiorów słów 0,69–0,93, np. ten sam list „Seeking Your Partnership”, „Low Price Smokes” / „Discount Smokes”). Model wykrył wszystkie 6; z pozostałych 14 wykrył 8. | potwierdzone (właściwość danych, nie błąd kodu) | Recall 0,70 jest zawyżony; na spamie niepodobnym do treningowego wynosi ok. 0,57. Rozdzielenie zbiorów na poziomie wiadomości jest zachowane (`message_id` rozłączne). Rozstrzyga niewiadomą z planu „podobne wiadomości między train i validation”. | `wynik_sprawdzen.txt`, sekcja E |
| 2 | Testy braku wycieku (`test_train.py`, linie 15 i 28–38) sprawdzają model uczony od nowa w folderze tymczasowym, a nie zapisany `models/vectorizer.joblib`. | luka w testach — zamknięta w przeglądzie | Brak bezpośredniego dowodu, że oddany plik wektoryzatora pochodzi z samego train. Sprawdzone: słownik w pliku (6978 słów) jest identyczny ze słownikiem z samego train; z walidacją miałby 8750; 0 słów tylko z walidacji. | `wynik_sprawdzen.txt`, sekcje C i D |
| 3 | `test_reload.py` porównuje przewidywania wczytanego modelu z `predictions.csv`, czyli sprawdza spójność, nie pochodzenie wyników. | uzupełnione w przeglądzie | Przewidywania przeliczone niezależnie z zapisanych wag zgadzają się z `predictions.csv` w 60/60 — wyniki rzeczywiście pochodzą z zapisanego modelu. | `wynik_sprawdzen.txt`, sekcja D |
| 4 | `test_typical_list_message_is_ham` (`test_train.py`, linie 45–47) klasyfikuje wiadomość z danych treningowych. | słaby test | Przy accuracy 1,0 na train test nie może się nie udać; potwierdza tylko, że uczenie zadziałało. O rozpoznawaniu hamu świadczy walidacja: 40/40 poprawnie, 0 hamów uznanych za spam. | `test_train.py`, `metrics.json` |
| 5 | `requirements.txt` dopuszcza `scikit-learn>=1.4,<2`, a model zapisano w 1.9.1. | nierozstrzygnięte podejrzenie | W innej wersji `.joblib` może się nie wczytać lub wczytać z ostrzeżeniem. Nie sprawdzono (brak sklearn w środowisku agenta). README i `training_info.json` dokumentują wersję. | `requirements.txt`, `training_info.json` |
| 6 | Czystego uruchomienia po usunięciu `models/` i `results/` nie powtórzono (zapisane w Labie 3). | luka w dowodach | Opisane niżej w decyzji. | `lab3/sprawozdanie.md`, „Korekty po rozpoczęciu pracy” |

Sprawdzone i bez zastrzeżeń: `fit_transform` tylko na train (`src/train.py`, linia 28); `predict.py` wczytuje zapisane pliki i nie uczy (linie 32–33); kolejność macierzy pomyłek w `evaluate.py` (`labels=["ham", "spam"]`); `clean_text()` na przypadkach brzegowych (`www.`, adresy e-mail, litery z diakrytykami).

## 3. Zgodność z celem i dowody

| Wymagane zachowanie | Wynik sprawdzenia | Co potwierdza | Czego nie obejmuje |
|---|---|---|---|
| Uczenie oddzielone od oceny | `test_vocabulary_comes_only_from_train`, `test_validation_only_words_not_in_vocabulary` (Lab 3, 19/19 OK); przegląd: słownik zapisanego pliku = słownik z samego train, 0 słów z walidacji | Ani funkcja uczenia, ani oddany plik wektoryzatora nie korzystały z treści walidacji | Podobnych wiadomości w obu zbiorach (ustalenie 1); wyboru NB zamiast regresji logistycznej, dokonanego w Labie 2 na walidacji |
| Ponowne użycie modelu bez uczenia | `test_reloaded_model_reproduces_saved_predictions` (nowy proces, pliki modelu bez zmian); przegląd: przewidywania przeliczone z wag = `predictions.csv` 60/60 | Zapisany model daje te same przewidywania bez uczenia | Innych wersji scikit-learn (ustalenie 5) |
| Porównanie przewidywań z etykietami tych samych wiadomości | `test_one_prediction_per_validation_message`, `test_metrics_match_independent_computation`; przegląd, sekcja B | 60 przewidywań w kolejności i z etykietami `validation.csv`; miary w `metrics.json` wynikają z tych przewidywań | Jakości na innych danych niż ten zbiór |
| Dane niezmienione | `test_csv_checksums_match_manifest`; przegląd, sekcja A | Sumy SHA-256 zgodne z `manifest.json` | — |
| Przebieg według README | `run_all.py` na pustych folderach w Labie 3 + 19/19 testów | Przebieg uczenie → przewidywanie → miary działa w środowisku Windows / Python 3.12 / scikit-learn 1.9.1 | Uruchomienia po usunięciu folderów (ustalenie 6) |

**Kluczowy dowód — brak wycieku walidacji.** TF-IDF uczy się z danych: buduje słownik i wylicza wagi IDF. Gdyby wektoryzator dopasowano także na walidacji, model „znałby” słowa z wiadomości, na których jest oceniany, i wynik oceny byłby zawyżony, chociaż kod działałby bez błędów. Dlatego sprawdzenie porównuje słownik z dwoma wzorcami policzonymi z samych danych: słownik z samego train ma 6978 słów, a z train+walidacja — 8750. Zapisany plik ma dokładnie słownik z samego train i nie zawiera żadnego z 1772 słów występujących tylko w walidacji. Test z Labu 3 potwierdzał to dla funkcji `train()`, a przegląd — dla pliku, który faktycznie jest używany do przewidywań. Razem pozwala to uznać wymaganie za spełnione. Nie wyklucza to jednak, że walidacja zawiera wiadomości bardzo podobne do treningowych (ustalenie 1); to nie jest wyciek w kodzie, ale ogranicza wiarygodność miar.

## 4. Decyzja

**Przyjmuję rozwiązanie w uzgodnionym zakresie** — jako lokalny prototyp działający w środowisku Windows z Pythonem 3.12 i scikit-learn 1.9.1, a nie jako filtr gotowy do obsługi rzeczywistej poczty.

Uzasadnienie: trzy najważniejsze zachowania — rozdzielenie uczenia i oceny, ponowne użycie zapisanego modelu bez uczenia oraz porównanie przewidywań z etykietami tych samych wiadomości — mają po dwa niezależne dowody: testy z Labu 3 oraz sprawdzenia przeglądu, które nie korzystają z kodu projektu do liczenia wyników. Code review nie wykazało błędu blokującego odbiór.

Brak powtórzonego czystego uruchomienia (ustalenie 6) nie blokuje odbioru: `train()` przy każdym uruchomieniu nadpisuje pliki modelu, pierwsze uruchomienie w Labie 3 odbyło się na pustych folderach, a zgodność zapisanego modelu z przewidywaniami została potwierdzona niezależnie.

Ograniczenia, które pozostają:
- recall 0,70 jest zawyżony przez prawie-duplikaty spamu w train i walidacji; na spamie niepodobnym do treningowego wynosi ok. 0,57;
- wybór modelu w Labie 2 zapadł na zbiorze walidacyjnym, więc miary są dodatkowo optymistyczne;
- działanie zapisanego modelu w innej wersji scikit-learn nie zostało sprawdzone (możliwa poprawka: `scikit-learn==1.9.1` w `requirements.txt`);
- zbiór jest mały (60 wiadomości walidacyjnych) i historyczny (2002–2003); wynik nie potwierdza skuteczności na współczesnej poczcie.

