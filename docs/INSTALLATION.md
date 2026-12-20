# Installation

> **Status: Planned. There is no installable release yet.** This page describes the intended experience so that the design, the packaging and the documentation stay aligned. Do not follow it until a release is published.

## What you need

1. A supported system: Kali Linux (primary), Debian 13, or Ubuntu LTS. A platform is supported only if it passes the automated install-and-launch tests listed in the release notes.
2. An existing **Metasploit Framework** installation. MSF Nexus does not bundle, install or modify Metasploit.
3. A normal (non-root) user account. MSF Nexus refuses to run as root by default.

## Step 1: Make sure Metasploit is installed

On Kali Linux, Metasploit is normally preinstalled. If it is missing, install it with Kali's package:

```bash
sudo apt install metasploit-framework
```

On other systems, follow **Rapid7's official installation documentation** (https://docs.metasploit.com/). Read any installer script before you run it. MSF Nexus will never download or run an installer for you.

MSF Nexus looks for the framework in the standard locations (Kali's `/usr/bin/msfconsole`, and Rapid7's `/opt/metasploit-framework/bin/msfconsole`) and lets you choose a path manually.

## Step 2: Install MSF Nexus (planned)

Download the `.deb` and its `SHA256SUMS` (and signature) from the GitHub Releases page, then verify before installing:

```bash
sha256sum -c SHA256SUMS --ignore-missing
sudo apt install ./msf-nexus_<version>-1_all.deb
```

The package is `Architecture: all`, so the same file works on every supported CPU architecture. `apt` installs its dependencies (Python and Qt bindings) from your distribution.

## Step 3: First launch

```bash
msf-nexus
```

The first-launch wizard will:

1. detect your distribution and architecture,
2. locate Metasploit and verify its version,
3. check the database status (read only),
4. ask for your consent before starting a managed Metasploit instance,
5. verify the local connection and show the dashboard.

It never changes your Metasploit configuration. If something is missing, it explains what and how to fix it, and waits for you.

## Updating

Updates come from `apt` (or a newer `.deb`). The application does not update itself.

## Uninstalling

```bash
sudo apt remove msf-nexus
```

Your data stays in `~/.config/msf-nexus`, `~/.local/share/msf-nexus` and `~/.local/state/msf-nexus` until you delete it yourself. Metasploit is not touched.

## Troubleshooting

The planned diagnostics page (Settings > Diagnostics) will show the failing check and the exact reason. Include its output, with secrets removed, when opening an issue.
