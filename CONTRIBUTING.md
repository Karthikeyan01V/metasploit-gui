# Contributing to MSF Nexus

Thank you for your interest. MSF Nexus is a security tool, so we favour small, well-tested, well-explained changes over large ones.

> **Current stage:** planning. Until the first implementation task is merged, contributions are limited to documentation and design review. Open an issue to discuss before starting anything larger.

## Ground rules

1. **Read first:** [ARCHITECTURE.md](ARCHITECTURE.md), [SECURITY.md](SECURITY.md), and [AI_DEVELOPMENT_GUIDE.md](AI_DEVELOPMENT_GUIDE.md) if you use an AI assistant.
2. **One logical change per pull request.** Small and reviewable beats big and clever.
3. **Tests are required** for behaviour changes. Security-relevant changes need a security test.
4. **No secrets, ever.** No credentials, tokens, private keys, real target addresses or client data in commits, issues, tests or logs.
5. **No stealth, persistence or evasion features.** Such contributions will be declined.
6. **Be honest about status.** Label anything incomplete as Prototype or Placeholder. Never describe unfinished work as complete.
7. **Be kind.** Follow the Code of Conduct (to be added as `CODE_OF_CONDUCT.md`).

## Workflow

1. Open or claim an issue. Wait for a maintainer to confirm the approach if the change is non-trivial.
2. Fork (or branch, for maintainers) from `main`.
3. Use a descriptive branch name:
   - `feature/<name>`, for example `feature/module-explorer`
   - `fix/<name>`
   - `docs/<name>`
   - `security/<name>`
4. Make your change with tests and documentation.
5. Run the checks locally (see below).
6. Open a pull request using the template. Link the issue.
7. Respond to review. CI must be green. `main` is protected, so failing builds are never merged.

## Development setup

The full setup arrives with TASK-001. The expected shape on Kali or Debian:

```bash
sudo apt install git python3 python3-venv python3-pip \
  python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtwidgets
git clone https://github.com/<owner>/metasploit-gui.git
cd metasploit-gui
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Checks to run before opening a pull request

```bash
ruff check .
ruff format --check .
mypy src
QT_QPA_PLATFORM=offscreen pytest -q
pip-audit
```

Tests that need a real Metasploit installation are marked and skipped by default. Most tests use the fake RPC server and recorded fixtures.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`, `security:`.

Sign off every commit (Developer Certificate of Origin):

```bash
git commit -s -m "feat(integration): detect framework install location"
```

The sign-off certifies that you have the right to submit your contribution under the project's license. This includes code produced with AI assistance. You remain responsible for what you submit.

## Pull request checklist

- [ ] Linked to an issue
- [ ] Does one thing
- [ ] Tests added or updated, and passing locally
- [ ] `ruff`, `mypy` and `pytest` pass
- [ ] No secrets, credentials, real hostnames or client data
- [ ] No new dependency (or an ADR explains it)
- [ ] No `shell=True`, no string-built commands, no unchecked paths
- [ ] Respects layering: `ui` does not import `integration` or `storage`
- [ ] Documentation updated (README, ARCHITECTURE, CHANGELOG as relevant)
- [ ] Placeholders and prototypes are labelled
- [ ] Security impact considered (threat model updated if needed)

## Reporting bugs and requesting features

Use the issue templates. For **security problems, do not open a public issue.** Follow [SECURITY.md](SECURITY.md).

## Architecture Decision Records

Significant decisions (new dependency, new integration point, change to a boundary) need an ADR in `docs/adr/` using the template there. Explain the context, the options considered and the decision.

## Licensing of contributions

The project is licensed under the **BSD 3-Clause License** (see `LICENSE`). By contributing you agree your work is submitted under that licence, as certified by your DCO sign-off.
