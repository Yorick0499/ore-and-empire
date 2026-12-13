#!/usr/bin/env python3
"""Token-minimal code locator for Ore & Empire (zero external dependencies).

Usage:
  python3 .agents/scripts/locate.py <keyword>
  python3 .agents/scripts/locate.py --models [keyword]
  python3 .agents/scripts/locate.py --views [keyword]
  python3 .agents/scripts/locate.py --commands [keyword]
  python3 .agents/scripts/locate.py --grep <pattern> [path]
"""
import argparse
import ast
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HEAVY_EXCLUDES = [
    ":!docs/dokumentacja.html",
    ":!characters/data/*.json",
    ":!docs/reports/*.json",
    ":!characters/static/*",
    ":!docs/screenshots/*",
    ":!docs/GAME_CONTENT.md",
]


def _ast_defs(path: Path, kind: str):
    src = path.read_text(encoding="utf-8", errors="ignore")
    tree = ast.parse(src)
    lines = src.splitlines()
    items = []
    for node in tree.body:
        if kind == "class" and isinstance(node, ast.ClassDef):
            end = getattr(node, "end_lineno", node.lineno)
            items.append((node.name, node.lineno, end))
        elif kind == "def" and isinstance(node, ast.FunctionDef):
            end = getattr(node, "end_lineno", node.lineno)
            items.append((node.name, node.lineno, end))
    return items, len(lines)


def _docstring_first_line(path: Path) -> str:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        doc = ast.get_docstring(tree) or ""
        return doc.splitlines()[0].strip()[:90] if doc else ""
    except Exception:
        return ""


def _url_map() -> dict[str, list[str]]:
    src = (ROOT / "ore_empire/urls.py").read_text(encoding="utf-8", errors="ignore")
    mapping: dict[str, list[str]] = {}
    for m in re.finditer(r'path\(\s*[\'"]([^\'"]*)[\'"]\s*,\s*([a-zA-Z0-9_]+)', src):
        route, view_name = m.group(1), m.group(2)
        mapping.setdefault(view_name, []).append("/" + route)
    return mapping


def cmd_models(query: str):
    q = query.lower()
    items, total = _ast_defs(ROOT / "characters/models.py", "class")
    matched = [row for row in items if not q or q in row[0].lower()]
    print(f"characters/models.py ({len(matched)}/{len(items)} models, {total} lines):")
    for name, start, end in matched:
        print(f"  L{start:4d}-{end:<4d} class {name}")


def cmd_views(query: str):
    q = query.lower()
    urls = _url_map()
    items, total = _ast_defs(ROOT / "characters/views.py", "def")
    matched = [
        (name, s, e, urls.get(name, []))
        for name, s, e in items
        if not q or q in name.lower() or any(q in u.lower() for u in urls.get(name, []))
    ]
    print(f"characters/views.py ({len(matched)}/{len(items)} functions, {total} lines):")
    for name, start, end, routes in matched:
        route_str = ", ".join(routes) if routes else "-"
        print(f"  L{start:4d}-{end:<4d} {name:30s} {route_str}")


def cmd_commands(query: str):
    q = query.lower()
    cmds = sorted(
        p for p in (ROOT / "characters/management/commands").glob("*.py")
        if not p.name.startswith("_") and (not q or q in p.stem.lower())
    )
    print(f"Management commands ({len(cmds)}):")
    for p in cmds:
        doc = _docstring_first_line(p)
        print(f"  manage.py {p.stem:26s} {doc}")


def cmd_grep(pattern: str, target_path: str | None, limit: int):
    cmd = ["git", "grep", "-n", "-I", "-E", pattern, "--"]
    if target_path:
        cmd.append(target_path)
    cmd.extend(HEAVY_EXCLUDES)
    proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    if proc.returncode not in (0, 1):
        sys.stderr.write(proc.stderr)
        raise SystemExit(proc.returncode)
    lines = [ln for ln in proc.stdout.splitlines() if ln]
    for ln in lines[:limit]:
        print(ln[:200])
    if len(lines) > limit:
        print(f"... ({len(lines) - limit} more matches truncated; refine pattern or path)")
    elif not lines:
        print("(no matches)")


def cmd_locate(query: str):
    q = query.lower()
    chars = ROOT / "characters"

    # 1. Domain modules
    domain_hits = []
    for p in sorted(chars.glob("*.py")):
        if p.name.startswith(("test_", "playtest_")) or p.name == "tests.py":
            continue
        doc = _docstring_first_line(p)
        if q in p.stem.lower() or q in doc.lower():
            lines = p.read_text(encoding="utf-8", errors="ignore").count("\n") + 1
            domain_hits.append((p.name, lines, doc))
    if domain_hits:
        print("DOMAIN MODULES:")
        for name, lines, doc in domain_hits[:20]:
            print(f"  characters/{name:32s} {lines:4d}L  {doc}")

    # 2. Models
    models, _ = _ast_defs(chars / "models.py", "class")
    m_hits = [r for r in models if q in r[0].lower()]
    if m_hits:
        print("MODELS (characters/models.py):")
        for name, s, e in m_hits[:15]:
            print(f"  L{s:4d}-{e:<4d} class {name}")

    # 3. Views & URLs
    urls = _url_map()
    views, _ = _ast_defs(chars / "views.py", "def")
    v_hits = [
        (n, s, e, urls.get(n, []))
        for n, s, e in views
        if q in n.lower() or any(q in u.lower() for u in urls.get(n, []))
    ]
    if v_hits:
        print("VIEWS (characters/views.py):")
        for n, s, e, routes in v_hits[:15]:
            print(f"  L{s:4d}-{e:<4d} {n:30s} {', '.join(routes) or '-'}")

    # 4. Templates
    t_hits = sorted(
        p.relative_to(ROOT)
        for p in (chars / "templates").rglob("*.html")
        if q in p.name.lower()
    )
    if t_hits:
        print("TEMPLATES:")
        for p in t_hits[:12]:
            print(f"  {p}")

    # 5. Management commands & scripts
    c_hits = [
        p.stem for p in sorted((chars / "management/commands").glob("*.py"))
        if not p.name.startswith("_") and q in p.stem.lower()
    ]
    if c_hits:
        print("COMMANDS:", ", ".join(c_hits))

    # 6. Matching tests & playtests
    test_hits = [
        p.stem for p in sorted(chars.glob("*.py"))
        if (p.name.startswith(("test_", "playtest_")) or p.name == "tests.py")
        and q in p.stem.lower()
    ]
    if test_hits:
        print("TESTS:")
        print("  python manage.py test " + " ".join(f"characters.{t}" for t in test_hits[:10]) + " --noinput")

    # 7. Docs
    d_hits = [
        p.relative_to(ROOT)
        for p in sorted((ROOT / "docs").glob("*.md"))
        if q in p.stem.lower()
    ]
    if d_hits:
        print("DOCS:", ", ".join(str(p) for p in d_hits[:8]))

    if not any([domain_hits, m_hits, v_hits, t_hits, c_hits, test_hits, d_hits]):
        print(f"No filename/symbol hits for '{query}'. Try: locate.py --grep {query}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default="", help="Keyword or regex pattern")
    parser.add_argument("path", nargs="?", default=None, help="Optional path for --grep")
    parser.add_argument("--models", action="store_true", help="List matching models with line ranges")
    parser.add_argument("--views", action="store_true", help="List matching views/URLs with line ranges")
    parser.add_argument("--commands", action="store_true", help="List management commands")
    parser.add_argument("--grep", action="store_true", help="Safe git grep excluding heavy files")
    parser.add_argument("--limit", type=int, default=40, help="Max grep lines (default: 40)")
    args = parser.parse_args()

    if args.models:
        cmd_models(args.query)
    elif args.views:
        cmd_views(args.query)
    elif args.commands:
        cmd_commands(args.query)
    elif args.grep:
        if not args.query:
            parser.error("--grep requires a pattern")
        cmd_grep(args.query, args.path, args.limit)
    elif args.query:
        cmd_locate(args.query)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
