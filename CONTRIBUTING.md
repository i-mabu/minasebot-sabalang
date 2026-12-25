# Contributing Guide

[English](CONTRIBUTING.md) | [日本語](CONTRIBUTING.ja.md)

## Issues and pull requests

- Create one issue per small topic. Split large work into small topics,
  open an issue for each, and link the child issues from the parent issue,
  which keeps only the overall picture.
- As work progresses, add memo comments to the issue at each milestone:
  progress, decisions and their reasons, verification results, and
  remaining work. Before closing an issue, comment the outcome (commits,
  tests/CI, anything unverified) so the issue alone tells the story.
- Use the issue templates (bug report / feature request / task).
  Labels: type `bug` / `enhancement` / `task` / `documentation`,
  priority `priority: high` / `priority: low`,
  state `blocked` / `needs decision`.
- Keep pull requests small and scoped to one issue; link it with
  `Closes #<number>`. Write verification results in the pull request
  and merge only with CI green.
- Commit messages are in English
  [Conventional Commits](https://www.conventionalcommits.org/) format
  and commits are GPG-signed.
- Never write secrets or personal information in issues or pull
  requests; mask them first.

## Dependency updates

- The SabaLang core version's source of truth is `sabalang-version.txt`;
  the core is commit-pinned and transitive dependencies are version-pinned
  in `requirements.lock.txt`. Do not write another pin in CI or the
  README. Install with `pip install -r requirements.lock.txt`.
- To raise the core, update `sabalang-version.txt`, the lock commit and
  transitive pins, and the README version mentions in the same change, and
  pass `python scripts/check_dependencies.py --installed`,
  `pip-audit -r requirements.lock.txt --no-deps --disable-pip`, and
  `saba check` / `saba test .`. Updating only one side is stopped by the
  CI consistency check. Deploying to the test placement is a separate
  decision.
- Dependency updates also arrive as Dependabot PRs (weekly; minor/patch
  grouped, major separate, GitHub Actions included). Raise the core pin
  manually as above and treat PRs as verification material. Merge only
  when CI is green.
- Audit exclusions are allowed one at a time, only when no fixed version
  exists, with the reason and confirmation date recorded (currently
  Pillow 13.0.0 CVE-2026-137940, confirmed 2026-12-25). Remove the
  exclusion and upgrade once a fix is released.
- To roll back, revert the update commit so the version file and lockfile
  return together. Never revert only one of them.
