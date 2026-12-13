---
name: git-pr-and-security
description: >-
  Use this skill when creating branches, opening GitHub issues or PRs, cleaning
  up merged branches, checking open roadmap issues, or running dependency
  security audits in Ore & Empire.
---

# Git Workflow, PR Hygiene & Dependency Security

## 1. Before Starting Work
1. Check `git status -sb`, `git fetch --prune origin`, and `git rev-list --left-right --count HEAD...origin/main`.
2. Create a dedicated branch from up-to-date `origin/main` (convention: `codex/<short-topic>` or the user-requested branch name). Never overwrite existing uncommitted user work.
3. Check relevant GitHub issues (`gh issue list --state open`):
   - `#9` (`[PLAN] Roadmapa rozwoju`) — umbrella roadmap/backlog (do not close on partial updates).
   - `#10` (`[EPIC][P1] Dwa serwery...`) — umbrella epic (most sub-milestones implemented; see `docs/ROADMAP.md`).
   - `#32` (`[P1] Khorinis i Gothic II NK`) — deferred G2NK special item effects/summons/NPC interactions/portraits; implement only in small versioned packs with full services, bot support, and tests.

## 2. Pull Requests & Issues (CLI / API Must Match Templates)
- Read `.github/PULL_REQUEST_TEMPLATE.md` and keep its 3 sections: `## Zmiana`, `## Weryfikacja`, `## Wpływ` (omit `## Wpływ` only if no save/migration/economy/deploy/permission impact).
- Use `Closes #<n>` ONLY for a complete fix; never auto-close umbrella trackers `#9`, `#10`, `#32`.
- Verify all CI jobs in `.github/workflows/ci.yml` pass on the exact PR head revision before merging: `documentation`, `django` (Python 3.12 & 3.13), `complete-journey`, `build-journeys` (3 matrix groups), `postgres`, and `production-image`.

## 3. Post-Merge Branch Cleanup (Mandatory Rule)
After any PR is merged:
1. `git fetch --prune origin`
2. Check open PRs (`gh pr list --state open`) and worktrees (`git worktree list`).
3. Delete a remote branch ONLY when:
   - its tip commit is an ancestor of `origin/main` (`git merge-base --is-ancestor origin/<branch> origin/main`), OR for squash/rebase merges the transfer of all changes is explicitly verified;
   - it is NOT used by any open PR or active worktree/checkout;
   - it is NOT `main` or a protected branch.
4. Remove merged local branches safely with `git branch -d <branch>` (never `-D` without verifying changes landed).

## 4. Dependency & Container Security Audits
Follow the full procedure in `docs/DEPENDENCY_SECURITY.md`:
- Audit Python manifests (`requirements.txt`, `requirements-docs.txt`, `requirements-audit.txt`) in an isolated temp venv via `pip_audit --strict`.
- Keep reports in a temp directory outside the repo.
- Group aliases by CVE/GHSA, check upstream release notes, test with `python -m pip check` + Django/PG/Docker checks, and verify `.github/workflows/dependency-audit.yml`.
- Never leak vulnerabilities publicly — follow `SECURITY.md`.
