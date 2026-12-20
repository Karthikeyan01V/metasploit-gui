# ADR 0003: Debian-native packaging, `Architecture: all`, Metasploit as `Recommends`

- **Status:** Proposed (pending spike S-003)
- **Date:** 2026-12-20
- **Related:** `ARCHITECTURE.md` section 7

## Context

Kali packages `metasploit-framework` (6.5.x at time of writing) under `/usr/share/metasploit-framework`. Rapid7's own packages install under `/opt/metasploit-framework` and register `/usr/bin` links through `update-alternatives`. Stock Debian and Ubuntu archives do not ship Metasploit. MSF Nexus is pure Python.

## Options considered

1. Debian-native package using distro Python libraries (`dh-python`, `pybuild`).
2. Self-contained virtual environment under `/opt/msf-nexus`.
3. PyInstaller or similar bundle.

## Decision

Option 1 as the baseline: `Architecture: all`, `Depends` on distro `python3-pyside6.*` and `python3-msgpack`, `Recommends: metasploit-framework`, no `Conflicts` or `Replaces`, no custom maintainer scripts, AppArmor profile in complain mode confining only the GUI. Fall back to option 2 only if S-003 shows distro libraries are unavailable on a required target.

## Consequences

- Small package, security updates of libraries come from the distro.
- Support limited to distributions where required packages exist.
- Package file name is `msf-nexus_<version>-1_all.deb`.

## Security and licensing impact

No network access or Metasploit changes in maintainer scripts. DEP-5 `copyright` file required.

## Verification

Container install tests on every supported distribution, `lintian`, upgrade and removal tests.

## Review trigger

S-003 findings, or a decision to include a compiled helper (which would make the package architecture-specific).
