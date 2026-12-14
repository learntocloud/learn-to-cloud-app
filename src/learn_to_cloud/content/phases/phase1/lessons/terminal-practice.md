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
place. When I connect to a new machine, I run these commands first:

```bash
whoami
hostname
pwd
ls -la
```

`whoami` prints your user name. `hostname` prints the machine's name. `pwd`
prints your working directory. A new terminal starts in your home directory,
such as `/home/yourname` or `/Users/yourname`. `ls` lists the directory. `-l`
adds permissions, owner, size, and date. `-a` also shows hidden entries, whose
names start with a dot, such as `.bashrc`.

> [!TIP]
> Make `ls -la` a habit. Configuration lives in hidden files, and so do
> several flags in the Learn to Cloud Linux CTF.

## Move around the filesystem

Linux has one directory tree. It starts at the root, `/`. There are no drive
letters. These directories come up all the time on Linux servers:

| Path | What it contains |
| --- | --- |
| `/home` | One home directory for each normal user. |
| `/etc` | System-wide configuration files. |
| `/var/log` | Logs from the system and services. |
| `/tmp` | Temporary files. The system can delete them. |
| `/usr/bin` | Most of the commands you run. |
| `/opt` | Optional software from other vendors. |
| `/proc` | Live data about processes and the kernel. |

Use `cd` to move, and `pwd` to check where you landed:

```bash
cd /etc     # Go to an absolute path
cd ..       # Go up one level, to the parent directory
cd -        # Go back to the previous directory
cd ~        # Go to your home directory (plain cd does the same)
pwd
```

A path that starts with `/`, such as `/var/log`, is absolute. It works from
anywhere. Any other path is relative to your working directory. When a command
says "No such file or directory", check `pwd` first.

## Work with files

Make a throwaway directory, then create, copy, move, and remove files in it:

```bash
mkdir -p ~/terminal-practice/notes/day1
cd ~/terminal-practice
touch empty.txt
echo "Hello from the terminal" > hello.txt
cat hello.txt
cp hello.txt notes/hello-copy.txt
mv empty.txt notes/day1/
mv hello.txt greeting.txt
rm greeting.txt
rm -r notes/day1
ls -R
```

- `mkdir -p` creates every missing parent and does not fail if the directory
  exists.
- `touch` creates an empty file.
- `>` sends output into a file and replaces its content. `>>` adds to the end.
- `cat` prints a file.
- `cp` copies. `mv` moves, and it also renames.
- `rm` deletes a file. `rm -r` deletes a directory and everything inside it.
- `ls -R` lists the whole tree.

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
find . -name "*.txt"
find . -type f -size +100k
find . -type f -mtime -1
find / -name "*.conf" -type f 2>/dev/null | head
```

`-name` matches names, including hidden ones. Quote the pattern so the shell
does not expand it first. `-type f` matches regular files, and `-type d`
matches directories. `-size +100k` matches files over 100 KiB. `-mtime -1`
matches files changed in the last 24 hours. In the CTF, these filters turn
"the flag is somewhere" into one short list.

The last command searches the whole system. You cannot read many system
directories, so `2>/dev/null` throws away the permission errors. `head` keeps
the first ten results.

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
