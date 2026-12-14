When you rent a server in the cloud, you rarely get a desktop or a
mouse. You get a text prompt on a Linux machine. Knowing a few Linux
concepts now will keep that prompt from feeling foreign in Phase 1.

## What is Linux?

An operating system manages a computer's hardware and runs programs.
**Linux** is the kernel, the core layer that manages memory, processes,
and devices. People often say "Linux" to mean a full operating system
built around that kernel.

Linus Torvalds started the Linux kernel in 1991. Its source code is open,
so anyone can read, change, and share it under its license. A large
community and many organizations maintain the software around it. Cloud
servers run Linux because it is reliable without a graphical desktop,
runs well in automation, and supports most server software.

## Distributions

A **Linux distribution** bundles the kernel with a package manager,
utilities, and default configuration. Ubuntu and Debian are common
distributions. Fedora and Red Hat Enterprise Linux are other examples.
They share core Linux commands, but their package managers and release
schedules differ.

You do not need to master every distribution. Start with one, such as
Ubuntu, and learn how to read its documentation.

## Try a terminal

A **terminal** is the window where you type commands. A **shell** reads
and runs those commands. The commands below run in a Linux shell:

- On Linux, open your terminal app.
- On Windows, open a Linux distribution in Windows Subsystem for Linux
  (WSL).
- On macOS, use a Linux virtual machine if you have one. The macOS
  terminal has similar commands, but it is not Linux.

If you do not have a Linux environment yet, read the commands now and
come back after Phase 1 terminal setup. Run them in your own home
directory, not on a shared server.

```bash
pwd
mkdir cloud-practice
cd cloud-practice
echo "Hello, cloud" > notes.txt
cat notes.txt
ls
cd ..
```

`pwd` prints your current directory. `mkdir` creates `cloud-practice`,
and `cd` moves into it. `echo` writes a line into `notes.txt`, and `cat`
prints that file.

You should see output like this:

```output
/home/yourname
Hello, cloud
notes.txt
```

`ls` proves the file exists inside `cloud-practice`. `cd ..` moves you
back to the parent directory.

> [!WARNING]
> The `>` symbol overwrites a file's contents without asking. Use it
> only with a practice file you are willing to replace.

If `cat notes.txt` reports `No such file or directory`, run `pwd` first.
Most beginner terminal errors happen because you are in a different
directory than you expected.

Before moving on, remove the practice folder with `rm -r cloud-practice`
only after `pwd` confirms you are back in your home directory. One
machine running Linux is a start, but cloud apps rarely live on one
machine alone. Next, you will trace how machines talk over a network.

## Go deeper

These resources are optional:

- [Linux Documentary](https://www.youtube.com/watch?v=zPt_e9Cdk08)
- [Bash scripting and command line for beginners](https://www.freecodecamp.org/news/bash-scripting-tutorial-linux-shell-script-and-command-line-for-beginners/)
