Almost every cloud server you touch runs Linux, and you will usually reach it
through a shell. No desktop, no file browser. So the first skill is simple:
know where you are, see what is around you, and find what you need.

Use an Ubuntu terminal, either native Ubuntu or Ubuntu on WSL.

## Know where you are

When I connect to a new machine, I run the same three commands first:

```bash
whoami
hostname
pwd
```

`whoami` prints your user name. `hostname` prints the machine's name. `pwd`
prints your working directory, the directory you are in right now. A new
terminal usually starts in your home directory, such as `/home/alex`.

Now look around:

```bash
ls
ls -la
```

`ls` lists what is in the directory. `ls -la` lists everything, in long
format, with owner, size, date, and permissions. The important word is
*everything*. A name that starts with a dot, such as `.bashrc`, is a hidden
file. Plain `ls` skips it.

> [!TIP]
> Make `ls -la` a habit. Configuration lives in hidden files, and so do
> several flags in the Learn to Cloud Linux CTF.

## Move around the filesystem

Linux has one directory tree. It starts at the root, `/`. There are no drive
letters. You do not need to memorize every directory, but these come up all
the time:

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
cd
pwd
```

`..` is the parent directory. `cd` on its own takes you home. `~` is also a
short name for home.

A path that starts with `/`, such as `/var/log`, is absolute. It works from
anywhere. Any other path is relative to where you are. `cd log` only works
if `log` is inside your working directory. When a command says "No such file
or directory", check `pwd` first. That is the cause more often than not.

## Get help without leaving the terminal

You will forget flags. Everyone does. The answers are already on the machine:

```bash
man ls
ls --help
which ls
type cd
type ls
```

`man` opens the manual page. Press `/` to search, `n` for the next match, and
`q` to quit. `--help` gives a shorter summary, and most commands support it.

`which` shows the file that runs for a command name. `type` tells you what
kind of command it is. `cd` is built into the shell, so it has no file. `ls`
is a program in `/usr/bin`, and it may also be an alias.

## Find files

`ls` shows one directory. `find` searches a whole tree. Build something small
to search:

```bash
mkdir -p ~/basics-practice/notes
cd ~/basics-practice
echo "flag{practice}" > notes/.secret.txt
echo "hello" > notes/readme.txt
head -c 200000 /dev/zero > big.bin
```

Now search it:

```bash
find . -name "*.txt"
find . -type f
find . -type f -size +100k
find . -type f -mtime -1
```

The first command finds names that end in `.txt`, and it finds the hidden
one too. Quote the pattern so the shell does not expand it first. `-type f`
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

You may also see `locate`. It searches a prebuilt index, so it is fast. It
is often not installed, and the index can be stale. I reach for `find`.

Clean up when you finish:

```bash
cd ~
rm -r ~/basics-practice
```

You are done when `find` listed `./notes/.secret.txt` before the cleanup,
and you can explain why plain `ls notes` did not show it.
