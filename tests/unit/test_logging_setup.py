"""Private, rotating, redacting logs."""

from __future__ import annotations

import logging
import os
import stat
from pathlib import Path

import pytest

from msf_nexus.core.logging_setup import REDACTED, redact, setup_logging
from msf_nexus.core.paths import InsecurePathError


@pytest.fixture
def log_file(tmp_path: Path) -> Path:
    return tmp_path / "state" / "msf-nexus" / "msf-nexus.log"


def mode(path: Path) -> int:
    return stat.S_IMODE(os.lstat(path).st_mode)


def test_log_file_and_directory_are_private(log_file: Path) -> None:
    logger = setup_logging(log_file)
    logger.info("hello")
    assert mode(log_file) == 0o600
    assert mode(log_file.parent) == 0o700
    assert "hello" in log_file.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("text", "leaked"),
    [
        ("connecting with password=hunter2", "hunter2"),
        ("token: abc123def456", "abc123def456"),
        ('{"api_key": "sk-live-xyz"}', "sk-live-xyz"),
        ("Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload", "eyJhbGciOiJIUzI1NiJ9"),
        ("SECRET=s3cr3t;other=1", "s3cr3t"),
        # Prefixed names (review finding: these leaked before).
        ("msf_password=abc123", "abc123"),
        ("db-password: abc123", "abc123"),
        ("rpc_pass=abc123", "abc123"),
        ("MSF_RPC_TOKEN=abc123", "abc123"),
        # Credentials inside a URL (review finding: these leaked before).
        ("url=http://msf:hunter2@127.0.0.1:55553/api", "hunter2"),
        ("connecting to https://admin:S3cret@host/x", "S3cret"),
    ],
)
def test_redact_masks_secrets(text: str, leaked: str) -> None:
    result = redact(text)
    assert leaked not in result
    assert REDACTED in result


@pytest.mark.parametrize(
    "text",
    [
        "Loaded 10 pages; kernel 6.12; passed checks",
        "passed=3 bypass=0 compass=north",
        "see https://github.com/Karthikeyan01V/metasploit-gui",
        "contact user@example.org",
    ],
)
def test_redact_leaves_ordinary_text_alone(text: str) -> None:
    assert redact(text) == text


def test_redact_keeps_url_host_visible() -> None:
    assert (
        redact("http://msf:pw@127.0.0.1:55553/api") == f"http://msf:{REDACTED}@127.0.0.1:55553/api"
    )


@pytest.mark.parametrize(
    "hostile",
    [
        "a_" * 50_000 + "x",
        "a-" * 50_000 + "passwordx",
        "http" + "a" * 100_000,
        "://a" * 50_000,
        "password" + " " * 100_000,
        "x" * 200_000,
    ],
)
def test_redact_is_linear_on_hostile_input(hostile: str) -> None:
    """Crafted log text must not stall logging (regex backtracking)."""
    import time

    start = time.perf_counter()
    redact(hostile)
    assert time.perf_counter() - start < 0.5


def test_secrets_never_reach_the_file(log_file: Path) -> None:
    logger = setup_logging(log_file)
    logger.info("RPC login user=msf password=%s", "hunter2")
    try:
        raise ValueError("bad token=topsecret123")
    except ValueError:
        logger.exception("failure")
    content = log_file.read_text(encoding="utf-8")
    assert "hunter2" not in content
    assert "topsecret123" not in content
    assert REDACTED in content


def test_rotated_files_stay_private(log_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    old = os.umask(0)  # worst case: a permissive umask must not leak into new files
    try:
        logger = setup_logging(log_file)
        handler = logger.handlers[0]
        assert isinstance(handler, logging.handlers.RotatingFileHandler)
        handler.maxBytes = 200
        for i in range(40):
            logger.info("line %d %s", i, "x" * 40)
    finally:
        os.umask(old)
    backups = sorted(log_file.parent.glob("msf-nexus.log.*"))
    assert backups, "expected at least one rotated file"
    for path in [log_file, *backups]:
        assert mode(path) == 0o600, path


def test_setup_logging_refuses_symlinked_log(log_file: Path, tmp_path: Path) -> None:
    log_file.parent.mkdir(parents=True)
    target = tmp_path / "elsewhere.log"
    target.write_text("")
    log_file.symlink_to(target)
    with pytest.raises(InsecurePathError, match="symbolic links"):
        setup_logging(log_file)
    assert target.read_text() == ""
