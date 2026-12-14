# Ore & Empire · instrukcje dla agentów

Polskojęzyczne MMORPG przeglądarkowe (Django 6.1, Python 3.12/3.13, SQLite lokalnie, PostgreSQL współbieżność/produkcja). Dwa początki (Kolonia i Khorinis) łączą się po Śniącym w jeden świat bez utraty dorobku; sześć frakcji × 8 rang, 0–500 botów regułowych, zegar `Europe/Warsaw` 1:1, brak kont premium i płatności. Priorytety i odłożony zakres G2NK: [roadmapa](docs/ROADMAP.md) (otwarte issues: `#9`, `#10`, `#32`).

## Budżet tokenów i szybka nawigacja

1. **Nie wczytuj ciężkich i wygenerowanych plików**: `docs/dokumentacja.html` (47 MB), `characters/data/*.json` (2,6 MB), `docs/GAME_CONTENT.md` (68 KB), `docs/reports/*.json`, `characters/static/`, `docs/screenshots/`. Do JSON używaj jednolinijkowca w Pythonie.
2. **Szukaj chirurgicznie przed czytaniem plików**:
   - Moduł, model, widok, URL i testy jednym wywołaniem: `python3 .agents/scripts/locate.py <fraza>`
   - Bezpieczne przeszukiwanie kodu (uwaga: `rg` może nie być zainstalowane): `python3 .agents/scripts/locate.py --grep <wzorzec>` lub `git grep -n <wzorzec> -- ':!docs/dokumentacja.html' ':!characters/data/*.json' ':!docs/reports/*.json'`
   - Duże pliki (`characters/models.py`, `characters/views.py`, `characters/bots.py`) czytaj wyłącznie zakresem linii wskazanym przez `locate.py`.
3. **Wczytaj pełny runbook dopiero gdy zadanie tego wymaga** (progressive disclosure w `.agents/skills/`):

| Zadanie | Skill (ładuj na żądanie) |
|---|---|
| Mapa modułów, 62 modeli, 34 komend i zapytań JSON | [codebase-navigator](.agents/skills/codebase-navigator/SKILL.md) |
| Mechaniki gry, walka, rangi, Bariera, boty, SQLite/PG | [gameplay-and-bots](.agents/skills/gameplay-and-bots/SKILL.md) |
| Dobór testów, symulacje buildów/Bariery/współbieżności | [testing-and-simulations](.agents/skills/testing-and-simulations/SKILL.md) |
| Katalogi, `GAME_CONTENT.md`, `dokumentacja.html`, manifesty | [docs-and-content-sync](.agents/skills/docs-and-content-sync/SKILL.md) |
| Gałęzie, PR-y, szablony `.github/`, audyt zależności | [git-pr-and-security](.agents/skills/git-pr-and-security/SKILL.md) |

## Szybka orientacja

| Szukasz | Zacznij od |
|---|---|
| Start, ustawienia, baza, HTTP, produkcja | `play.py`, `ore_empire/settings.py`, `ore_empire/database.py`, `deploy/`, [README](README.md) |
| Modele, migracje, admin | `characters/models.py`, `characters/migrations/`, `characters/admin.py`, `characters/admin_tools.py` |
| Światy, Bariera, rangi i odsłony | `realms.py`, `barrier.py`, `sleeper.py`, `world_releases.py`, `faction_advancement.py`, `faction_trials.py`, `rank_content.py` w `characters/` |
| Walka, sprzęt, magia, fabuła | `game_logic.py`, `equipment.py`, `release_equipment.py`, `magic.py`, `story_quests.py`, `khorinis.py`, `jarkendar.py` w `characters/` |
| Boty, kolejka, rynek i saldo | `bots.py`, `bot_arrivals.py`, `bot_personalities.py`, `realm_scheduler.py`, `market_*`, `economic_ledger.py` w `characters/` |
| UI, profile, kroniki, dane i dokumenty | `characters/templates/`, `public_profiles.py`, `resident_chronicle.py`, [indeks dokumentacji](docs/INDEX.md) |
| Testy, symulacje i CI | `characters/test_*.py`, `characters/playtest_*.py`, `scripts/simulate_ranked.py`, `.github/workflows/ci.yml` |
| Audyt i aktualizacje zależności | [Procedura i polecenie dla agenta](docs/DEPENDENCY_SECURITY.md) |

## Zasady inżynierskie i repozytorium

1. **Git i zakres**: Sprawdź `git status`, aktualny `origin/main` i odpowiednie issue. Pracuj na osobnej gałęzi (`codex/...` lub wskazanej). Zachowaj zastane zmiany użytkownika. Stosuj szablony `.github/` również w CLI/API. Oceń CI dla dokładnej rewizji przed scaleniem. [Zgłaszanie podatności](SECURITY.md).
2. **Wspólne serwisy i współbieżność**: Zwykłe akcje gracza i bota prowadź przez te same serwisy. Zachowaj izolację regionów, bramki osobiste i globalne, księgę `economic_ledger`, idempotencję, blokady (`transaction.atomic`, `select_for_update`, SQLite `IMMEDIATE`) oraz zgodność starych zapisów. Bot wykonuje jedną akcję lub odpoczywa; pilnuj kosztu zapytań w pętli populacji.
3. **Minimalna drabina weryfikacji**: Zaczynaj od `python3 .agents/scripts/preflight.py diff` i najmniejszego reprezentatywnego testu (`python manage.py test characters.<moduł> --noinput`), dopiero potem rozszerzaj do ryzyka zmiany (`validate_content`, `test --noinput`, symulacje w osobnych bazach z nową ścieżką `--report`). W raportach zbieraj liczniki i próbki błędów. Pełne polecenia: [CONTRIBUTING.md](CONTRIBUTING.md).
4. **Pułapki CI dokumentacji**: Zmiana katalogów/seederów wymaga `python scripts/build_content_reference.py --check`. Zmiana `AGENTS.md`, `README.md`, `CONTRIBUTING.md`, `LICENSING.md`, dowolnego `docs/*.md`, `docs/reports/*.json` lub dodanie komendy w `characters/management/commands/` wymaga zgodności z `docs/public/manifest.json` i regeneracji przez `python scripts/build_public_docs.py` (z `requirements-docs.txt`).
5. **Prywatność i licencje**: Publikuj wyłącznie syntetyczne dane i oczyszczone raporty. Pliki `.env*` (poza `.env.production.example`), `.admin-access.json`, `*.sqlite3*`, `backups/`, `telemetry-archives/`, `*.pgdump` i prywatne logi nigdy nie trafiają do kodu, kontekstu AI ani zrzutów. Katalog `work/` jest lokalny. Prawa zasobów sprawdzaj przed dodaniem: [LICENSING.md](LICENSING.md).
6. **Sprzątanie po scaleniu**: Po merge pobierz `git fetch --prune origin`, sprawdź otwarte PR-y i `git worktree list`. Usuwaj zdalną gałąź wyłącznie, gdy jej commit jest przodkiem `origin/main` (albo zmiany po squash/rebase są potwierdzone), nie ma otwartego PR-a ani aktywnego checkoutu i nie jest gałęzią chronioną. Scalone gałęzie lokalne usuwaj przez `git branch -d`.
