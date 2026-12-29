"""Allow ``python -m msf_nexus``."""

from __future__ import annotations

import sys

from msf_nexus.main import main

if __name__ == "__main__":
    sys.exit(main())
