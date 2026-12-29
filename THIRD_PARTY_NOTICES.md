# Third-Party Notices

MSF Nexus itself is released under the BSD 3-Clause License (see `LICENSE`). It uses the third-party software listed below, which keeps its own licence.

MSF Nexus does not bundle or modify any of these components. They are installed separately, from your distribution's packages or from PyPI, and loaded dynamically at run time, so you can replace them with any compatible version.

## Runtime dependencies

| Component | Used for | Licence | Project |
|---|---|---|---|
| PySide6 (Qt for Python) and the Qt libraries it loads | Desktop user interface | LGPL-3.0 (also offered under GPL and commercial terms) | https://www.qt.io/qt-for-python |

## Development-only tools

These are used to test and check the code. They are not part of the application and are not distributed with it: pytest, pytest-qt, Ruff, mypy, pip-audit.

## Not a dependency

MSF Nexus does not include, link to or copy code from the Metasploit Framework. From v0.2 it will talk to your separately installed framework as a separate process. Metasploit is a registered trademark of Rapid7. MSF Nexus is not affiliated with, endorsed by or sponsored by Rapid7.
