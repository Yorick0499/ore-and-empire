---
name: gameplay-and-bots
description: >-
  Use this skill when implementing or fixing gameplay mechanics, combat, magic,
  factions/ranks, Barrier convergence, economy/market, bot AI/scheduler, or
  database migrations in Ore & Empire.
---

# Gameplay, Bots & Database Invariants

Follow these project-specific contracts before editing `characters/` or `ore_empire/`:

## 1. Shared Service Path (Humans = Bots)
- Route ordinary gameplay actions (mining, hunting, bosses, adventures, story, market, crafting, training, promotions, raids) through the **same domain service functions** for humans and bots.
- Never trust client-supplied rewards, prices, or item IDs: re-check ownership, realm scope, price confirmation (`market_policy.py`), and gates inside the transaction.
- A bot performs **one ordinary action or rests** per scheduler turn; never grant fake resources or bypass cooldowns/gates in bot logic.

## 2. Realm Isolation & Post-Barrier Convergence
- Always pass explicit `world`/realm scope (`characters/realms.py`); never assume a process-global world.
- Before Barrier fall: Kolonia (`GOTHIC_I`) and Khorinis (`GOTHIC_II`) have strictly isolated markets, rankings, guilds, story, events, and bots.
- After Barrier fall (`barrier.py`, `barrier_activation.py`): one shared server, two preserved region records (for character origin & travel). Six factions × 8 ranks; Brotherhood transitions into `Zakon Mroku` (`faction_succession_v2.py`).
- No premium accounts and no real-money payments — ever. Jarkendar is public post-Barrier (min 48h after Barrier, level 10, guild rank 2, portal briefing).

## 3. Transactions, Locking & Performance Under 250–500 Bots
- Wrap state mutations in `transaction.atomic()` and lock rows consistently (`select_for_update()` on PostgreSQL; SQLite uses `transaction_mode='IMMEDIATE'` in `ore_empire/database.py` to prevent read-to-write lock upgrade deadlocks with the bot queue).
- Record currency mints/sinks/transfers accurately via `economic_ledger.py` (transfers and operator edits are NOT minted rewards).
- Enforce idempotency on periodic/event/activation operations (`world_events.py`, `barrier_activation.py`, `bot_arrivals.py`).
- Opening read-only views (`journal.py`, `world_events.py`, `combat_preparation.py`, `public_profiles.py`) must NEVER mutate state or grant rewards.
- Watch query count and write amplification in `bots.py`, `market_intelligence.py`, and `realm_scheduler.py` — code there runs repeatedly across up to 500 bots.

## 4. Polish Wall-Clock & Narrative Stability
- World clock is 1:1 `Europe/Warsaw` (`world_clock.py`) with real Warsaw daylight; never add an accelerated world clock.
- Upgrading event/story text (`calendar_events.py`, `event_narratives.py`, `story_narrative.py`) must NEVER re-roll active objectives, change rewards, or overwrite manual operator edits.

## 5. Migrations & Legacy Save Preservation
- Every schema/data migration MUST preserve existing accounts, passwords, items, rarities, and progress without requiring a reset.
- Verify with `python manage.py makemigrations --check --dry-run` and `python manage.py test characters.test_legacy_migrations --noinput` when touching models or migrations.
- Check `characters/text_search.py` when adding Polish text search so Unicode case-insensitivity works identically on SQLite and PostgreSQL.
