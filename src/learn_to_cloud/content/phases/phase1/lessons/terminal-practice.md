Almost every cloud server you manage runs Linux, and it hands you a shell, not
a desktop. The faster you move around in a terminal, the less you fight the
tool and the more you focus on the actual problem. This lesson is reps: open a
terminal on your own machine, learn where things are, and use the core
commands until they feel normal.

## Open a terminal

The goal is the same on every system: a Linux-style shell. How you get there
depends on your operating system.

- **Windows:** Install the Windows Subsystem for Linux (WSL). It runs a real
  Ubuntu system next to Windows. Right-click PowerShell and select **Run as
  administrator**. Run `wsl --install`, then restart when Windows asks. Open
  **Ubuntu** from the Start menu and create a Linux username and password. If
  the command fails, follow the
  [WSL install guide](https://learn.microsoft.com/windows/wsl/install).
- **macOS:** Open **Terminal** from Applications > Utilities, or press
  Cmd+Space and type `Terminal`. macOS uses Zsh by default. Almost everything
  here works the same in Zsh.
- **Linux:** Open the terminal app from your menu. Ctrl+Alt+T works on many
  desktops.

> [!IMPORTANT]
> On WSL, keep your projects in your Linux home directory (`~`), not in
> `/mnt/c`. That path is your Windows drive, and Linux tools are much slower
> there.

## Know where you are

Most terminal mistakes come from one thing: running a command in the wrong
place. When I connect to a new machine, I run the same three commands first:

```bash
whoami
hostname
pwd
```

`whoami` prints your user name. `hostname` prints the machine's name. `pwd`
prints your working directory, the directory you are in right now. A new
terminal starts in your home directory, such as `/home/yourname` or
`/Users/yourname`.

Now look around:

```bash
ls
ls -l
ls -la
```

`ls` lists what is in the directory. `-l` adds permissions, owner, size, and
date. `-a` shows everything, including hidden entries. A name that starts with
a dot, such as `.bashrc`, is hidden, and plain `ls` skips it.

> [!TIP]
> Make `ls -la` a habit. Configuration lives in hidden files, and so do
> several flags in the Learn to Cloud Linux CTF.

## Move around the filesystem

Linux has one directory tree. It starts at the root, `/`. There are no drive
letters. You do not need to memorize every directory, but these come up all
the time on Linux servers:

| Path | What it contains |
| --- | --- |
| `/` | The top of the tree. Every path starts here. |
| `/home` | One home directory for each normal user. |
| `/etc` | System-wide configuration files. |
| `/var/log` | Logs from the system and services. |
| `/tmp` | Temporary files. The system can delete them. |
| `/usr/bin` | Most of the commands you run. |
| `/opt` | Optional software from other vendors. |
| `/proc` | Live data about processes and the kernel. |

Use `cd` to move:

```bash
cd /etc
pwd
cd ..
pwd
cd -
cd ~
pwd
```

| Command | Where it takes you |
| --- | --- |
| `cd ..` | Up one level, to the parent directory |
| `cd -` | Back to the previous directory |
| `cd ~` | Your home directory |

Plain `cd` with nothing after it also takes you home.

A path that starts with `/`, such as `/var/log`, is absolute. It works from
anywhere. Any other path is relative to where you are. `cd log` only works if
`log` is inside your working directory. When a command says "No such file or
directory", check `pwd` first. That is the cause more often than not.

## Create and read files

Make a throwaway directory for practice:

```bash
mkdir -p ~/terminal-practice/notes/day1
cd ~/terminal-practice
ls -R
```

`-p` creates every missing parent and does not complain if the directory
exists. `ls -R` lists the whole tree.

```bash
touch empty.txt
echo "Hello from the terminal" > hello.txt
cat hello.txt
```

`touch` creates an empty file. `echo` prints text, and `>` sends it into a
file instead of the screen. Be careful here: `>` replaces whatever was in the
file. Use `>>` when you want to add to the end. `cat` prints the file back, so
you should see `Hello from the terminal`.

## Copy, move, and remove

```bash
cp hello.txt notes/hello-copy.txt
mv empty.txt notes/day1/
mv hello.txt greeting.txt
ls -R
```

`cp` copies. `mv` moves, and it is also how you rename: move the file to a new
name in the same directory.

```bash
rm greeting.txt
rm -r notes/day1
ls -R
```

`rm` deletes a file. `rm -r` deletes a directory and everything inside it.

> [!WARNING]
> There is no recycle bin. `rm` deletes immediately. Run `pwd` and `ls`
> before you delete anything, and read the path twice. Add `-i` if you want
> `rm` to ask first.

## Find files

`ls` shows one directory. `find` searches a whole tree. Add a few files to
search, still inside `~/terminal-practice`:

```bash
echo "flag{practice}" > notes/.secret.txt
echo "hello" > notes/readme.txt
head -c 200000 /dev/zero > big.bin
```

Now search:

```bash
find . -name "*.txt"
find . -type f
find . -type f -size +100k
find . -type f -mtime -1
```

The first command finds names that end in `.txt`, and it finds the hidden one
too. Quote the pattern so the shell does not expand it first. `-type f`
matches regular files, and `-type d` matches directories. `-size +100k`
matches files over 100 KiB. `-mtime -1` matches files changed in the last
24 hours. In the CTF, these filters turn "the flag is somewhere" into one
short list.

Now search the whole system:

```bash
find / -name "*.conf" -type f 2>/dev/null | head
```

You cannot read many system directories, so `find` prints an error for each
one. `2>/dev/null` throws those errors away. `head` keeps the first ten
results.

You may also see `locate`. It searches a prebuilt index, so it is fast. It is
often not installed, and the index can be stale. I reach for `find`.

## Work faster and get help

You do not need to memorize every flag. You need to know how to find them.

- Press Tab to complete names. Type `cd ~/term` and press Tab. Press Tab
  twice to see every match.
- Press the Up arrow to bring back earlier commands. Run `history` to see
  them numbered.
- Run `clear`, or press Ctrl+L, when the screen gets noisy.

```bash
man ls
ls --help
which ls
type cd
```

`man` opens the full manual. Scroll with the arrow keys, search with `/`,
press `n` for the next match, and quit with `q`. `--help` prints a short
summary. On macOS, `ls --help` may not work, so use `man ls`. If your Ubuntu
system has no manual pages, use `--help`.

`which` shows the file that runs for a command name. `type` tells you what
kind of command it is. `cd` is built into the shell, so it has no file. I
still look up flags all the time. That is normal.

Before you clean up, check two things: `find . -name "*.txt"` printed
`./notes/.secret.txt`, and plain `ls notes` skipped it. You should be
able to explain why without scrolling back up.

Clean up when you finish:

```bash
cd ~
rm -r ~/terminal-practice
```

If you can recreate that folder, copy, rename, and remove files without
checking this page, you are ready to set up GitHub Copilot in VS Code
next.
