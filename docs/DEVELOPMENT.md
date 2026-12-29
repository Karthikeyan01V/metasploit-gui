# Development Guide

> **Status: Prototype.** The setup below works since TASK-001 (issue #6). The fake RPC server, fixtures and integration suite described further down arrive with v0.2.

## Prerequisites (Kali or Debian)

```bash
sudo apt update
sudo apt install git python3 python3-venv python3-pip \
  python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtwidgets
# Only needed to run the tests (pytest-qt uses Qt's test module):
sudo apt install python3-pyside6.qttest
```

Kali and recent Debian protect the system Python (PEP 668), so always use a virtual environment. `--system-site-packages` lets it see the distribution's PySide6, which matches what the `.deb` will use:

```bash
git clone https://github.com/Karthikeyan01V/metasploit-gui.git
cd metasploit-gui
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install --upgrade pip   # the venv's bundled pip can have known vulnerabilities
pip install -e ".[dev]"
```

If pip cannot see the distribution's PySide6, it downloads PySide6 from PyPI instead. That works too, but it is not what the `.deb` will use. CI installs with `pip install --no-deps -e .` and checks that PySide6 is loaded from `/usr/lib/python3/dist-packages`.

Run MSF Nexus as your normal user. As root it exits with status 77 unless you pass `--allow-root`, which is not recommended.

## Everyday commands

| Task | Command |
|---|---|
| Run the app | `msf-nexus` or `python -m msf_nexus` |
| Version only (no window) | `msf-nexus --version` |
| Tests (headless) | `QT_QPA_PLATFORM=offscreen pytest -q` |
| Lint | `ruff check .` |
| Format check | `ruff format --check .` |
| Type check | `mypy src` |
| Dependency audit | `pip-audit` (CI runs `pip-audit --local --skip-editable`) |
| Where are my logs? | `~/.local/state/msf-nexus/msf-nexus.log` (mode 0600) |

## Testing layers

| Suite | Needs Metasploit? | Where |
|---|---|---|
| Unit (including the import-layering test) | No | `tests/unit/` |
| UI (pytest-qt, offscreen) | No | `tests/ui/` |
| Security (no network, no subprocess, no eval) | No | `tests/security/` |
| Integration (from v0.2) | **Yes**, opt-in, marked | `tests/integration/` |

From v0.2, most logic is tested against the **fake RPC server** and recorded fixtures in `tests/fixtures/rpc/`, so you can develop without running Metasploit.

## Working with a real Metasploit

Use a **disposable VM** that you own. Do not point development builds at systems you do not own. Never commit anything produced by a real framework unless it has been checked for credentials, tokens and real addresses.

## Branches, commits and pull requests

See `CONTRIBUTING.md`. In short: one issue, one branch (`feature/...`, `fix/...`, `docs/...`, `security/...`), signed-off Conventional Commits, small pull requests, green CI before merge.

## Where does my code go?

Follow the layering table in `ARCHITECTURE.md` section 2. If you are unsure, ask before creating a new folder. If you use an AI assistant, give it `AI_DEVELOPMENT_GUIDE.md`.

## Architecture decisions

Record significant decisions as ADRs in `docs/adr/` using `0000-template.md`.
