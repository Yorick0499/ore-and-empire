---
name: testing-and-simulations
description: >-
  Use this skill when choosing tests, running playtests or balance simulations,
  debugging CI failures, or validating PostgreSQL concurrency in Ore & Empire.
---

# Testing & Simulation Verification Ladder

Run the **cheapest test that proves the change**, then escalate strictly according to blast radius. Always inspect summary counters/error samples instead of dumping full logs into context.

## Tier 0 — Always (Seconds)
```bash
python3 .agents/scripts/preflight.py diff
python3 .agents/scripts/preflight.py fast
```
Runs `manage.py check` and `manage.py makemigrations --check --dry-run` with minimal output.

## Tier 1 — Targeted Regression Tests (Fast)
Find matching tests via `python3 .agents/scripts/locate.py <domain>` or `preflight.py diff`, then run:
```bash
.venv/bin/python manage.py test characters.test_<module> --noinput
```

Common high-value targeted suites:
- Market & economy: `test_market_browse`, `test_market_policy`, `test_market_intelligence`, `test_economy_balance`
- Combat, gear & magic: `test_equipment`, `test_rarity`, `test_item_protection`, `test_magic`, `test_water_runes`, `test_school_runes`, `test_expedition_runes`, `test_release_equipment`
- Worlds, Barrier & factions: `test_barrier`, `test_convergence`, `test_khorinis`, `test_khorinis_trials`, `test_jarkendar`, `test_faction_advancement`, `test_faction_succession`, `test_rank_benefits`, `test_rank_paths`
- Bots & scheduler: `test_bot_personalities`, `test_bot_inventory`, `test_bot_arrivals`, `test_bot_population`, `test_bot_cycle_simulation`, `test_sleeper_bot_policy`
- World clock, events & profiles: `test_polish_time`, `test_world_updates`, `test_event_narratives`, `test_public_profiles`, `test_resident_chronicle`, `test_public_chronicle`
- Ops, backups & prod: `test_backups`, `test_production`, `test_world_management`, `test_legacy_migrations`, `test_concurrency`

## Tier 2 — Broad / Cross-Cutting Verification
Run when changing `models.py`, `views.py`, `game_logic.py`, `bots.py`, `realms.py`, or shared services:
```bash
.venv/bin/python manage.py validate_content
.venv/bin/python scripts/build_content_reference.py --check
.venv/bin/python manage.py test --noinput
```

## Tier 3 — Isolated Balance, Journey & Concurrency Simulations
All simulations use **disposable isolated databases** and require a **fresh `--report` path** (e.g. under `/tmp/` or local gitignored `work/`):
```bash
# Earned build routes (pick specific --case flags to save time!)
.venv/bin/python manage.py simulate_builds --case old-warrior --case old-fire --report /tmp/ore-builds-check.json

# Real Barrier activation + NK + patrols
.venv/bin/python manage.py simulate_journey --report /tmp/ore-journey-check.json

# PostgreSQL contention (requires PG env vars from .github/workflows/ci.yml)
.venv/bin/python manage.py simulate_concurrency --report /tmp/ore-pg-check.json
```

When summarizing simulation reports:
1. Extract only key counters/pass-fail flags with a tiny Python script (never `read_file` a huge report JSON).
2. Explicitly separate **prepared characters**, **from-zero runs**, **virtual timers**, and **browser GUI checks** (320/390/1440 px).
3. Record exact seed, configuration, and scope limitations (`docs/SOLO_PLAYTEST.md`).
