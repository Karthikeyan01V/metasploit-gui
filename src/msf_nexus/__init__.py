"""MSF Nexus: a desktop GUI for the Metasploit Framework.

MSF Nexus is an independent project. It is not affiliated with, endorsed by or
sponsored by Rapid7. Metasploit is a registered trademark of Rapid7.
"""

from __future__ import annotations

__all__ = ["APP_NAME", "__version__"]

# Single source of truth for the version (PEP 440). pyproject.toml reads it.
__version__ = "0.1.0.dev0"

APP_NAME = "MSF Nexus"
