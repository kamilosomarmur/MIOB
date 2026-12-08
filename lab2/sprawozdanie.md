Aplikacja Antigravity
Na początku korzystałem z Claude Opus 4.6 (Thinking) - Default, ale wyczerpałem limit więc na koniec drugiego przełączyłem się na Gemini 3.8 Flash (High) - Default
Link do repozytorium: https://github.com/kamilosomarmur/MIOB.git

1. Prototyp jest klasyfikatorem spamu, otrzymuje dane z pliku csv i zwraca etykietę spam lub ham. Model dostaje tylko kolumnę text (temat i treść wiadomości). message_id służy do połączenia przewidywania z właściwą wiadomością, a label jest potrzebny tylko przy uczeniu i ocenie. Prototyp ma sprawdzić, czy na podstawie samych słów da się odróżnić spam od prawidłowej poczty. Działa lokalnie, nie łączy się ze skrzynką i niczego nie usuwa.
2. Przygotowanie danych: należało wyczyścić wiadomości tzn. zamienić duże litery na małe, usunąć urle, adresy email, znaki specjalne itp. Wybrano metodę reprezentacji TF-IDF i model Multinomial Naive Bayes - dobrze sprawdza się na małych zbiorach danych. Porównując Naive Bayes vs Regresja Logistyczna, na zbiorze walidacyjnym (60 wiadomości, w tym 20 spamów) Naive Bayes miał wyższe accuracy, recall i F1. Precision obu modeli była taka sama (100%): żaden model nie oznaczył prawidłowej wiadomości jako spam. Cała różnica to 2 spamy: Naive Bayes wykrył 14 z 20, regresja logistyczna 12 z 20. Przy tak małym zbiorze to słaba przewaga. Porównanie zrobiono na danych walidacyjnych, więc wynik Naive Bayes nie jest już w pełni niezależną oceną. Traktuję go jako wskazówkę, nie jako dowód.
Cecha	Naive Bayes	Regresja Logistyczna
Accuracy	90.0%	86.7%
Precision	100.0%	100.0%
Recall	70.0%	60.0%
F1-score	82.4%	75.0%
3. 	Czyszczenie tekstu
Wejście: kolumna text z train.csv i validation.csv. Oryginalne pliki zostają bez zmian.
Co robi: zamienia litery na małe, usuwa URL-e, adresy e-mail, encje HTML i znaki inne niż litery, dzieli tekst na słowa i usuwa stop-words.
Wyjście: oczyszczony tekst każdej wiadomości razem z jej message_id.
Co zachować: reguły czyszczenia. Każda nowa wiadomość musi przejść dokładnie te same kroki.
Dopasowanie TF-IDF (tylko na train.csv)
Wejście: oczyszczone teksty z train.csv.
Co robi: buduje słownik, liczy wagi IDF i zamienia każdą wiadomość treningową na wektor liczb.
Wyjście: dopasowany wektoryzator (słownik i wagi IDF) oraz wektory wiadomości treningowych.
Co zachować: wektoryzator. Bez niego nowej wiadomości nie da się zamienić na wektor z tymi samymi słowami w tych samych miejscach.
Uczenie Naive Bayes
Wejście: wektory wiadomości treningowych z kroku 2 i etykiety label z train.csv.
Wyjście: wytrenowany model, czyli prawdopodobieństwo każdej klasy i słów w każdej klasie.
Co zachować: model, potrzebny do klasyfikowania nowych wiadomości.
Klasyfikacja wiadomości z validation.csv
Wejście: oczyszczone teksty z validation.csv (bez etykiet), wektoryzator z kroku 2 (używany tylko do zamiany tekstu na wektory, bez ponownego dopasowania) i model z kroku 3.
Wyjście: przewidywana etykieta dla każdej z 60 wiadomości, zapisana z jej message_id.
Co zachować: przewidywania, potrzebne do oceny i analizy błędów.
Ocena jakości
Wejście: przewidywania z kroku 4 i prawdziwe etykiety z validation.csv, połączone po message_id.
Wyjście: macierz pomyłek (TP, TN, FP, FN), miary accuracy, precision, recall i F1 oraz lista błędnie sklasyfikowanych wiadomości.
Co zachować: wyniki i listę błędów. Na nich opiera się sekcja 5.
4. Dane do oceny to plik validation.csv, dla każdej wiadomości porównujemy przewidywaną etykietę z tą prawdziwą.

Miara	Co pokazuje?
Accuracy	Ogólny procent poprawnych klasyfikacji
Precision (spam)	Spośród wiadomości oznaczonych jako spam — ile faktycznie jest spamem? Niska precision → ważna poczta trafia do spamu
Recall (spam)	Spośród prawdziwego spamu — ile model wykrył? Niski recall → spam prześlizguje się do skrzynki
F1-score	Średnia harmoniczna precision i recall — równowaga między nimi
5. Podobne wiadomości w zbiorze treningowym i walidacyjnym. Dokumentacja podaje, że wspólnych wątków nie sprawdzono w pełni. Sprawdzę to, szukając w obu zbiorach tych samych tematów, odpowiedzi w tym samym wątku i tych samych prefiksów list dyskusyjnych, na przykład ILUG czy Spambayes. Danych o nadawcy nie ma, więc porównuję tylko tekst. Jeśli takich wiadomości jest dużo, wynik na zbiorze walidacyjnym może być zawyżony i zapiszę to jako ograniczenie oceny.

Wpływ usuwania stop-words. Nie wiem, czy ten krok pomaga. Porównam wyniki z nim i bez niego na danych treningowych, używając walidacji krzyżowej, żeby nie dobierać ustawień pod zbiór walidacyjny. Jeśli bez usuwania stop-words wyniki są lepsze, zrezygnuję z tego kroku.

Mały zbiór treningowy. W małej próbie model miał 100 procent trafień na danych treningowych i 90 procent na walidacyjnych, więc częściowo zapamiętuje dane treningowe. W takim przypadku zwiększę wygładzanie w Naive Bayes, dobierając jego siłę na danych treningowych, a nie na walidacyjnych.

Spam w innych językach. W małej próbie model przeoczył spam po francusku, bo uczył się głównie na angielskich słowach. Sprawdzę, ile spamu nie jest po angielsku. Jeśli takich wiadomości jest więcej, trzeba dodać do uczenia przykłady w tych językach.

Uczenie się formatu zamiast treści. Najsilniejszymi sygnałami prawidłowej poczty okazały się słowa date i url. Pochodzą z linii nagłówkowych w wiadomościach z kanałów z artykułami. Policzę, ile prawidłowych wiadomości ma takie linie. Jeśli jest ich dużo, usunę je przy czyszczeniu tekstu i porównam wyniki.

Historyczne dane. Wiadomości pochodzą z 2003 roku, a dzisiejszy spam wygląda inaczej. Na tym zbiorze nie da się tego sprawdzić, więc zapisuję to jako ograniczenie. Do oceny na współczesnej poczcie potrzebne byłyby nowsze dane.

Proporcje klas. W zbiorze na dwie prawidłowe wiadomości przypada jeden spam, ale te proporcje ustalono na potrzeby zajęć i nie odpowiadają prawdziwej skrzynce. Sprawdzę, czy model częściej przepuszcza spam, niż oznacza prawidłowe wiadomości jako spam. Jeśli tak, obniżę próg, od którego wiadomość uznajemy za spam, i sprawdzę, czy nie rośnie liczba prawidłowych wiadomości błędnie oznaczonych jako spam.