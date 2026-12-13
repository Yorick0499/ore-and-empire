#!/usr/bin/env python3
"""Minimal-output verification helper for AI agents working on Ore & Empire.

Usage:
  python3 .agents/scripts/preflight.py diff
  python3 .agents/scripts/preflight.py fast [characters.test_foo ...]
  python3 .agents/scripts/preflight.py content
  python3 .agents/scripts/preflight.py docs
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT_DOCS = {"README.md", "LICENSING.md", "CONTRIBUTING.md", "AGENTS.md"}
CONTENT_TRIGGERS = {
    "locations.py", "bestiary.py", "bosses.py", "camp_progression.py",
    "faction_advancement.py", "factions.py", "magic.py", "event_narratives.py",
    "calendar_events.py", "post_barrier.py", "khorinis.py", "jarkendar.py",
    "gothic2_content.py", "gothic2_world.py", "gothic_campaign.py",
    "release_equipment_v1.py", "rune_catalog_v1.py", "world_management.py",
}


def _venv_python() -> str:
    candidate = ROOT / ".venv/bin/python"
    return str(candidate) if candidate.exists() else sys.executable


def _run(cmd: list[str], label: str, env_extra: dict[str, str] | None = None) -> bool:
    env = os.environ.copy()
    env.setdefault("SECRET_KEY", "local-agent-preflight-check-only")
    env.setdefault("DEBUG", "False")
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(cmd, cwd=ROOT, env=env, text=True, capture_output=True)
    if proc.returncode == 0:
        last = next((ln for ln in reversed(proc.stdout.splitlines()) if ln.strip()), "ok")
        print(f"[PASS] {label}: {last[:120]}")
        return True
    print(f"[FAIL] {label} (exit {proc.returncode})")
    combined = (proc.stdout + "\n" + proc.stderr).strip().splitlines()
    for ln in combined[-30:]:
        print("  " + ln)
    return False


def _changed_files() -> list[str]:
    out = set()
    for cmd in (
        ["git", "diff", "--name-only", "HEAD"],
        ["git", "diff", "--name-only", "--cached"],
        ["git", "ls-files", "--others", "--exclude-standard"],
    ):
        proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
        if proc.returncode == 0:
            out.update(ln.strip() for ln in proc.stdout.splitlines() if ln.strip())
    return sorted(out)


def cmd_diff():
    files = _changed_files()
    if not files:
        print("No local changes detected.")
        return

    all_tests = [
        p.stem for p in sorted((ROOT / "characters").glob("*.py"))
        if p.name.startswith(("test_", "playtest_"))
    ]
    suggested_tests: set[str] = set()
    needs_migrations = False
    needs_content = False
    needs_docs = False
    needs_full_suite = False

    for f in files:
        p = Path(f)
        if f in PUBLIC_ROOT_DOCS or f.startswith("docs/") or f.startswith("characters/management/commands/"):
            if f != "docs/dokumentacja.html" and f != "docs/public/build.json":
                needs_docs = True
        if p.name == "models.py" or f.startswith("characters/migrations/"):
            needs_migrations = True
            needs_full_suite = True
        if p.name in {"views.py", "game_logic.py", "bots.py", "realms.py"}:
            needs_full_suite = True
        if p.name in CONTENT_TRIGGERS or p.name.startswith("seed_") or f.startswith("characters/data/"):
            needs_content = True
        if p.parts and p.parts[0] == "characters" and p.suffix == ".py":
            if p.name.startswith(("test_", "playtest_")):
                suggested_tests.add(p.stem)
            else:
                tokens = [tok for tok in p.stem.split("_") if len(tok) >= 4]
                for t in all_tests:
                    if p.stem in t or any(tok in t for tok in tokens):
                        suggested_tests.add(t)

    print(f"Changed files ({len(files)}): {', '.join(files[:15])}" + (" ..." if len(files) > 15 else ""))
    print("\nRecommended minimal checks:")
    py = ".venv/bin/python" if (ROOT / ".venv/bin/python").exists() else "python"
    if any(f.endswith(".py") or f.endswith(".html") for f in files if not f.startswith("docs/")):
        print(f"  1. {py} manage.py check")
    if needs_migrations:
        print(f"  2. {py} manage.py makemigrations --check --dry-run")
    if suggested_tests:
        mods = " ".join(f"characters.{t}" for t in sorted(suggested_tests)[:12])
        print(f"  3. {py} manage.py test {mods} --noinput")
    if needs_full_suite:
        print(f"  4. High-blast-radius file touched -> also run: {py} manage.py test --noinput")
    if needs_content:
        print(f"  5. {py} manage.py validate_content && {py} scripts/build_content_reference.py --check")
    if needs_docs:
        print("  6. Docs/manifest/commands touched -> rebuild & verify with requirements-docs.txt:")
        print("     python scripts/build_public_docs.py && python scripts/build_public_docs.py --check")


def cmd_fast(tests: list[str]):
    py = _venv_python()
    ok = True
    ok &= _run([py, "manage.py", "check"], "Django check")
    ok &= _run([py, "manage.py", "makemigrations", "--check", "--dry-run"], "Migrations check")
    if tests:
        ok &= _run([py, "manage.py", "test", *tests, "--noinput", "--verbosity=1"], f"Tests ({len(tests)})")
    raise SystemExit(0 if ok else 1)


def cmd_content():
    py = _venv_python()
    ok = True
    ok &= _run([py, "manage.py", "validate_content"], "Validate content packs")
    ok &= _run([py, "scripts/build_content_reference.py", "--check"], "Content reference check")
    raise SystemExit(0 if ok else 1)


def cmd_docs():
    py = sys.executable
    ok = _run([py, "scripts/build_public_docs.py", "--check"], "Public HTML docs check")
    raise SystemExit(0 if ok else 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("diff", help="Recommend minimal checks from git diff")
    p_fast = sub.add_parser("fast", help="Run check, makemigrations --check, and optional tests")
    p_fast.add_argument("tests", nargs="*", help="Test modules, e.g. characters.test_market_browse")
    sub.add_parser("content", help="Run validate_content and build_content_reference --check")
    sub.add_parser("docs", help="Run build_public_docs --check")
    args = parser.parse_args()

    if args.cmd == "diff":
        cmd_diff()
    elif args.cmd == "fast":
        cmd_fast(args.tests)
    elif args.cmd == "content":
        cmd_content()
    elif args.cmd == "docs":
        cmd_docs()


if __name__ == "__main__":
    main()
