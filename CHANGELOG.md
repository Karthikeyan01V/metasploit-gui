# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project intends to follow [Semantic Versioning](https://semver.org/) once releases begin.

## [Unreleased]

### Added
- **TASK-001 (#6): first runnable application (v0.1.0.dev0, Prototype).**
  - `pyproject.toml` with a `src` layout, the `msf-nexus` command and `python -m msf_nexus`. `msf-nexus --version` prints the version without loading Qt.
  - Refuses to run as root (exit status 77) unless `--allow-root` is given.
  - XDG config, data, state and runtime directories created with mode 0700. A rotating log (1 MiB × 5) in the state directory with mode 0600 for every file, symlinks refused, and values that look like credentials redacted.
  - PySide6 main window with a dark theme, a sidebar for all ten pages, and an About dialog with the licence and the non-affiliation notice.
  - Dashboard showing real local facts: application version, OS, kernel, distribution, architecture, Python, PySide6 and Qt versions. Metasploit shows "Not checked yet – Planned for v0.2".
  - Read-only Settings page listing storage locations and logging.
  - Ctrl+C or SIGTERM in the terminal closes the window cleanly.
  - Console, Module Explorer, Payload Browser, Sessions, Jobs, Assessments, Reports and Security Center show "Planned – Not Implemented".
  - Tests (pytest, pytest-qt): version, root guard, XDG paths and permissions, logging, system probe, main window and navigation, import layering, and a ban on subprocess, network and `eval`/`exec` in application code.
  - Baseline GitHub Actions CI on Debian 13 and Ubuntu 26.04 containers with the distribution's PySide6: Ruff, Ruff format, mypy, pytest and pip-audit. Actions pinned by commit SHA, read-only permissions.
  - `THIRD_PARTY_NOTICES.md` (PySide6, LGPL-3.0).
- Initial planning and architecture documentation: README, ARCHITECTURE (with ten Mermaid diagrams), ROADMAP, SECURITY, CONTRIBUTING, AI_DEVELOPMENT_GUIDE, threat model, planning review and initial issue list.
- Architecture Decision Records 0001 to 0004 (status: Proposed) and an ADR template.
- Spike plans S-001 (RPC and PTY feasibility), S-002 (terminal widget) and S-003 (Debian packaging dry run).
- Planned-status installation, development and release-process documents, and a step-by-step GitHub setup guide.
- Code of Conduct, pull request template and issue forms.
- `scripts/create_github_issues.py`: creates labels, milestones and issues from `docs/INITIAL_ISSUES.md` (dry run by default).
- `scripts/publish_docs_to_github.py`: publishes the documents through a branch and pull request, never overwriting existing files (dry run by default).
- `.gitignore` for Python, Debian packaging, editor files and secret-like files.

### Fixed
- Week 1 review: log redaction now masks prefixed secret names (`msf_password`, `db-password`, `rpc_pass`) and passwords inside URLs (`scheme://user:password@host`), and every redaction pattern runs in linear time on hostile input.
- Week 1 review: the forbidden-API test now also catches `QProcess`, `QDesktopServices`, `webbrowser`, `pty`, every `os.exec*`/`os.spawn*`/`os.posix_spawn*`/`os.forkpty` call, `from os import system` and `importlib.import_module`.
- Week 1 review: the layering test resolved relative imports inside a package's `__init__.py` one level too high, so a forbidden import there could go undetected.

### Notes
- The application is **pre-alpha**. It does not detect, start or talk to Metasploit yet (v0.2).
- The repository's existing `LICENSE` (BSD 3-Clause, copyright 2026 Karthikeyan V) is kept unchanged. The planning documents were written to be compatible with it.
