Every cloud server you manage will hand you a shell, not a desktop. The
faster you move around in a terminal, the less you fight the tool and the
more you focus on the actual problem. This lesson is reps: open a terminal
on your own machine and use the commands from Phase 0 until they feel normal.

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
  Cmd+Space and type `Terminal`. macOS uses Zsh by default. Everything here
  works the same in Zsh.
- **Linux:** Open the terminal app from your menu. Ctrl+Alt+T works on many
  desktops.

> [!IMPORTANT]
> On WSL, keep your projects in your Linux home directory (`~`), not in
> `/mnt/c`. That path is your Windows drive, and Linux tools are much slower
> there.

## Know where you are

Most terminal mistakes come from one thing: running a command in the wrong
directory. So build the habit of checking first.

```bash
pwd
ls
ls -l
ls -a
```

`pwd` prints where you are. A new terminal starts in your home directory,
such as `/home/yourname` or `/Users/yourname`. `ls` lists what is there.
`-l` adds permissions, owner, size, and date. `-a` shows hidden entries,
whose names start with a dot. You will use `ls -a` in the Learn to Cloud
Linux CTF to find files that a plain `ls` does not show.

Now move around:

```bash
cd /tmp
cd ..
pwd
cd -
cd ~
pwd
```

| Command | Where it takes you             |
| ------- | ------------------------------ |
| `cd ..` | Up one level                   |
| `cd -`  | Back to the previous directory |
| `cd ~`  | Your home directory            |

Plain `cd` with nothing after it also takes you home.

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
file. Use `>>` when you want to add to the end. `cat` prints the file back,
so you should see `Hello from the terminal`.

## Copy, move, and remove

```bash
cp hello.txt notes/hello-copy.txt
mv empty.txt notes/day1/
mv hello.txt greeting.txt
ls -R
```

`cp` copies. `mv` moves, and it is also how you rename: move the file to a
new name in the same directory.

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
```

`man` opens the full manual. Scroll with the arrow keys, search with `/`,
quit with `q`. `--help` prints a short summary. On macOS, `ls --help` may
not work, so use `man ls`. If your Ubuntu system has no manual pages, use
`--help`. I still look up flags all the time. That is normal.

Clean up when you finish:

```bash
cd ~
rm -r ~/terminal-practice
```

You are done when you can open a terminal on your system, build the practice
directory tree, and copy, move, and remove files in it without looking at
this page. You can also find a command's options with `man` or `--help`.
