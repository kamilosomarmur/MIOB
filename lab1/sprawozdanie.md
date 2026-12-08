Aplikacja Antigravity
Na początku korzystałem z Claude Opus 4.6 (Thinking) - Default, ale wyczerpałem limit więc w połowie etapu drugiego przełączyłem się na Gemini 3.8 Flash (High) - Default
Link do repozytorium: https://github.com/kamilosomarmur/MIOB.git

1. Oczekiwano wyjaśnienia działania skryptu describe_data.py, instrukcję jego uruchomienia, przedstawienie jednej wiadomości z pliku exercise.csv, wyjaśnienie pól w tym pliku oraz wygenerowania raportu dla pliku excercise.csv i zapisania go w exercise-summary.json.
Na początku poleciłem agentowi przeczytać zadanie i README oraz przygotować środowisko, ale nie generować raportu, nie uruchamiać treningu ani innych eksperymentów. W etapie 1, zanim agent uruchomił skrypt, poprosiłem go o pokazanie jednej wiadomości z pliku exercise.csv i wyjaśnienie znaczenia pól. W samym zadaniu etap 1 dotyczył uruchomienia gotowego skryptu i testu, bez modyfikowania danych lub kodu. W etapie 2 poleciłem zmienić jedną etykietę z "ham" na "spam" i na razie nie uruchamiać skryptu.
2. Wejście to plik exercise.csv. 
Polecenie: python describe_data.py --data data/exercise.csv --out results/exercise-summary.json
Narzędzie: terminal w aplikacji Google Antigravity, wywołanie polecenia przez narzędzie run_command.
Środowisko wykonania: mój komputer z systemem Windows, a nie zdalne środowisko udostępnione przez Antigravity.
Wynik procesu: wygenerowanie raportu do pliku exercise-summary.json
Link: https://github.com/kamilosomarmur/MIOB/blob/main/lab1/exercise-summary.json
Przed zmianą etykiety: skrypt zliczył wystąpienia ham i spam w pliku csv. Ham: 5. Spam: 3.
Po zmianą etykiety: skrypt zliczył wystąpienia ham i spam w pliku csv. Ham: 4. Spam: 4 i to przedstawia raport z linku.
3. Wyjaśniłem linię 19. counts = {"ham": 0, "spam": 0} w skrypcie describe_data.py.
Własne wyjaśnienie: Linia ta tworzy słownik z dwoma kluczami: ham i spam. Każdy z nich ma na początku wartość 0. Później skrypt zwiększa odpowiedni licznik dla kolejnych wiadomości.
Mały przypadek: Zapytałem agenta, co się stanie, gdy zmienimy "ham" na np. "tam" w tej linii kodu. Agent odpowiedział, że skrypt zakończy się błędem, gdy napotka wiadomość z etykietą "ham", ponieważ takiego klucza nie będzie już w słowniku. Odpowiada za to sprawdzenie if row["label"] not in counts i instrukcja raise ValueError(...).
Sposób sprawdzenia: sprawdziłem to, pytając agenta o działanie kodu. Nie zmieniałem tej linii i nie uruchamiałem skryptu po takiej zmianie.
Wniosek: sama linia przygotowuje liczniki, ale jednocześnie klucze słownika są wykorzystywane do sprawdzania dozwolonych etykiet. Zmiana klucza ham na tam bez zmiany pozostałej części kodu spowodowałaby błąd dla danych zawierających etykietę ham.
4. Zleciłem agentowi wykonanie testu poleceniem wskazanym w pliku README, polecenie to: python -m unittest discover -s tests -v.
Test przebiegł pomyślnie i zwrócił wynik: test_cli_writes_expected_counts ... ok
Ran 1 test in 0.503s — OK
Test korzystał z pliku messages.csv, uruchamia na nim skrypt describe_data.py i sprawdza czy w pliku znajdują się dokładnie 3 wiadomości: 2 oznaczone jako ham i 1 oznaczona jako spam.
5. Zmieniono etykietę dla exercise-001 z ham na spam.
Z pojedynczej zmiany etykiety ham na spam wynikało, że liczebności powinny zmienić się z 5 ham i 3 spam na 4 ham i 4 spam.
Wybrałem najpierw zmianę etykiety bez uruchamiania skryptu, ponieważ takie było moje polecenie i chciałem najpierw ograniczyć operację do jednej zmiany. Następnie zleciłem ponowne uruchomienie skryptu, aby raport został wygenerowany na podstawie zmienionego pliku. Odczyt raportu pozwolił sprawdzić zapisane liczebności, a porównanie obu raportów pokazało różnicę między etapem 1 i etapem 2.
Skrypt został uruchomiony dwa razy w etapie 2. Pierwsze uruchomienie zakończyło się poprawnie i zwróciło wynik 4 ham oraz 4 spam, ale agent przestał odpowiadać ponieważ osiągnąłem limit na tym modelu. Dlatego ponowiłem polecenie po zmianie modelu. Drugie uruchomienie również zakończyło się poprawnie, a agent odczytał raport.
Wynik porównania pokazał, że po zmianie etykiety jednej wiadomości raport zawiera 4 ham i 4 spam, zamiast wcześniejszych 5 ham i 3 spam.

6. Czego nie wykonałem w wymaganej kolejności
Nie poprosiłem o wszystkie informacje potrzebne do odbioru przed pierwszym uruchomieniem. Dopiero po wygenerowaniu pierwszego raportu poprosiłem o wskazanie miejsca zapisu, odczytanie zawartości raportu, wskazanie użytych danych i polecenia oraz przedstawienie wyniku testu. Agent przedstawił te informacje w odpowiedzi w kroku 56. Odbiór został więc doprecyzowany po uruchomieniu, a nie przed nim.
W przypadku pytania o zmianę klucza "ham" na "tam" nie podałem własnego przewidywania przed odpowiedzią agenta. Najpierw zapytałem agenta o skutek takiej zmiany, a następnie otrzymałem jego odpowiedź. Wniosek ustalony po fakcie: sama linia przygotowuje liczniki, ale klucze słownika są również wykorzystywane do sprawdzania dozwolonych etykiet. Zmiana klucza ham na tam bez zmiany pozostałej części kodu spowodowałaby błąd dla danych zawierających etykietę ham.
Przed ponownym uruchomieniem skryptu w etapie 2 również nie podałem własnego przewidywania dotyczącego nowych liczebności. Rozumowanie ustalone po fakcie jest takie, że po zmianie jednej etykiety ham na spam, przy pozostawieniu pozostałych wiadomości bez zmian, wynik powinien wynosić 4 ham i 4 spam zamiast wcześniejszych 5 ham i 3 spam. Nie było to przewidywanie sformułowane przeze mnie przed ponownym uruchomieniem skryptu.