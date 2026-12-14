# Grafiki, font i pochodzenie zasobów

Aktualny rejestr grafik i źródeł. Priorytet obecnej biblioteki to **broń/przedmioty, lokacje, moby i bossowie**. Portrety NPC i ilustracje scen questowych są odłożone. Wszystkie używane obrazy są lokalne; gra i CI nie wymagają połączenia z Gothicpedią.

## Manifest i źródła

`characters/static/characters/gothicpedia.json` zapisuje grę, typ, plik lokalny, stronę i rewizję źródła, oryginalny URL, MIME, wymiary, SHA-256 i informacje o prawach. Powtarzające się modele współdzielą pliki. Liczba przypisań nie jest liczbą unikalnych obrazów. Źródła widać na kartach i `/zrodla/`.

G1 ma 522 tożsamości przedmiotów z lokalną ilustracją, w tym jawne modele kategorii dla wpisów technicznych. Dane NK (paczka v3) mają 877 tożsamości: 869 dopasowań źródłowych i 8 archiwalnych wariantów z oznaczoną ilustracją kategorii. Wszystkie 201 aktywnych wzorów kupca NK (w tym 3 komplety ozdób Jarkendaru) i 85 kodów istot mają lokalną grafikę; referencyjne przyzwania nie stają się przez to działającym czarem. Aktualne liczby całego manifestu ustala `validate_content`, nie dawne 632/670 wpisów z etapów G1/Khorinis.

Lokacje i bossowie są objęte walidacją użytych kluczy, nie tylko listą kodów źródłowych. `gothic2-location-art.json` wskazuje zdjęcia terenów, m.in. portalu, kopalni, bagna, Esmeraldy i krypty Inubisa. Gdy brak osobnego modelu odmiany/gatunek jest wspólny, podpis ujawnia zastępstwo. [Szczegóły NK i wyjątki](GOTHIC_II_CONTENT.md).

## Font i motyw

Sylwetka w profilu mieszkańca to wygenerowana ilustracja postaci w `art/profile-adventurer.webp`. Odznaki korzystają z oryginalnych grafik wygenerowanych do profilu w `art/resident-badges.webp` i `art/resident-chapter-badges.webp`. Karty założonych przedmiotów korzystają z istniejących ilustracji z manifestu.

`characters/static/characters/fonts/GothicII.ttf` pochodzi z wydania 1.0 projektu [Patrix 9999/Gothic-2-Font](https://github.com/Patrix9999/Gothic-2-Font/releases/tag/1.0). To wektorowa rekonstrukcja fontu GothicII, z polskimi znakami, podawana lokalnie przez `font-display:swap` i fallbackGeorgia. `art/valley.svg` jest autorską ilustracją projektu. Karty rzadkości i ornamenty interfejsu korzystają także z własnego CSS. [Motyw](DESIGN.md).

## Aktualizowanie biblioteki

Istniejący importer G1 i jawnych wyborów Khorinis działa poza normalną rozgrywką:

```bash
python manage.py import_gothicpedia --only shadowbeast
python manage.py validate_content
```

Sprawdza host i przekierowania przed pobraniem, format/dekodowanie, limit 5 MiB, 8192 px/wymiar i 16 Mpix; odrzuca animacje. Wybór pliku/uniwersum jest jawny w rejestrach. Nie wybieraj przypadkowego obrazka pierwszego infoboksu przy dodawaniu treści NK. Pobrania są walidowane przed atomową publikacją, a pliki mają ścieżki zależne od hasha.

Dane/obrazy NK mają przypięte rewizje oraz osobny cache poza repo. Sekwencję builderów, suplement i kontrolowane wyjątki opisuje [GOTHIC_II_CONTENT.md](GOTHIC_II_CONTENT.md). Zmiana źródłowych faktów wymaga nowej wersji paczki; zmiana ilustracji nie powinna przepisywać statystyk posiadanych egzemplarzy.

Publikuj obraz i manifest razem. Po zmianie uruchom offline `validate_content`, a produkcyjnie przebuduj obraz/collectstatic. Cache manifestu ogranicza powtórne czytanie przy renderowaniu kart. [Paczki danych](ITEM_PACKS.md).

## Prawa

Autorski kod i cudze materiały mają odrębne prawa. Manifest zachowuje pochodzenie obrazów, a obecne wpisy raportują `not specified` w polu licencji. Wydanie fontu 1.0 wskazuje autora konwersji. Atrybucję, zasady licencji AGPL oraz status grafik, fontu i księgi z wbudowanymi zasobami opisuje [LICENSING.md](../LICENSING.md).

[Galeria z datami](SCREENSHOTS.md) pokazuje osobne światy testowe. Zrzut nie jest obietnicą zasobów nowej postaci i nie powinien ujawniać prywatnego administratora.

Nowe wyprawy rangowe wskazują lokalne ilustracje lokacji, przeciwników i bossów. Sprawdza je ta sama walidacja kluczy co główną kampanię. [Lokacje i wymagania](GAME_CONTENT.md#lokacje).
