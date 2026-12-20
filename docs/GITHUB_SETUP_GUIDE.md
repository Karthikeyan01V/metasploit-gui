# GitHub Setup Guide (step by step)

This guide is for putting the planning documents into your `metasploit-gui` repository safely, without needing deep Git knowledge. GitHub's menu names change from time to time, so if a label differs slightly, look for the closest match.

**Golden rules:** work on a branch, never push to `main` directly, never overwrite something you have not looked at, never commit secrets.

---

## Shortcut: one command instead of Steps 1 to 6

If you would rather not type the Git commands yourself, `scripts/publish_docs_to_github.py` does Steps 1 to 6 for you. It clones the repository into a temporary folder, **refuses to overwrite any existing file**, scans for secrets, creates the branch, makes four signed-off commits, pushes the branch and opens the pull request. It never pushes to your default branch (except for a completely empty repository, and only if you ask).

```bash
# once: log in and let git use that login
gh auth login
gh auth setup-git
git config --global user.name  "Your Name"
git config --global user.email "you@example.com"

# unzip the package, then from inside the unzipped folder:
python3 scripts/publish_docs_to_github.py --repo <your-username>/metasploit-gui            # dry run, changes nothing
python3 scripts/publish_docs_to_github.py --repo <your-username>/metasploit-gui --apply    # publish
```

Useful options: `--merge-gitignore` (if you already have a `.gitignore`, append only the patterns it lacks, removing nothing), `--skip-existing` (publish new files only, leave yours alone), `--init-empty` (repository has no commits yet), `--no-pr` (push the branch only). Then continue at **Step 7**.

---

## Windows users: publishing from PowerShell

The publishing scripts work on Windows. They do not touch your existing local clone: they make their own temporary clone, push a branch, and open the pull request. Afterwards you update your local clone with `git pull`.

```powershell
# 1. Install the tools once (then close and reopen PowerShell)
winget install --id Git.Git -e
winget install --id GitHub.cli -e
winget install --id Python.Python.3.12 -e

# 2. Log in and tell git who you are
gh auth login
gh auth setup-git
git config --global user.name  "Your Name"
git config --global user.email "you@example.com"

# 3. Unzip the package and run the dry run
Expand-Archive -Path "$HOME\Downloads\msf-nexus-planning-docs.zip" -DestinationPath "$HOME\nexus-docs"
cd "$HOME\nexus-docs\metasploit-gui-docs"
py -3 scripts\publish_docs_to_github.py --repo <your-username>/metasploit-gui --merge-gitignore

# 4. If the dry run looks right, publish
py -3 scripts\publish_docs_to_github.py --repo <your-username>/metasploit-gui --merge-gitignore --apply

# 5. After you merge the pull request on GitHub, update your local clone
cd "D:\path\to\metasploit-gui"
git checkout main
git pull
```

Notes for Windows:

- **Do not copy the files into your clone by hand and commit from there** unless you also copy `.gitattributes`. It keeps line endings as LF, which Debian packaging and shell scripts need. Windows Git otherwise tends to convert files to CRLF.
- **Folder location:** a path such as `D:\Program Files\...` has a space and may need administrator rights for some tools. A short path like `D:\dev\metasploit-gui` avoids both problems. Moving a Git clone is safe: close any editor, move the whole folder, and open it from the new place.
- **Where to write code:** the application needs Linux (`msfconsole` is driven through a pseudo-terminal, PySide6 packages come from Debian, and the `.deb` is built on Debian). Windows is fine for editing and publishing documents. For spikes and TASK-001, use a Kali virtual machine (VirtualBox, VMware or Hyper-V) or WSL2, and clone the repository **inside** that Linux system rather than on a shared Windows folder.

---

## Step 0: One-time preparation

1. **Turn on two-factor authentication** for your GitHub account (a hardware security key is best, an authenticator app is good).
2. Install the tools on your Kali or Debian machine:

   ```bash
   sudo apt update
   sudo apt install git gh unzip
   ```

3. Tell Git who you are (this appears on your commits):

   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```

   Use the no-reply address GitHub offers in *Settings > Emails* if you do not want to publish your real address.
4. Log in with the GitHub CLI:

   ```bash
   gh auth login
   ```

---

## Step 1: Look at what is already in the repository

```bash
git clone https://github.com/<your-username>/metasploit-gui.git
cd metasploit-gui
ls -la
git log --oneline | head
```

If the repository is empty or only has a README, LICENSE or `.gitignore`, continue. (`.gitignore` already exists in yours, so use `--merge-gitignore` with the script, or merge by hand.) **If it contains other files, stop and tell me what is there** so we can avoid overwriting anything. If a `README.md` or `LICENSE` already exists, do not replace it blindly.

---

## Step 2: Create a branch

```bash
git checkout -b docs/initial-planning
```

---

## Step 3: Copy the documents in

Unzip the package somewhere else, then copy the contents into the repository folder:

```bash
unzip ~/Downloads/msf-nexus-planning-docs.zip -d ~/tmp-nexus
cp -rn ~/tmp-nexus/metasploit-gui-docs/. .
```

The `-n` flag means "never overwrite an existing file". If anything was skipped, you will notice it missing from the list below. Check the result:

```bash
git status
```

You should see only new files. If `git status` shows **modified** files, stop and ask.

---

## Step 4: Review before committing

1. Read the files, especially `docs/PLANNING_REVIEW.md` section 8 (decisions you must make).
2. Replace placeholders:
   - `.github/ISSUE_TEMPLATE/config.yml`: change `OWNER` to your GitHub username.
   - `SECURITY.md`: decide whether to add a contact address (private vulnerability reporting is the main channel).
   - `CODE_OF_CONDUCT.md`: add a private contact method if you want one.
3. Check that no secrets slipped in:

   ```bash
   git diff --stat
   grep -rniE "(ghp_|github_pat_|BEGIN (RSA|OPENSSH|PRIVATE) KEY|password *=)" . --include="*" --exclude-dir=.git || echo "nothing suspicious found"
   ```

---

## Step 5: Commit in small, signed pieces

The `-s` adds a "Signed-off-by" line (the project's contribution certificate):

```bash
git add README.md ARCHITECTURE.md ROADMAP.md .gitignore CHANGELOG.md
git commit -s -m "docs: add README, architecture and roadmap"

git add SECURITY.md docs/THREAT_MODEL.md
git commit -s -m "docs: add security policy and threat model"

git add CONTRIBUTING.md AI_DEVELOPMENT_GUIDE.md CODE_OF_CONDUCT.md .github
git commit -s -m "docs: add contributing guides, code of conduct and templates"

git add docs
git commit -s -m "docs: add planning review, ADRs, spike plans and issue list"

git status          # should say: nothing to commit, working tree clean
```

---

## Step 6: Push and open a pull request

```bash
git push -u origin docs/initial-planning
gh pr create --base main --head docs/initial-planning \
  --title "docs: initial planning and architecture" \
  --body "Adds the planning documents. See docs/PLANNING_REVIEW.md."
```

Open the pull request page in your browser and check:

- The **Mermaid diagrams render** in `ARCHITECTURE.md` and `ROADMAP.md`. If one does not, send me its number.
- Links work.
- Only the files you expect are listed.

Merge it when you are satisfied. (The `main` branch can be unprotected for this very first merge, but turn protection on straight afterwards.)

---

## Step 7: Turn on protection and security features

Do these **before** adding any code, and before making the repository public if it is currently private.

| Setting | Where (approximate) | Recommendation |
|---|---|---|
| Protect `main` | *Settings > Branches* or *Rules > Rulesets* | Require pull requests, block force pushes, require status checks once CI exists |
| Private vulnerability reporting | *Settings > Code security* | **Enable** |
| Secret scanning and push protection | *Settings > Code security* | **Enable** |
| Dependabot alerts | *Settings > Code security* | **Enable** |
| Code scanning (CodeQL) | *Settings > Code security* | Enable when there is code |
| Default workflow token permissions | *Settings > Actions > General* | **Read-only** |
| Require approval for workflows from outside contributors | *Settings > Actions > General* | **Require approval** |
| Discussions | *Settings > General* | Optional |

---

## Step 8: Create labels, milestones and issues

`scripts/create_github_issues.py` creates everything from `docs/INITIAL_ISSUES.md`. It uses only the GitHub CLI, makes **no changes unless you pass `--apply`**, and requires you to name the repository explicitly.

```bash
# 1. See what would happen (changes nothing)
python3 scripts/create_github_issues.py --repo <your-username>/metasploit-gui

# 2. Create labels and milestones, plus only the first milestone's issues
python3 scripts/create_github_issues.py --repo <your-username>/metasploit-gui --apply --only M1

# 3. When happy, create the rest (existing issues are skipped)
python3 scripts/create_github_issues.py --repo <your-username>/metasploit-gui --apply
```

It is safe to run again: labels are updated, existing milestones are reused, and issues whose `[NX-xxx]` title already exists are skipped.

---

## Step 9: Decisions you still owe the project

1. ~~Licence~~ Already done: your repository has a BSD 3-Clause `LICENSE`, and the documents match it.
2. Approve the milestone renaming and scope tiers.
3. Approve ADRs 0001 to 0004 (currently *Proposed*).
4. Tell me when you are ready for spike S-001 and TASK-001.

---

## If something goes wrong

- **"I committed the wrong thing."** Nothing is lost. Tell me what happened. If it has not been pushed, `git reset --soft HEAD~1` undoes the last commit while keeping your files.
- **"I pushed a secret."** Treat it as compromised: revoke or rotate it immediately at the provider. Deleting the commit is not enough. Then tell me and we will clean the history.
- **"Merge conflicts."** Stop and send me the output of `git status`.
- **Start over completely.** Delete the branch (`git checkout main && git branch -D docs/initial-planning`) and begin at Step 2. `main` is untouched until you merge.
