---
name: docs-and-content-sync
description: >-
  Use this skill when modifying game catalogs/seeders, adding management
  commands, adding public docs/reports/screenshots, or editing AGENTS.md,
  README.md, CONTRIBUTING.md, LICENSING.md, or any docs/*.md file.
---

# Documentation & Generated Content Synchronization

CI enforces two strict generated-file checks in `.github/workflows/ci.yml`. Missing either one fails the PR.

## 1. Generated Default-Content Reference (`docs/GAME_CONTENT.md`)
Triggered by changes to: `locations.py`, `bestiary.py`, `bosses.py`, `camp_progression.py`, `faction_advancement.py`, `factions.py`, `magic.py`, `event_narratives.py`, `calendar_events.py`, `post_barrier.py`, `seed_*.py`, or `characters/data/*`.

```bash
.venv/bin/python manage.py validate_content
.venv/bin/python scripts/build_content_reference.py
.venv/bin/python scripts/build_content_reference.py --check
```
This uses a disposable temp SQLite DB and never reads private databases.

## 2. Standalone Public HTML Book (`docs/dokumentacja.html` + `docs/public/build.json`)
Triggered by changes to ANY of:
- Public root chapters (`PUBLIC_ROOT_CHAPTERS`): `README.md`, `LICENSING.md`, `CONTRIBUTING.md`, `AGENTS.md`
- Any `docs/*.md` file (every `docs/*.md` MUST be listed in `docs/public/manifest.json`!)
- Any `docs/reports/*.json` file (every public report MUST be listed in `docs/public/manifest.json`!)
- Any `docs/screenshots/*` listed in `docs/screenshots/manifest.json` (must include date, conditions, and sha256)
- Adding/removing any command in `characters/management/commands/*.py` (MUST be categorized in `command_groups` inside `scripts/build_public_docs.py`!)

### Exact CI-Matching Rebuild Procedure
`requirements-docs.txt` pins the exact `Markdown` version used by CI (do NOT rely on an outdated system `python3-markdown`, which can produce slightly different HTML and fail `--check` in CI):

```bash
docs_venv=$(mktemp -d)
python3 -m venv "$docs_venv"
"$docs_venv/bin/python" -m pip install -q -r requirements-docs.txt
"$docs_venv/bin/python" scripts/build_public_docs.py
"$docs_venv/bin/python" scripts/build_public_docs.py --check
rm -rf "$docs_venv"
```

## 3. Rules to Avoid Common CI Failures
- Never add stray `.md` files directly in `docs/` unless you intend to add them to `docs/public/manifest.json`. Put internal/agent notes in `.agents/` or local gitignored `work/`.
- Preserve dates, git revisions, and scope limits on historical reports (`docs/reports/*.json`); never retroactively rewrite old numbers.
- Commit source Markdown, `docs/public/manifest.json` (if updated), `docs/dokumentacja.html`, and `docs/public/build.json` together.
- Verify no private files (`.env*`, `.admin-access.json`, `*.sqlite3*`, `backups/`) are staged or linked.
