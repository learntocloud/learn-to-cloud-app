When you rent a server in the cloud, you rarely get a desktop or a
mouse. You get a command line on a Linux machine. Knowing a few Linux
concepts now will make that command line feel familiar in Phase 1.

## What is Linux?

Many people think Linux is an operating system, like Windows or macOS.
Linux is actually a **kernel**, the core of an operating system. The
kernel controls memory, runs programs, and talks to hardware such as
disks and network cards. Linus Torvalds started it in 1991 and shared its
source code so anyone could read, change, and share it.

## Distributions

A kernel alone is not something you can use. You also need a shell to
type commands into, basic tools, and a package manager to install
software. A **Linux distribution** bundles the Linux kernel with those
pieces into a full operating system. Ubuntu is a Linux distribution. So
are Debian, Fedora, and Red Hat Enterprise Linux. They share core Linux
commands, but their package managers and release schedules differ.

When people say "Linux," they usually mean one of these distributions.
Cloud servers run them because they are widely supported thanks to their
open source nature, run well without a graphical desktop, and come with
built-in tools that make them easy to automate.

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
