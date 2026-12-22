On Linux, you rarely download an installer from a website. You ask a package
manager for software by name. It is the same on a cloud virtual machine and
in a container image, so the steps here show up everywhere.

Use an Ubuntu terminal, native or WSL. Commands that change the system need
`sudo`.

## The mental model

A package is an archive with a program, its files, and a list of what else
it needs. Those other packages are its dependencies. A repository is a
server that publishes packages, plus an index of what it has. Your system
keeps a list of repositories it trusts.

The package manager connects the two. It reads the index, downloads the
package and its dependencies, installs them, and remembers what it did. That
memory is the real benefit. It can remove software cleanly later.

On Ubuntu, the tool you use is `apt`. It calls a lower-level tool, `dpkg`,
to install each package file.

## Update, then upgrade

These two commands sound alike. They are not.

```bash
sudo apt update
apt list --upgradable
sudo apt upgrade
```

`apt update` downloads the latest index from each repository. It installs
nothing. `apt list --upgradable` shows what has a newer version.
`apt upgrade` installs those versions. Always run `update` first, or `apt`
works from an old index. I run `update` before every install, out of habit.
Read the summary before you enter `Y`.

## Find and install a package

Practice with `tree`. It is small and harmless.

```bash
apt search tree
apt show tree
```

`apt search` matches names and descriptions, so expect many results.
`apt show` gives one package's version, size, dependencies, and description.
Install it and try it:

```bash
sudo apt install tree
which tree
tree -L 1 ~
```

`tree` draws a directory as a tree. `-L 1` keeps it to one level. Now confirm
the system knows about it:

```bash
apt list --installed | grep tree
dpkg -l tree
```

`apt list --installed` prints every installed package, and `grep` filters
it. `apt` also warns that its output format can change. For a quick check
like this, you can ignore that. In `dpkg -l`, the `ii` at the start of the
line means installed.

## Remove a package

```bash
sudo apt remove tree
sudo apt purge tree
sudo apt autoremove
```

`apt remove` deletes the program but can keep its system configuration.
`apt purge` deletes the configuration too. Files in your home directory stay
either way. `apt autoremove` deletes dependencies that nothing needs
anymore.

> [!WARNING]
> Read the package list before you confirm a removal. Removing one package
> can also remove others that depend on it.

## Where repositories are defined

```bash
ls /etc/apt/sources.list.d/
cat /etc/apt/sources.list.d/ubuntu.sources
```

Each file in `/etc/apt/sources.list.d/` defines one or more repositories.
Ubuntu 24.04 and newer use `.sources` files like `ubuntu.sources`. On 22.04
and older, run `cat /etc/apt/sources.list` instead. Each entry has a URL, a
release name, and components such as `main` and `universe`.

Some vendors run their own repository. Adding one takes three steps. You
download the vendor's public GPG key. You add a file to
`/etc/apt/sources.list.d/` that names the repository and that key. Then you
run `sudo apt update`. The key lets `apt` check that each package really
came from that vendor and was not changed.

> [!IMPORTANT]
> Only follow repository instructions from the vendor's official site. A
> repository you trust can install anything as root on your machine.

## Other package managers

Ubuntu also has `snap`. Snaps bundle their own dependencies and update
automatically. Some software is only available that way. On macOS, most
developers use Homebrew and the `brew` command. Different names, same
idea: search, install, update, remove.

Run `dpkg -l tree` after `apt purge tree` and `apt autoremove` to verify
the package is gone (no `ii` line). Knowing how packages get installed
and removed is half of managing a Linux server; next, look at who is
allowed to read, edit, and run the files those packages leave behind.
