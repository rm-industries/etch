---
title: Getting started with Etch
description: Preview two links in a temporary home, then create a repository with a pinned engine.
publishedAt: 2026-09-22T12:00:00Z
tags:
  - Etch
  - Getting started
draft: false
---

## Try a preview

Install Git and Python 3.9 or newer. This checks out the current source on macOS
or Linux. Only the plan command uses a temporary home.

```sh
git clone https://github.com/rm-industries/etch.git
cd etch
HOME="$(mktemp -d)" ./etch plan --repo examples/minimal --profile developer --verbose
```

Look for proposed links to `~/.gitconfig` and `~/.local/bin/etch` and skips for
Windows actions. Planning applies no actions and downloads no installers.
It can run inspection commands and load trusted Python plugins. A temporary
home does not sandbox that code. Review unfamiliar repositories first.

### Native Windows

On Windows 11 x64 with CPython 3.9–3.14, use PowerShell. This example has
not been verified on native Windows. It restores your profile path after planning.

```powershell
git clone https://github.com/rm-industries/etch.git
Set-Location etch
$original = $env:USERPROFILE
try {
    $env:USERPROFILE = (New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString())) -ErrorAction Stop).FullName
    python -S etch plan --repo examples/minimal --profile developer --verbose
} finally {
    $env:USERPROFILE = $original
}
```

Expect Windows launcher links and a PATH script in the plan. Applying symlinks
requires Developer Mode or symlink privileges. See [Windows support](../windows.md)
for native commands. WSL follows Linux rules.

## Set up your own repository

Etch is pre-1.0. Choose **Use this template → Create a new repository** on the
[Etch template](https://github.com/rm-industries/etch-template). Replace the
placeholders below. The recursive clone includes the pinned engine submodule,
so your Git and launcher modules use a specific revision.

```sh
git clone --recurse-submodules https://github.com/YOU/YOUR-DOTFILES.git
cd YOUR-DOTFILES
```

## Review before applying

On macOS or Linux, run these commands in your new repository:

```sh
./etch
./etch doctor --profile developer
```

Bare `./etch` displays the developer plan. It does not apply changes. Review
`modules/git/files/gitconfig` and any existing home configuration before proceeding.
Review the launcher and any opaque commands too. Apply has no automatic rollback.
A conflicting existing file is refused rather than silently replaced.

```sh
./etch apply --profile developer
```

A second apply skips declarative state that is already satisfied. Opaque commands
can still report execution; inspect their behavior separately.

## Keep ownership explicit

Edit modules, profiles, and defaults in your consumer repository. Update its
engine pin deliberately. After initialization, Etch requires Python 3.9 or newer;
there is no runtime pip installation. Individual providers may require external tools.

The [template README](https://github.com/rm-industries/etch-template#readme)
explains submodule initialization, CI checks, and updating the engine.

## Next steps

Read [modules and profiles](modules-and-profiles.md), then the [user guide](user-guide.md).
The [CLI reference](../cli.md) explains selection and output options. For Windows,
review [the supported launcher, paths and privilege rules](../windows.md) before
using a POSIX consumer template. Use [updates and submodules](../submodules.md)
when maintaining an initialized checkout; updating does not apply configuration.
