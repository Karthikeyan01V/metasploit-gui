# MSF Nexus

**A free, open-source desktop interface for the Metasploit Framework on Kali Linux and Debian-based systems.**

> **Status: pre-alpha (v0.1 in development).** The desktop shell runs: a window with navigation, a Dashboard of local system facts and a read-only Settings page. **It does not talk to Metasploit yet.** Nothing here should be used for real assessments. Features are listed as **Planned** until they are built and tested.

*MSF Nexus is an independent project. It is not affiliated with, endorsed by or sponsored by Rapid7. Metasploit is a registered trademark of Rapid7. Kali Linux is a trademark of OffSec.*

## What it will be

MSF Nexus does not rewrite Metasploit. It keeps your existing Metasploit Framework installation as the engine and adds a modern graphical desktop around it.

| Mode | What you get | Status |
|---|---|---|
| **GUI Mode** | Browse modules and payloads, read their metadata, configure options through forms generated from what *your* Metasploit reports, review the configuration | Planned |
| **Console Mode** | The real `msfconsole` in an integrated terminal | Planned |

The goal is to make Metasploit easier to operate without having to memorise command syntax and module paths, while staying inside an authorised testing workflow.

## Planned features

| Area | Status |
|---|---|
| Dashboard: system information (application, OS, distribution, architecture, Python, PySide6, Qt) | Prototype |
| Dashboard: framework, database and backend health | Planned |
| Integrated Metasploit console | Planned |
| Module Explorer (search, filters, metadata, options, references, compatibility) | Planned |
| Dynamic configuration engine (forms generated from framework metadata) | Planned |
| Payload Browser | Planned |
| Sessions and Jobs (view and safely manage) | Planned |
| Assessments with scope, notes and activity history | Planned |
| Reports (Markdown and HTML first) | Planned |
| Settings (read-only view of storage locations and logging) | Prototype |
| Editable settings, diagnostics and Security Center | Planned |
| Debian `.deb` package | Planned |

See [ROADMAP.md](ROADMAP.md) for the staged plan and honest time estimates.

## Architecture at a glance

```mermaid
flowchart LR
    U["Operator"] --> G["MSF Nexus<br/>PySide6 desktop app"]
    G -- "structured requests, loopback RPC" --> F["Metasploit Framework<br/>your existing installation"]
    G -- "real terminal, PTY" --> F
    F --> D[("Framework PostgreSQL")]
    G --> L[("Local SQLite<br/>notes and settings")]
```

The full design, with ten diagrams, is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Principles

- **The installed framework is the source of truth.** No hand-maintained module lists and no hardcoded defaults.
- **Local-first and free.** No account, no subscription, no cloud service, no telemetry.
- **Least privilege.** Runs as a normal user and refuses to run as root by default.
- **Safe by design.** Active actions will require an assessment, declared scope and confirmation, and will be audited. See the limits in [SECURITY.md](SECURITY.md): Console Mode is the real `msfconsole` and is not restricted by these checks.
- **No stealth.** The project will not add evasion, persistence or anti-forensics features.
- **Honest labelling.** Prototypes and placeholders are marked as such.

## Intended use

For **authorised** security testing, research and education only. You are responsible for having permission and for following the law.

## Supported platforms (target for v1.0)

Kali Linux (primary), Debian 13, Ubuntu LTS. A platform is "supported" only when it passes the automated install-and-launch tests. Other Debian-based distributions may work but are not promised.

## Installation

Not available yet. The planned experience:

```bash
sudo apt install ./msf-nexus_1.0.0-1_all.deb
msf-nexus
```

MSF Nexus will not bundle Metasploit. It will locate your existing installation, explain what is missing, and never install or modify Metasploit without your action.

## Documentation

| Document | Purpose |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | System design and diagrams |
| [ROADMAP.md](ROADMAP.md) | Milestones, releases and estimates |
| [SECURITY.md](SECURITY.md) | Security policy and how to report vulnerabilities |
| [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) | Assets, threats and controls |
| [docs/PLANNING_REVIEW.md](docs/PLANNING_REVIEW.md) | Feasibility review, stack decision, risks |
| [docs/INITIAL_ISSUES.md](docs/INITIAL_ISSUES.md) | Initial issue and milestone list |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to contribute |
| [AI_DEVELOPMENT_GUIDE.md](AI_DEVELOPMENT_GUIDE.md) | Rules for AI-assisted contributions |
| [docs/adr/](docs/adr/) | Architecture Decision Records (currently Proposed) |
| [docs/spikes/SPIKES.md](docs/spikes/SPIKES.md) | De-risking experiments S-001 to S-003 |
| [docs/INSTALLATION.md](docs/INSTALLATION.md) | Installation (planned) |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | Development setup and everyday commands |
| [docs/RELEASE_PROCESS.md](docs/RELEASE_PROCESS.md) | Release checklist (planned) |
| [docs/GITHUB_SETUP_GUIDE.md](docs/GITHUB_SETUP_GUIDE.md) | Step-by-step repository setup |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Community standards |
| [CHANGELOG.md](CHANGELOG.md) | Version history |

## Technology (proposed)

Python 3.11+, PySide6 (Qt for Python), Metasploit RPC and a pseudo-terminal for console compatibility, SQLite for local data, Debian-native packaging, pytest and pytest-qt for tests, GitHub Actions for CI.

## Development

Run the current development build on Kali or Debian 13:

```bash
sudo apt install git python3 python3-venv python3-pip \
  python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtwidgets
git clone https://github.com/Karthikeyan01V/metasploit-gui.git
cd metasploit-gui
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
msf-nexus
```

MSF Nexus refuses to run as root. Run it as your normal user. See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for tests and checks, and [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## License

Released under the **BSD 3-Clause License**. See [LICENSE](LICENSE). Third-party components keep their own licences and are listed in `THIRD_PARTY_NOTICES.md` once dependencies are adopted.
