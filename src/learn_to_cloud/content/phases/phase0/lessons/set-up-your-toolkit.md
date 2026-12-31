Day one of cloud work is not clicking cloud menus. It is a code editor, a
terminal, and a way to write notes people can read. This lesson sets all
three up on your own machine: VS Code as your editor, a Linux-style shell
for practice reps, and Markdown for the notes you will keep for the rest
of the curriculum.

## Install VS Code

Download and install VS Code from
[code.visualstudio.com](https://code.visualstudio.com/). Accept the
default options during install.

On Windows, VS Code runs on the Windows side and reaches into your Ubuntu
system through the **WSL extension**. Install the extension after your
terminal setup below, then open folders inside Ubuntu with it. On macOS
and Linux, no extension is needed.

## Open a terminal

Almost every cloud server you manage runs Linux, and it hands you a shell, not
a desktop. The goal is the same on every system: a Linux-style shell. How you
get there depends on your operating system.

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

`~` is short for your home directory, so `~/terminal-practice` means
`/home/yourname/terminal-practice`. It works from anywhere, which is why these
lessons put practice folders there.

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

## Write with Markdown

Markdown is plain text with a few symbols that turn into formatting. That is
the whole idea. GitHub uses it for READMEs, issues, and pull requests, so it
is how people will read about your cloud projects. Clear writing is part of
the job, and Markdown is where most of it happens.

You do not need every feature. Learn the ones below and you can write almost
any README.

### Structure text

Start a line with `#` to make a heading. More `#` characters mean a smaller
heading. A blank line separates paragraphs.

```markdown
# Project notes

## Setup

This is the first paragraph.

This is the second paragraph.
```

Use one `#` heading as the document title, then `##` and `###` for sections.
Do not skip levels. Screen readers and tables of contents depend on that
order.

Emphasis and inline code:

```markdown
This word is *italic*, this word is **bold**, and `ls -la` is code.
```

Put commands, file names, and values in backticks. Readers can then tell
exactly what to type.

### Make lists and quotes

```markdown
- Install Git
- Set up VS Code
  - Install the WSL extension

1. Open a terminal.
2. Run `pwd`.
3. Run `ls`.

- [x] Create a GitHub account
- [ ] Push my first commit

> This line is a blockquote.
```

Start bullets with `-`, and indent two spaces to nest. Number steps with
`1.`, `2.`, and so on. A task list uses `- [ ]` for open items and `- [x]`
for done items. GitHub shows them as check boxes, which makes them handy for
tracking your own progress. A line that starts with `>` is a quote.

### Add links, images, and code blocks

```markdown
[Learn to Cloud](https://learntocloud.guide)

![Diagram of my app](images/diagram.png)
```

A link is text in square brackets, then the URL in parentheses. An image is
the same, with `!` in front. The bracket text becomes alt text. It describes
the image for screen readers and when the image fails to load, so make it
say something useful.

Code blocks matter most for cloud work. Every README you write will show
someone how to run something. Fence the code with three backticks and name
the language:

````markdown
```bash
mkdir demo
cd demo
```
````

The language name turns on syntax highlighting. Use `bash` for shell
commands, `python` for Python, and `yaml` for YAML.

### Add tables

Use a table when you are comparing things. Do not use one just to make text
look organized.

```markdown
| Command | Purpose                 |
| ------- | ----------------------- |
| `pwd`   | Print the current path  |
| `ls`    | List directory contents |
```

Pipes separate the columns. The row of dashes separates the header from the
data. The columns do not have to line up, but aligned columns are easier to
read as plain text.

## Practice: write your first notes file

Create a notes file and open it in VS Code:

```bash
mkdir -p ~/markdown-practice
cd ~/markdown-practice
touch notes.md
code notes.md
```

If `code` is not found, open VS Code, use **File > Open Folder** to open
`~/markdown-practice`, and create `notes.md` there.

Write notes about the terminal commands you practiced above. Include:

- A `#` title and two `##` sections
- One bold word and one inline code value
- A bullet list and a task list
- A link to a page you find useful
- A fenced `bash` code block with two commands
- A two-column table
- A blockquote

Press Ctrl+Shift+V (Cmd+Shift+V on macOS) to open the preview. Check
that every heading, list, task list, link, syntax-highlighted code
block, and table renders cleanly. If a code block shows up as plain
text, check that both fences have three backticks and a blank line
before them.

Keep `notes.md`. You will reuse it in later lessons, starting with Git, so
you can track every edit and share it on GitHub.
