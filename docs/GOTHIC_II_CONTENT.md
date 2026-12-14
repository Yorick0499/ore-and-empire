# Gothic II: Noc Kruka — katalog i wyprawa mieszkańca

Zakres bieżącej paczki. Zakres integracji #32 pozostaje częściowy w stosunku do wszystkich mechanik oryginału. [Indeks Gothicpedii](https://gothic.fandom.com/pl/wiki/Lista_kod%C3%B3w_do_Gothic_II%3A_Noc_Kruka?oldid=587356), rewizja 587356, jest punktem odniesienia tożsamości, nie dowodem kompletności całej oryginalnej gry. Postać pozostaje mieszkańcem, a kampania jest własną adaptacją MMORPG. Nie kopiujemy dialogów ani opisów zadań Bezimiennego.

## Co działa

| Zakres | Stan tego etapu |
|---|---|
| Katalog źródłowy | 877 tożsamości przedmiotów, 85 kodów stworzeń, 352 kodów NPC, 35 punktów podróży; stronicowany podgląd z odnośnikami |
| Parametry | 810 pozycji z jednoznacznymi faktami liczbowymi/efektami (paczka NK v3); 201 wzorów obsługiwanych przez zwykłego kupca, z bramkami |
| Ilustracje przedmiotów | 869 przypisań źródłowych (6 przejrzanych wyjątków w rejestrze przeglądu); 8 archiwalnych wariantów ma jawne ilustracje kategorii |
| Opisy przedmiotów | 877 autorskich polskich opisów kart katalogu i kupca opartych wyłącznie na zweryfikowanych faktach, bez kopiowania prozy wiki |
| Wyprawy | 67 populacji polowań w 9 grupach, 8 nowych bossów; istniejący Feomathar pozostaje smokiem ognia |
| Kampania | 15 nowych kontraktów mieszkańca, rozdziały 9–10, połączonych z 8 zadaniami pierwszej wyprawy Jarkendaru |
| Ekwipunek | Broń, pancerze, zwykłe ozdoby, amunicja, osobny slot pasa, 6 połączeń pasa z pancerzem oraz 3 komplety ozdób Jarkendaru (wojownika, kapłana, uzdrowiciela) |
| Zasoby | Działające jednorazowe/percentowe odnowienie zdrowia i many, bez sztucznego przyznawania trwałych atrybutów |
| Magia | Dwa własne wzory VI kręgu: Deszcz Ognia i Grom, runy i zwoje; balans i działanie na jednego przeciwnika są adaptacją |

Modele testowe, przyzwane istoty i specjalne warianty mają jawne role. Nie tworzymy 352 botów z listy NPC; populacja domyślna pozostaje 250, z dotychczasowym harmonogramem. Zdjęcia lokacji i części potworów mogą być wspólną ilustracją regionu/gatunku. Manifest wskazuje dokładne pliki, rewizje stron, sposób dopasowania, skróty, rozmiary i źródło praw; brak deklaracji nowej licencji na cudzą grafikę.

## Droga gracza

Po upływie 48 godzin od globalnego połączenia możesz otworzyć portal. Zadanie „Droga za portal” wymaga poziomu 10 i drugiej rangi własnej gildii. Pierwsze zlecenia NK zaczynają się od 25: zwiad, dostawy, Poszukiwacze i tablice; ścieżka Jarkendaru prowadzi do Kruka. Odbudowa ochrony i cztery smoki otwierają przygotowanie statku. Nowy kontrakt rejsu wymaga trzeciej rangi własnej gildii. Po jego wykonaniu dostępne są Irdorath, Feodaron, Archol i Smok Ożywieniec. Lokacje sprawdzają poziom, region, portal i odpowiednie odebrane zadanie. Osobisty finał nie resetuje świata ani nie powtarza globalnego połączenia. Dostęp nie zależy od premium.

Źródłowe ceny w złocie i liczby oryginału są oddzielone od cen w rudzie oraz balansu przeglądarkowego. Oryginalne tożsamości NK działają dopiero po Barierze; pancerze frakcyjne dodatkowo wymagają właściwego członkostwa/rangi. Nowe wzory nie przejmują istniejących egzemplarzy o tej samej nazwie. Przedmioty z nieobsługiwanymi efektami pozostają referencyjne, poza zwykłym handlem i pulą łupu.

## Instalacja i odtwarzanie danych

Jedną ze zmian wprowadzanych przez `python manage.py migrate` jest 0052: dopisanie kategorii pasa i rozszerzenie ograniczenia slotów, bez usuwania dorobku. Następnie `python manage.py seed_khorinis`; zwykły launcher robi to dla otwartego Khorinis. Seeder dodaje brakujące definicje i aktualizuje nietknięte wpisy v1 do paczki NK v2 (z zachowaniem zmian operatora i przyjętych snapshotów zadań). Paczka NK v2 jest niezależna od G1.

Powtarzalna integracja używa publicznego API MediaWiki wyłącznie podczas prac nad danymi:

```sh
python scripts/cache_gothic2_sources.py --cache /tmp/ore32-source --images
python scripts/build_gothic2_catalog.py --cache /tmp/ore32-source
```

Pierwszy skrypt przypina rewizje i waliduje pobrane ilustracje; cache artykułów musi pozostać poza repozytorium. Builder działa offline. Ilustracje świata publikuje funkcja `scripts.build_gothic2_world_art.publish(cache, root)`. Przejrzane wyjątki NK i ich rewizje są w `gothic2-reviewed-variants.json`; niejednoznaczne liczby pozostają niezweryfikowane. Aktualizacja źródłowych faktów wymaga przeglądu i nowej wersji paczki, nie cichego zastępowania istniejącego hasha.

## Weryfikacja i granice

[Raport zakresu, testów i GUI](reports/gothic2-nk-content-2026-11-12.json). Organiczny wojownik bez grantów postaci ukończył Kolonię, Jarkendar i wyprawę NK: poziom 58, około 30,81 h czasu świata, w tym 223,3 min modelowych operacji. Regeneracja i timery są symulowane zgodnie z usługami gry; globalne zwycięstwo wspólnoty jest osobną fiksturą. To strategia znająca cele, bez konkurencji PvP/rynku, nie obietnica czasu człowieka ani ukończenia wszystkich rang.

Oddzielne przypadki sprawdzają płatne wyposażenie maga Ognia, maga Wody i łucznika oraz pięć przygotowanych frakcji botów. Szybkie kontrakty są w `simulate_release --suite quick`, przejścia w `campaign`, tempo w `pacing`; nie trzeba uruchamiać całego audytu przy każdej zmianie.

#32 obejmuje odłożone efekty specjalne, trwałe mikstury, przyzwania, przemiany, teleporty i oryginalne interakcje NPC. #128 jest ukończone. Macierz rozszerzona po wydaniu obejmuje jedenaście organicznych dróg z różnymi buildami i frakcjami do rangi 8, finału NK i pierwszych regionalnych wart. Długoterminowa gospodarka i ocena satysfakcji pozostają w backlogu #9. [Poradnik i metoda](BUILD_PLAYTHROUGHS.md) · [Weryfikacja 25 XI](SOLO_PLAYTEST.md#weryfikacja-25-xi).

Końcowa krótka próba 250 botów (125+125), połączenie i sesje: 126 żądań HTTP, 0 błędów HTTP/decyzji, szczyt 75,53 MiB RAM, p95 HTTP155,87 ms, CPU39,85% jednego rdzenia. To pomiar lokalny przez 20 s po rozgrzaniu, nie gwarancja hostingu ani wynik wielodniowej gospodarki.

## Paczka NK v3 — komplety ozdób Jarkendaru (grudzień 2026)

Wersja **3** katalogu `gothic2-items.json` aktywuje **3 komplety ozdób Budowniczych z Jarkendaru** (9 przedmiotów, łączna liczba aktywnych wzorów kupca wzrosła ze **192 do 201**; wszystkie 9 pozycji miało już zweryfikowane ilustracje źródłowe `code-matched-infobox` i zostały przypięte w `gothic2-reviewed-variants.json`):

- **Komplet wojownika** (`g2nk-itam_addon_str`, `g2nk-itri_addon_str_01`, `g2nk-itri_addon_str_02`): bazowo +10 / +5 / +5 ochrony przed bronią, premia zestawu +5 za 2 różne elementy i +20 za 3 różne elementy (łącznie +40 ochrony przed bronią).
- **Komplet kapłana** (`g2nk-itam_addon_mana`, `g2nk-itri_addon_mana_01`, `g2nk-itri_addon_mana_02`): bazowo +10 / +5 / +5 many, premia zestawu +5 za 2 różne elementy i +20 za 3 różne elementy (łącznie +40 many).
- **Komplet uzdrowiciela** (`g2nk-itam_addon_health`, `g2nk-itri_addon_health_01`, `g2nk-itri_addon_health_02`): bazowo +40 / +20 / +20 życia, premia zestawu +20 za 2 różne elementy i +80 za 3 różne elementy (łącznie +160 życia).

Wszystkie 9 pozycji podlega bramce `jarkendar` (po upadku Bariery i zadaniu „Droga za portal”) oraz wymogowi poziomu 15. Premie kompletów liczą wyłącznie **unikalne klucze katalogowe** (dwa identyczne pierścienie `01` nie uruchamiają premii 2/3), są uwzględniane w `stats_for`, `compare_equipment`, widoku ekwipunku i porównania, retencji plecaka, popycie rynkowym oraz wyborze slotu pierścienia przez boty. Aktualizacja z paczek v1/v2 do v3 zachowuje ręczne korekty operatora.

## Uzupełnienie paczki NK v2 — grudzień 2026

Rozszerzenie parsera `gothic2_sources.py` o jednoznaczne rozpoznawanie zakładek `Podnazwa` (`GII:NK` / `Gothic II`), szablonów `Trofeum`/`Księga`/`Przepis`, zakresów kodów oraz 10 przejrzanych wariantów wielotypowych w `gothic2-reviewed-variants.json` podniosło liczbę zweryfikowanych faktów z **602 do 810 / 877**, a liczbę aktywnych wzorów kupca ze **167 do 192** (+25 klasycznych broni i pierścieni NK: m.in. *Miecz paladyna*, *Długi miecz*, *Inkwizytor*, *Kruczy dziób*, *Łuk dębowy*, *Kusza myśliwska*, *Pierścień zręczności*, *Pierścień żywotności*, *Pierścień gwiezdnej mocy*, *Pierścień wiecznych zwycięstw*, *Pierścień nietykalności*). Wszystkie 877 wpisów otrzymało autorskie polskie opisy w `characters/gothic2_descriptions.py`, a 3 warianty przedmiotów fabularnych (*Złoty talerz* i dwa fragmenty *Ozdobnego pierścienia*) zostały przeniesione z kategorii zastępczej do `reviewed-source-art` (łącznie **869 / 877** dopasowań źródłowych, **8** archiwalnych wariantów bez osobnej strony lub modelu G2NK). Istniejące zapisy v1 aktualizują się bezpiecznie przez `gothic2-items-v1-reference.json` bez nadpisywania edycji operatora.

## Uzupełnienie assetów — 12 XI 2026

[Raport grafiki](reports/gothic2-nk-assets-2026-11-12.json). Osobny importer ilustracji uwzględnia trofea, księgi, zakresy kodów kluczy, warianty czarów i niejednoznaczne liczby w infoboksach. Nie zmienia paczki statystyk, cen, dostępności ani zapisanych egzemplarzy. Wszystkie 167 wzorów kupca NK mają lokalną grafikę dopasowaną do źródła. Łącznie 866 z 877 tożsamości ma takie dopasowanie; liczba nie oznacza tylu unikalnych modeli. Rewizje i dobór są w `gothic2-art-supplement.json`, trzy przejrzane wyjątki w `gothic2-art-review.json`.

Pozostałych 11 pozycji to archiwalne warianty talerza/ornamentu, skrzyni, ksiąg i listów bez jednoznacznego osobnego wizerunku w przypiętym źródle. Dostają adekwatny model kategorii zamiast amuletu; podpis nadal informuje o zastępstwie. Nie udajemy potwierdzenia ich statystyk ani funkcji.

Każdy z 85 kodów stworzeń ma lokalną ilustrację, także referencyjne przyzwania i zwierzęta Pepego. Wspólne gatunki i grupowe zdjęcie Poszukiwaczy są oznaczone. Indeks stworzeń wyświetla grafiki. Ładowanie preferuje dokładny wpis manifestu przed dawnym aliasem; dzięki temu Jarkendar rzeczywiście pokazuje nowe zdjęcia NK. Podpisy miniaturek są większe.

Odtworzenie suplementu, po bazowym builderze danych/świata:

```sh
python scripts/cache_gothic2_sources.py --cache /tmp/ore-nk-cache --images
python scripts/build_gothic2_art.py --cache /tmp/ore-nk-cache
python manage.py validate_content
```

Cache uwzględnia rewizje oraz pliki suplementu. Przy przeglądzie nowych źródeł `build_gothic2_art.py --cache /tmp/ore-nk-cache --plan` tworzy dodatkową listę kandydatów poza repo; można ją podać do cache jako `--extra-images-json`. Publikacja jest offline, powtarzalna i waliduje bajty plików. Walidator odrzuca nowy aktywny przedmiot NK z samym placeholderem oraz stworzenie bez grafiki.

Portrety NPC i ilustracje scen zadań są odłożone zgodnie z aktualną decyzją użytkownika; nie blokują grywalnej wersji. Priorytet mają broń, przedmioty, lokacje, moby i bossowie. Ten etap nie deklaruje zamknięcia całej biblioteki wizualnej ani wszystkich mechanik oryginału.

## Lokacje i droga do dalszej gry

Decyzja użytkownika: assety obejmują broń/przedmioty, lokacje, moby i bossów; NPC i sceny questowe czekają. `gothic2-location-art.json` przypina 12 zdjęć dla 18 lokacji: m.in. właściwą kryptę Inubisa, Esmeraldę, portal, obóz piratów, kopalnię, kanion i bagno. Dwa wcześniejsze klucze ilustracji bossów Khorinis były puste — dodano oznaczone odniesienia terenu. Archol i Feodaron na mapie korzystają z właściwych modeli bossów. Walidacja obejmuje 45 terenów NK i wszystkie użyte klucze obrazów bossów; nie tylko indeks źródłowy.

Po bazowym/suplementowym builderze publikuj te dopasowania poleceniem `python scripts/build_gothic2_location_art.py --cache /tmp/ore-nk-cache`. Cache pobiera przypięte rewizje i zdjęcia. Nie zmienia to hasha katalogu statystyk ani egzemplarzy. [Uruchomienie i test całej drogi](COMPLETE_JOURNEY.md).

## Bieżące wydanie i dalsza gra

`migrate` stosuje bieżące migracje, a seedery instalują brakujące definicje bez resetowania aktorów. [Pełna rzeczywista droga trzech kont](COMPLETE_JOURNEY.md) sprawdza globalne zwycięstwo i odtworzenie kopii; [jedenaście organicznych dróg](BUILD_PLAYTHROUGHS.md) uzupełnia buildy/rangi. Po finale działają cztery regionalne ścieżki i tygodniowy cel, a kamienie milowe odsłaniają nazwane aktualizacje. [Endgame](REGIONAL_ENDGAME.md), [aktualizacje](WORLD_UPDATES.md).
