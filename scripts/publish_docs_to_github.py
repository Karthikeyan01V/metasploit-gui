#!/usr/bin/env python3
"""Publish the MSF Nexus planning documents to your GitHub repository.

What it does (in this order)
----------------------------
1. Clones your repository into a temporary folder (your working copy is not touched).
2. Looks at what is already there and REFUSES to overwrite any existing file.
3. Scans the files being published for obvious secrets and stops if it finds any.
4. Creates the branch ``docs/initial-planning`` and adds the files in four
   signed-off commits (``git commit -s``).
5. Pushes the branch and opens a pull request. It never pushes to the default
   branch, except for the special empty-repository case (see --init-empty).

Safety properties
-----------------
* DRY RUN by default. Nothing is committed or pushed unless you pass --apply.
* --repo OWNER/NAME is required, so it cannot touch the wrong repository.
* No shell is used. Every command is an argument list.
* Contains no credentials. It uses your existing git and gh logins.
* Existing files are never overwritten. Use --skip-existing to publish
  everything else and leave your existing files as they are.

Typical use
-----------
  gh auth login && gh auth setup-git       # once
  python3 scripts/publish_docs_to_github.py --repo YOU/metasploit-gui
  python3 scripts/publish_docs_to_github.py --repo YOU/metasploit-gui --apply
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BRANCH = "docs/initial-planning"
REPO_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules", ".mypy_cache", ".ruff_cache"}
SECRET_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{30,}"),
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
]
PLACEHOLDER_FILE = ".github/ISSUE_TEMPLATE/config.yml"
PLACEHOLDER = "https://github.com/OWNER/metasploit-gui/"

FIRST = {"README.md", "ARCHITECTURE.md", "ROADMAP.md", ".gitignore", ".gitattributes", "CHANGELOG.md"}
SECOND = {"SECURITY.md", "docs/THREAT_MODEL.md"}
THIRD = {"CONTRIBUTING.md", "AI_DEVELOPMENT_GUIDE.md", "CODE_OF_CONDUCT.md"}


def collect(src: Path) -> list[str]:
    files: list[str] = []
    for path in sorted(src.rglob("*")):
        rel = path.relative_to(src)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.is_symlink():
            raise SystemExit(f"error: refusing to publish symbolic link: {rel}")
        if path.is_file():
            files.append(rel.as_posix())
    return files


def group(files: list[str]) -> list[tuple[str, list[str]]]:
    first = [f for f in files if f in FIRST]
    second = [f for f in files if f in SECOND]
    third = [f for f in files if f in THIRD or f.startswith(".github/")]
    used = set(first) | set(second) | set(third)
    fourth = [f for f in files if f not in used]
    return [
        ("docs: add README, architecture and roadmap", first),
        ("docs: add security policy and threat model", second),
        ("docs: add contributing guides, code of conduct and templates", third),
        ("docs: add planning review, ADRs, spike plans and issue tooling", fourth),
    ]


def scan_for_secrets(src: Path, files: list[str]) -> list[str]:
    hits: list[str] = []
    for rel in files:
        try:
            text = (src / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                hits.append(f"{rel}: matches {pat.pattern[:30]}...")
    return hits


def gitignore_additions(existing: str, ours: str) -> str:
    """Return only the patterns in `ours` that `existing` lacks, each under its section header."""
    have = {ln.strip() for ln in existing.splitlines() if ln.strip() and not ln.lstrip().startswith("#")}
    out: list[str] = []
    header: list[str] = []
    for raw in ours.splitlines():
        line = raw.rstrip()
        if not line.strip():
            header = []
        elif line.lstrip().startswith("#"):
            header.append(line)
        elif line.strip() not in have:
            if header:
                if out:
                    out.append("")
                out.extend(header)
                header = []
            out.append(line)
            have.add(line.strip())
    return "\n".join(out)


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=300, env=env, check=False)
    if check and result.returncode != 0:
        raise SystemExit(f"error: '{' '.join(cmd[:3])} ...' failed:\n{result.stderr.strip() or result.stdout.strip()}")
    return result


def remove_tree(path: Path) -> None:
    """Delete a folder, including read-only git objects (needed on Windows)."""
    for root, dirs, names in os.walk(path):
        for name in dirs + names:
            try:
                os.chmod(os.path.join(root, name), 0o700)
            except OSError:
                pass
    shutil.rmtree(path, ignore_errors=True)


def inside(base: Path, target: Path) -> bool:
    try:
        target.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, help="Target repository as OWNER/NAME")
    ap.add_argument("--src", type=Path, default=Path(__file__).resolve().parent.parent, help="Folder to publish (default: this package)")
    ap.add_argument("--apply", action="store_true", help="Actually commit and push (default is a dry run)")
    ap.add_argument("--skip-existing", action="store_true", help="Publish new files only, never touching files that already exist")
    ap.add_argument("--merge-gitignore", action="store_true", help="If .gitignore already exists, append only the patterns it lacks (never removes or rewrites lines)")
    ap.add_argument("--init-empty", action="store_true", help="If the repository has no commits yet, commit directly to 'main'")
    ap.add_argument("--no-pr", action="store_true", help="Push the branch but do not open a pull request")
    ap.add_argument("--remote-url", help="Override the clone URL (used for testing)")
    args = ap.parse_args()

    if not REPO_RE.match(args.repo):
        print(f"error: --repo must look like OWNER/NAME, got {args.repo!r}", file=sys.stderr)
        return 2
    owner, _, _name = args.repo.partition("/")
    src: Path = args.src.resolve()
    if not src.is_dir():
        print(f"error: source folder not found: {src}", file=sys.stderr)
        return 2
    url = args.remote_url or f"https://github.com/{args.repo}.git"

    if shutil.which("git") is None:
        print("error: 'git' is not installed (sudo apt install git)", file=sys.stderr)
        return 1
    if args.apply:
        for key in ("user.name", "user.email"):
            if not run(["git", "config", "--get", key], check=False).stdout.strip():
                print(f"error: git {key} is not set. Run: git config --global {key} \"...\"", file=sys.stderr)
                return 1

    files = collect(src)
    if not files:
        print("error: nothing to publish", file=sys.stderr)
        return 2
    hits = scan_for_secrets(src, files)
    if hits:
        print("error: possible secrets found. Nothing was published:", file=sys.stderr)
        for h in hits:
            print(f"  - {h}", file=sys.stderr)
        return 2

    tmp = Path(tempfile.mkdtemp(prefix="nexus-publish-"))
    try:
        clone = tmp / "repo"
        run(["git", "clone", "--quiet", url, str(clone)])
        empty = run(["git", "rev-parse", "--verify", "HEAD"], cwd=clone, check=False).returncode != 0
        tracked = set() if empty else set(run(["git", "ls-files"], cwd=clone).stdout.splitlines())
        default_branch = "main" if empty else run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=clone).stdout.strip()

        collisions = [f for f in files if f in tracked or (clone / f).exists()]
        to_add = [f for f in files if f not in collisions]
        merge_text = ""
        if args.merge_gitignore and ".gitignore" in collisions:
            merge_text = gitignore_additions((clone / ".gitignore").read_text(encoding="utf-8"), (src / ".gitignore").read_text(encoding="utf-8"))
            collisions = [c for c in collisions if c != ".gitignore"]

        print(f"Repository     : {args.repo}")
        print(f"Source folder  : {src}")
        print(f"Mode           : {'APPLY' if args.apply else 'DRY RUN (nothing will be changed)'}")
        print(f"Repo state     : {'EMPTY (no commits yet)' if empty else f'{len(tracked)} tracked files, default branch {default_branch}'}")
        print(f"Files to add   : {len(to_add)}")
        print(f"Already exist  : {len(collisions)}")
        for c in collisions:
            print(f"   exists: {c}")
        if merge_text:
            print(f"   merge : .gitignore (append {len(merge_text.splitlines())} lines of missing patterns, nothing removed)")
        elif args.merge_gitignore and ".gitignore" not in collisions and ".gitignore" in files and ".gitignore" not in to_add:
            print("   merge : .gitignore already contains all patterns, left unchanged")

        if collisions and not args.skip_existing:
            print("\nSTOPPED: some files already exist in the repository. Nothing was changed.")
            print("Existing files are never overwritten. Review them, then either remove them from the")
            print("package or re-run with --skip-existing to publish only the new files.")
            print("If the only clash is .gitignore, --merge-gitignore appends just the missing patterns.")
            return 3
        if empty and not args.init_empty:
            print("\nSTOPPED: the repository has no commits, so a pull request is not possible yet.")
            print("Either create a first commit on GitHub (for example 'Add a README'), or re-run with")
            print("--init-empty to commit these documents directly to 'main' (reasonable only because")
            print("there is nothing to protect yet).")
            return 3

        if not empty and run(["git", "ls-remote", "--exit-code", "--heads", "origin", BRANCH], cwd=clone, check=False).returncode == 0:
            print(f"\nSTOPPED: the branch '{BRANCH}' already exists on GitHub (a previous run?). Nothing was changed.")
            print("Open the existing pull request, or delete that branch on GitHub and run this again.")
            return 3

        opens_pr = not empty and not args.no_pr
        if args.apply and opens_pr and shutil.which("gh") is None:
            print("\nSTOPPED before any change: the GitHub CLI 'gh' is needed to open the pull request.", file=sys.stderr)
            print("Install it (sudo apt install gh) and run 'gh auth login', or re-run with --no-pr.", file=sys.stderr)
            return 1

        merge_files = [".gitignore"] if merge_text else []
        plan = [(msg, [f for f in fs if f in to_add or f in merge_files]) for msg, fs in group(files)]
        print()
        for msg, fs in plan:
            if fs:
                print(f"commit: {msg}  ({len(fs)} files)")
        target_branch = "main" if empty else BRANCH
        print(f"\nBranch to push : {target_branch}")

        if not args.apply:
            print("\nDry run complete. Re-run with --apply to commit and push.")
            return 0

        run(["git", "checkout", "-q", "-b", target_branch], cwd=clone)
        for rel in to_add:
            dest = clone / rel
            if not inside(clone, dest):
                raise SystemExit(f"error: unsafe path {rel}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            if rel == PLACEHOLDER_FILE:
                text = (src / rel).read_text(encoding="utf-8").replace(PLACEHOLDER, f"https://github.com/{args.repo}/")
                dest.write_text(text, encoding="utf-8")
            else:
                shutil.copy2(src / rel, dest)
        if merge_text:
            gi = clone / ".gitignore"
            body = gi.read_text(encoding="utf-8")
            if not body.endswith("\n"):
                body += "\n"
            gi.write_text(body + "\n# ---------- Added by MSF Nexus planning documents ----------\n" + merge_text + "\n", encoding="utf-8")
        for msg, fs in plan:
            if not fs:
                continue
            run(["git", "add", "--", *fs], cwd=clone)
            run(["git", "commit", "-q", "-s", "-m", msg], cwd=clone)
            print(f"committed: {msg}")

        run(["git", "push", "-u", "origin", target_branch], cwd=clone)
        print(f"pushed branch: {target_branch}")

        if empty or args.no_pr:
            print("\nDone. No pull request was opened." + (" Documents are on 'main'." if empty else ""))
            return 0
        pr = run([
            "gh", "pr", "create", "--repo", args.repo, "--base", default_branch, "--head", BRANCH,
            "--title", "docs: initial planning and architecture",
            "--body", "Adds the planning documents, ADRs, spike plans and issue tooling. Start with docs/PLANNING_REVIEW.md.",
        ])
        print(f"\nPull request: {pr.stdout.strip()}")
        print("Review it on GitHub (check that the Mermaid diagrams render), then merge.")
        return 0
    finally:
        remove_tree(tmp)


if __name__ == "__main__":
    sys.exit(main())
