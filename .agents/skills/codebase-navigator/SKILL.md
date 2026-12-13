---
name: codebase-navigator
description: >-
  Use this skill when locating models, views, domain services, management
  commands, tests, or source JSON data in Ore & Empire with minimal token usage.
---

# Codebase Navigator

Zero-waste lookup procedures for the ~200-file Django app (`characters/` + `ore_empire/`).

## 1. Surgical Lookup (1 Call Instead of Reading Whole Files)

```bash
# Find modules, models (with line ranges), views/URLs, templates, commands, tests, and docs
python3 .agents/scripts/locate.py <keyword>

# Targeted symbol tables
python3 .agents/scripts/locate.py --models [keyword]
python3 .agents/scripts/locate.py --views [keyword]
python3 .agents/scripts/locate.py --commands [keyword]

# Safe regex search (automatically skips 47 MB HTML, 2.6 MB JSON, reports, static)
python3 .agents/scripts/locate.py --grep "<regex>" [optional_path]
```

If calling `git grep` directly (note: `rg` may not be installed):

```bash
git grep -n -I "<pattern>" -- ':!docs/dokumentacja.html' ':!characters/data/*.json' ':!docs/reports/*.json' ':!docs/GAME_CONTENT.md'
```

## 2. Large Files — Never Read Whole

- `characters/models.py` (~1,280 lines, 62 models): get exact `Lstart-Lend` via `locate.py --models <name>` first.
- `characters/views.py` (~1,175 lines, 42+ views): get exact `Lstart-Lend` via `locate.py --views <name>` first.
- `characters/bots.py` (~995 lines): grep `^class |^def ` before reading slices.
- `docs/dokumentacja.html` (47 MB) & `docs/GAME_CONTENT.md` (68 KB): generated files — never open in full.

## 3. Querying Source JSON Without Loading Them

Never use `read_file` on `characters/data/*.json` (`gothic2-items.json` is 927 KB, `gothic1-items.json` is 455 KB). Inspect with a short Python one-liner:

```bash
python3 -c '
import json
data = json.load(open("characters/data/gothic2-items.json", encoding="utf-8"))
items = data["items"] if isinstance(data, dict) and "items" in data else data
print("count:", len(items), "sample keys:", list(items[0].keys())[:10])
'
```

## 4. Full Pre-Computed Module & Command Map

Only read [architecture-map.md](./references/architecture-map.md) when you need a cross-cutting view of all bounded contexts or management commands.
