# ADR 0002: Python 3.11+ with PySide6; no Rust in v1.0

- **Status:** Proposed
- **Date:** 2026-12-20
- **Related:** `docs/PLANNING_REVIEW.md` section 3

## Context

The maintainer is not a professional programmer and relies on AI-assisted development. The application is I/O bound: the slow parts are the Ruby framework and the network. The main risks are logic-level (injection, path handling, secrets, hostile text), not memory safety. Debian 13 packages PySide6 6.8.2.1 and Ubuntu 26.04 LTS packages PySide6 6.10.x (universe). Availability on Kali rolling and Ubuntu 24.04 is to be confirmed by spike S-003.

## Options considered

1. Python + PySide6
2. Rust + Qt
3. C++ + Qt
4. Python-only without Qt
5. Python + Rust hybrid

## Decision

Python 3.11+ with **PySide6** (not PyQt6, which is GPL or commercial). No JavaScript and no Rust in v1.0. Rust is reserved for a possible future privileged helper.

## Consequences

- Fastest AI-assisted development and easiest maintenance.
- Packaging can use distro libraries and a pure-Python `Architecture: all` package.
- Code must run on the lowest PySide6 version among supported distributions (6.8).
- A terminal widget must be built or embedded (spike S-002).

## Security and licensing impact

PySide6 is LGPL-3.0: acceptable for a permissively licensed app when dynamically loaded. Record in `THIRD_PARTY_NOTICES.md`.

## Verification

CI runs the test suite on every supported distribution with its own PySide6.

## Review trigger

A required Qt module is unavailable on a target distro, or a privileged helper becomes necessary.
