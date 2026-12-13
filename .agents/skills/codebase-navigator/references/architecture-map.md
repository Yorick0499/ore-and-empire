# Ore & Empire — Bounded Contexts Map (`9f559de`, migration `0063`)

Use `python3 .agents/scripts/locate.py <keyword>` for live line numbers; use this map for cross-module orientation.

## Core Infrastructure (`ore_empire/` + root)
- `play.py` — local entry point delegating to `manage.py run_colony` (creates `.env` if absent).
- `ore_empire/settings.py` — Django 6.1, `LANGUAGE_CODE="pl"`, `TIME_ZONE="Europe/Warsaw"`, WhiteNoise in prod/build, middleware (`CharacterSelectionMiddleware`, `AuthRateLimitMiddleware`).
- `ore_empire/database.py` — SQLite (`timeout=20`, `transaction_mode='IMMEDIATE'`, optional `ORE_SQLITE_WAL=1`) vs PostgreSQL (`lock_timeout=5000`, `statement_timeout=30000`, `CONN_MAX_AGE=60`).
- `ore_empire/production.py` — fail-closed HTTPS/PostgreSQL/SECRET_KEY guard when `ORE_ENV=production`.
- `ore_empire/urls.py` — all Polish URL routes (`/` -> `locations_view`, `/zarzadca/`, `/bariera/`, `/wspolnota/`, `/plac_targowy/`, etc.).
- `deploy/` — `gunicorn.conf.py`, `compose.production.yml`, `Dockerfile.proxy`, `Caddyfile`, `Caddyfile.staging`.

## Bounded Contexts in `characters/`
- **Worlds, Realms & Barrier**: `worlds.py`, `realms.py`, `world_management.py`, `world_clock.py`, `world_events.py`, `calendar_events.py`, `event_narratives.py`, `regional_events.py`, `world_releases.py`, `sleeper.py`, `barrier.py`, `barrier_activation.py`, `barrier_admin.py`, `convergence.py`, `post_barrier.py`.
- **Accounts, Characters & Public UI**: `character_selection.py`, `auth_limits.py`, `player_journey.py`, `public_profiles.py`, `public_chronicle.py`, `resident_chronicle.py`, `journal.py`, `community.py`, `views.py`, `admin.py`, `admin_tools.py`, `health.py`, `text_search.py`.
- **Combat, Gear, Magic & Crafting**: `game_logic.py`, `combat_preparation.py`, `bestiary.py`, `bosses.py`, `locations.py`, `loot.py`, `gear_loot.py`, `equipment.py`, `release_equipment.py`, `release_equipment_v1.py`, `enhancements.py`, `consumables.py`, `crafting.py`, `magic.py`, `rune_catalog_v1.py`, `weapon_finance.py`, `item_catalog.py`.
- **Campaigns, Quests & Endgame**: `story_quests.py`, `story_gates.py`, `story_narrative.py`, `gothic_campaign.py`, `khorinis.py`, `khorinis_duties.py`, `khorinis_loot_v1.py`, `khorinis_loot_v2.py`, `jarkendar.py`, `gothic2_world.py`, `gothic2_content.py`, `adventures.py`, `adventure_browse.py`, `challenges.py`, `finale.py`, `frontier.py`, `regional_endgame.py`.
- **Camps, Factions & Ranks**: `camp_progression.py`, `camp_privileges.py`, `camp_guilds.py`, `camp_raids.py`, `factions.py`, `faction_advancement.py`, `faction_trials.py`, `faction_choice.py`, `faction_succession_v1.py`, `faction_succession_v2.py`, `expedition_ranks.py`, `rank_benefits.py`, `rank_content.py`.
- **Economy & Market**: `economy.py`, `economic_ledger.py`, `economy_simulation.py`, `itemshop_rules.py`, `merchant_browse.py`, `market_policy.py`, `market_intelligence.py`, `market_browse.py`, `market_availability.py`.
- **Bots & Scheduling**: `bots.py`, `bot_names.py`, `bot_personalities.py`, `bot_population.py`, `bot_arrivals.py`, `bot_policies.py`, `local_model_transport.py`, `bot_telemetry.py`, `bot_scheduler.py`, `realm_scheduler.py`, `scheduler_lease.py`, `world_monitor.py`.
- **Assets, Backups & Testing Support**: `asset_packs.py`, `gothic_assets.py`, `gothic2_art.py`, `gothic2_sources.py`, `backups.py`, `postgres_backups.py`, `migration_testing.py`, `testing_story.py`, `release_probe.py`.

## Management Commands (`characters/management/commands/`, 34 total)
Every new command MUST also be registered in `command_groups` in `scripts/build_public_docs.py`:
- **Run & control**: `run_colony`, `run_worker`, `run_bots`, `check_worker`, `bootstrap_world`, `create_game_admin`, `open_khorinis`, `prepare_convergence`, `barrier_transition`.
- **Data & ops**: `backup_world`, `restore_world`, `import_sqlite_world`, `archive_bot_history`, `validate_content`, `economy_report`.
- **Seed & import**: `seed_adventures`, `seed_catalog`, `seed_crafting`, `seed_equipment`, `seed_gothic2_world`, `seed_jarkendar`, `seed_khorinis`, `seed_story`, `seed_world`, `import_gothicpedia`, `import_khorinis_assets`.
- **Simulations**: `simulate_builds`, `simulate_concurrency`, `simulate_crafting`, `simulate_economy`, `simulate_journey`, `simulate_market`, `simulate_release`, `benchmark_policies` (plus standalone `scripts/simulate_ranked.py`).
