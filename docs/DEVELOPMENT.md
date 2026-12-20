# Development Guide

> **Status: Planned.** The working setup arrives with TASK-001 (see `PLANNING_REVIEW.md` section 7). This page records the intended workflow so everyone, human or AI, starts from the same assumptions.

## Prerequisites (Kali or Debian)

```bash
sudo apt update
sudo apt install git python3 python3-venv python3-pip \
  python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtwidgets
```

Kali and recent Debian protect the system Python (PEP 668), so always use a virtual environment. `--system-site-packages` lets it see the distribution's PySide6, which matches what the `.deb` will use:

```bash
git clone https://github.com/<owner>/metasploit-gui.git
cd metasploit-gui
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Everyday commands

| Task | Command |
|---|---|
| Run the app | `msf-nexus` or `python -m msf_nexus` |
| Version only (no window) | `msf-nexus --version` |
| Tests (headless) | `QT_QPA_PLATFORM=offscreen pytest -q` |
| Lint | `ruff check .` |
| Format check | `ruff format --check .` |
| Type check | `mypy src` |
| Dependency audit | `pip-audit` |

## Testing layers

| Suite | Needs Metasploit? | Where |
|---|---|---|
| Unit | No | `tests/unit/` |
| UI (pytest-qt, offscreen) | No | `tests/ui/` |
| Security | Mostly no | `tests/security/` |
| Integration | **Yes**, opt-in, marked | `tests/integration/` |

Most logic is tested against the **fake RPC server** and recorded fixtures in `tests/fixtures/rpc/`, so you can develop without running Metasploit.

## Working with a real Metasploit

Use a **disposable VM** that you own. Do not point development builds at systems you do not own. Never commit anything produced by a real framework unless it has been checked for credentials, tokens and real addresses.

## Branches, commits and pull requests

See `CONTRIBUTING.md`. In short: one issue, one branch (`feature/...`, `fix/...`, `docs/...`, `security/...`), signed-off Conventional Commits, small pull requests, green CI before merge.

## Where does my code go?

Follow the layering table in `ARCHITECTURE.md` section 2. If you are unsure, ask before creating a new folder. If you use an AI assistant, give it `AI_DEVELOPMENT_GUIDE.md`.

## Architecture decisions

Record significant decisions as ADRs in `docs/adr/` using `0000-template.md`.
