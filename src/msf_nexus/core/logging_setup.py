"""Rotating, private (0600) log files with secret redaction.

The log lives in the XDG state directory (see ``core.paths``). Every file the
handler creates, including rotated backups, is opened with mode 0600 and never
through a symbolic link. A filter masks values that look like credentials
before anything is written.

Redaction is a safety net, not a licence to log secrets: code must still never
pass credentials to the logger.

Standard library only (``core`` layer).
"""

from __future__ import annotations

import io
import logging
import os
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

from msf_nexus.core.paths import PRIVATE_FILE_MODE, create_private_file, ensure_private_dir

__all__ = [
    "LOGGER_NAME",
    "PrivateRotatingFileHandler",
    "RedactingFilter",
    "redact",
    "setup_logging",
]

LOGGER_NAME = "msf_nexus"
MAX_BYTES = 1024 * 1024  # 1 MiB per file
BACKUP_COUNT = 5
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
REDACTED = "***REDACTED***"

# key=value, key: value and "key": "value" forms for common secret names,
# including prefixed names such as msf_password, db-password or rpc_pass.
_REDACT_NAMES = (
    r"pass(?:word|wd|phrase)?|secret|token|api[_-]?key|access[_-]?key|"
    r"private[_-]?key|auth(?:orization)?|credentials?|cookie|session[_-]?id"
)
_KEY_VALUE = re.compile(
    rf"""(?ix)
    (?P<key>(?:(?<=[_-])|\b)(?:{_REDACT_NAMES})\b["']?)
    (?P<sep>\s*[:=]\s*)
    (?P<value>(?:(?:bearer|basic)\s+)?(?:"[^"]*"|'[^']*'|[^\s,;&]+))
    """
)
_BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}")
# Credentials embedded in a URL: scheme://user:password@host
# Anchored on the literal "://" so matching stays linear on long input.
_URL_USERINFO = re.compile(r"://([^\s/@:]*):[^\s/@]*@")


def redact(text: str) -> str:
    """Mask values that look like credentials in ``text``."""
    text = _URL_USERINFO.sub(lambda m: f"://{m.group(1)}:{REDACTED}@", text)
    text = _KEY_VALUE.sub(lambda m: f"{m.group('key')}{m.group('sep')}{REDACTED}", text)
    return _BEARER.sub(lambda m: f"{m.group(1)} {REDACTED}", text)


class RedactingFilter(logging.Filter):
    """Replace a record's message with a redacted copy."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        if record.exc_info and not record.exc_text:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if record.exc_text:
            record.exc_text = redact(record.exc_text)
        record.msg = redact(message)
        record.args = None
        return True


class PrivateRotatingFileHandler(RotatingFileHandler):
    """A ``RotatingFileHandler`` whose files are always mode 0600."""

    def _open(self) -> io.TextIOWrapper:
        path = Path(self.baseFilename)
        create_private_file(path)
        flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC
        fd = os.open(path, flags, PRIVATE_FILE_MODE)
        return open(fd, "a", encoding=self.encoding or "utf-8", errors=self.errors)


def setup_logging(log_file: Path, level: int = logging.INFO) -> logging.Logger:
    """Configure the application logger and return it.

    Calling it again replaces the previous handlers, so it is safe in tests.
    """
    ensure_private_dir(log_file.parent)

    logger = logging.getLogger(LOGGER_NAME)
    for old in list(logger.handlers):
        logger.removeHandler(old)
        old.close()

    handler = PrivateRotatingFileHandler(
        log_file, maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    handler.addFilter(RedactingFilter())

    logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger
