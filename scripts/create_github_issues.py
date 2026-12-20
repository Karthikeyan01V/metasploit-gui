#!/usr/bin/env python3
"""Create GitHub labels, milestones and issues from docs/INITIAL_ISSUES.md.

Safety properties
-----------------
* DRY RUN by default. Nothing is changed on GitHub unless you pass --apply.
* The target repository must be named explicitly with --repo OWNER/NAME.
* Uses only the GitHub CLI ("gh"). No shell is ever invoked: every command is
  an argument list. Issue text is passed on stdin, never on a command line.
* Idempotent: labels are updated, milestones are reused, and issues whose
  "[NX-xxx]" title already exists are skipped.
* Contains no credentials. Authentication is handled by "gh auth login".

Examples
--------
  python3 scripts/create_github_issues.py --repo me/metasploit-gui
  python3 scripts/create_github_issues.py --repo me/metasploit-gui --apply --only M1
  python3 scripts/create_github_issues.py --repo me/metasploit-gui --apply
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ISSUES_FILE = Path(__file__).resolve().parent.parent / "docs" / "INITIAL_ISSUES.md"

# name -> (colour without '#', description)
LABELS: dict[str, tuple[str, str]] = {
    "type:feature": ("1d76db", "New capability"),
    "type:bug": ("d73a4a", "Something is broken"),
    "type:docs": ("0075ca", "Documentation"),
    "type:security": ("b60205", "Security-related work"),
    "type:spike": ("fbca04", "Time-boxed experiment that answers a question"),
    "type:refactor": ("c5def5", "Internal restructuring"),
    "type:test": ("bfd4f2", "Tests and fixtures"),
    "type:packaging": ("5319e7", "Debian packaging"),
    "type:ci": ("ededed", "Continuous integration and release automation"),
    "area:ui": ("a2eeef", "Presentation layer"),
    "area:services": ("a2eeef", "Application layer"),
    "area:integration": ("a2eeef", "Framework integration (RPC, PTY, detection)"),
    "area:security": ("a2eeef", "Policy gate, audit, secrets, sanitizers"),
    "area:storage": ("a2eeef", "Local SQLite storage"),
    "area:core": ("a2eeef", "Paths, logging, errors, settings"),
    "area:packaging": ("a2eeef", "Packaging and distribution"),
    "area:docs": ("a2eeef", "Documentation"),
    "status:planned": ("e4e669", "Designed, not started"),
    "status:prototype": ("e4e669", "Exists but incomplete"),
    "status:blocked": ("d93f0b", "Waiting on something else"),
    "status:needs-decision": ("d93f0b", "Maintainer decision required"),
    "priority:must": ("b60205", "Required for v1.0"),
    "priority:should": ("d93f0b", "Wanted for v1.0 if time allows"),
    "priority:could": ("0e8a16", "Nice to have, v1.x"),
    "effort:S": ("c2e0c6", "Days"),
    "effort:M": ("c2e0c6", "One to two weeks"),
    "effort:L": ("c2e0c6", "Three to four weeks"),
    "effort:XL": ("c2e0c6", "More than a month"),
    "good first issue": ("7057ff", "Good for newcomers"),
    "help wanted": ("008672", "Extra attention is needed"),
    "ai-friendly": ("0e8a16", "Small, self-contained, clear acceptance criteria"),
}

REPO_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
MILESTONE_RE = re.compile(r"^### (M\d+) — (.+?)(?: \((v[^)]+)\))?\s*$")
ISSUE_RE = re.compile(r"^\*\*(NX-\d{3}) · (.+?)\*\*(?: · (.*))?$")
LABEL_RE = re.compile(r"`([^`]+)`")


@dataclass
class Milestone:
    key: str
    name: str
    release: str

    @property
    def title(self) -> str:
        return f"{self.key} - {self.name}"

    @property
    def description(self) -> str:
        suffix = f" Target release: {self.release}." if self.release else ""
        return f"{self.name}.{suffix} See ROADMAP.md."


@dataclass
class Issue:
    ident: str
    title: str
    labels: list[str]
    milestone: Milestone
    body_lines: list[str] = field(default_factory=list)

    @property
    def full_title(self) -> str:
        return f"[{self.ident}] {self.title}"

    @property
    def body(self) -> str:
        text = "\n\n".join(self.body_lines).strip()
        if not text:
            text = (
                "Details and acceptance criteria will be refined before work starts. "
                "See `ROADMAP.md` for the goals and acceptance criteria of this milestone."
            )
        footer = (
            f"---\nMilestone: {self.milestone.title}\n"
            f"Source: `docs/INITIAL_ISSUES.md` ({self.ident}). Status: Planned."
        )
        return f"{text}\n\n{footer}\n" if text else f"{footer}\n"


def parse(path: Path) -> tuple[list[Milestone], list[Issue]]:
    lines = path.read_text(encoding="utf-8").splitlines()

    # Only parse the "## 4. Issues by milestone" section.
    start = next(i for i, ln in enumerate(lines) if ln.startswith("## 4."))
    end = next((i for i, ln in enumerate(lines) if i > start and ln.startswith("## 5.")), len(lines))
    section = lines[start + 1 : end]

    milestones: list[Milestone] = []
    issues: list[Issue] = []
    current_ms: Milestone | None = None
    current: Issue | None = None
    paragraph: list[str] = []

    def flush_paragraph() -> None:
        nonlocal paragraph
        if current is not None and paragraph:
            current.body_lines.append(" ".join(paragraph))
        paragraph = []

    for line in section:
        ms = MILESTONE_RE.match(line)
        if ms:
            flush_paragraph()
            current = None
            current_ms = Milestone(ms.group(1), ms.group(2).strip(), ms.group(3) or "")
            milestones.append(current_ms)
            continue
        im = ISSUE_RE.match(line)
        if im:
            flush_paragraph()
            if current_ms is None:
                raise ValueError(f"Issue {im.group(1)} appears before any milestone")
            labels = LABEL_RE.findall(im.group(3) or "")
            current = Issue(im.group(1), im.group(2).strip(), labels, current_ms)
            issues.append(current)
            continue
        if current is None:
            continue
        if not line.strip():
            flush_paragraph()
        else:
            paragraph.append(line.strip())
    flush_paragraph()
    return milestones, issues


def validate(milestones: list[Milestone], issues: list[Issue]) -> list[str]:
    problems: list[str] = []
    seen: set[str] = set()
    for issue in issues:
        if issue.ident in seen:
            problems.append(f"duplicate id {issue.ident}")
        seen.add(issue.ident)
        for label in issue.labels:
            if label not in LABELS:
                problems.append(f"{issue.ident}: unknown label '{label}'")
        if len(issue.full_title) > 250:
            problems.append(f"{issue.ident}: title too long")
    if len(milestones) != len({m.title for m in milestones}):
        problems.append("duplicate milestone titles")
    return problems


def gh(args: list[str], *, input_text: str | None = None) -> str:
    """Run the GitHub CLI with an argument list (never through a shell)."""
    result = subprocess.run(
        ["gh", *args],
        input=input_text,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    if result.returncode != 0:
        first = " ".join(args[:3])
        raise RuntimeError(f"gh {first} ... failed: {result.stderr.strip()}")
    return result.stdout


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, help="Target repository as OWNER/NAME")
    ap.add_argument("--apply", action="store_true", help="Actually make changes (default is a dry run)")
    ap.add_argument("--only", metavar="MX", help="Only create issues for one milestone, for example M1")
    ap.add_argument("--file", type=Path, default=ISSUES_FILE, help="Path to INITIAL_ISSUES.md")
    ap.add_argument("--delay", type=float, default=1.5, help="Seconds to wait between issue creations")
    args = ap.parse_args()

    if not REPO_RE.match(args.repo):
        print(f"error: --repo must look like OWNER/NAME, got {args.repo!r}", file=sys.stderr)
        return 2

    milestones, issues = parse(args.file)
    problems = validate(milestones, issues)
    if problems:
        print("error: INITIAL_ISSUES.md has problems:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 2

    if args.only:
        wanted = args.only.upper()
        if wanted not in {m.key for m in milestones}:
            print(f"error: unknown milestone {args.only!r}", file=sys.stderr)
            return 2
        issues = [i for i in issues if i.milestone.key == wanted]

    mode = "APPLY" if args.apply else "DRY RUN (no changes will be made)"
    print(f"Repository : {args.repo}")
    print(f"Mode       : {mode}")
    print(f"Labels     : {len(LABELS)}")
    print(f"Milestones : {len(milestones)}")
    print(f"Issues     : {len(issues)}\n")

    if not args.apply:
        for m in milestones:
            print(f"[milestone] {m.title}  ({m.release or 'no release tag'})")
        print()
        for i in issues:
            print(f"[issue] {i.full_title}  -> {i.milestone.key}  labels={', '.join(i.labels)}")
        print("\nDry run complete. Re-run with --apply to create these.")
        return 0

    if shutil.which("gh") is None:
        print("error: the GitHub CLI 'gh' is not installed (sudo apt install gh)", file=sys.stderr)
        return 1
    try:
        gh(["auth", "status"])
    except RuntimeError as exc:
        print(f"error: not logged in to GitHub. Run 'gh auth login' first.\n{exc}", file=sys.stderr)
        return 1

    # 1. Labels (create or update)
    for name, (colour, desc) in LABELS.items():
        gh(["label", "create", name, "--color", colour, "--description", desc, "--force", "--repo", args.repo])
    print(f"Labels ready ({len(LABELS)}).")

    # 2. Milestones (reuse if the title exists)
    existing_ms = {
        t.strip()
        for t in gh(["api", f"repos/{args.repo}/milestones?state=all&per_page=100", "--paginate", "--jq", ".[].title"]).splitlines()
        if t.strip()
    }
    for m in milestones:
        if m.title in existing_ms:
            print(f"Milestone exists: {m.title}")
            continue
        gh(["api", f"repos/{args.repo}/milestones", "-f", f"title={m.title}", "-f", f"description={m.description}", "-f", "state=open"])
        print(f"Milestone created: {m.title}")

    # 3. Issues (skip any whose [NX-xxx] id is already in a title)
    existing_titles = gh(["issue", "list", "--repo", args.repo, "--state", "all", "--limit", "1000", "--json", "title", "--jq", ".[].title"])
    created = skipped = 0
    for issue in issues:
        if f"[{issue.ident}]" in existing_titles:
            skipped += 1
            print(f"Skip (exists): {issue.full_title}")
            continue
        cmd = ["issue", "create", "--repo", args.repo, "--title", issue.full_title, "--body-file", "-", "--milestone", issue.milestone.title]
        for label in issue.labels:
            cmd += ["--label", label]
        url = gh(cmd, input_text=issue.body).strip()
        created += 1
        print(f"Created: {issue.full_title}  {url}")
        time.sleep(max(args.delay, 0))

    print(f"\nDone. Created {created}, skipped {skipped}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
