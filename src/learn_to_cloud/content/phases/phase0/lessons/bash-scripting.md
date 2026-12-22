A Bash script is a text file of commands you would otherwise type by hand.
If you run the same five commands twice, that is a script waiting to happen.
Cloud work is full of these: setup steps, health checks, backups. You will
build one small, useful script step by step.

Use an Ubuntu terminal, native or in WSL. Make a practice directory:

```bash
mkdir -p ~/script-practice
cd ~/script-practice
```

## Your first script

Open a new file with `nano report.sh` and add two lines:

```bash
#!/usr/bin/env bash
echo "Report started"
```

The first line is the shebang. It tells Linux which program should run the
file. Now make it executable and run it:

```bash
chmod +x report.sh
./report.sh
```

Why `./`? The shell only searches `PATH` for commands, and your current
directory is not in it. `./` says "this one, right here."

## Variables, input, and arguments

Replace the file contents with this:

```bash
#!/usr/bin/env bash
name="disk report"
echo "Running: $name"
echo "Arguments: $#"
echo "First: $1"
echo "All: $@"
read -r -p "Your initials: " initials
echo "Requested by $initials"
```

Run `./report.sh ~/script-practice "a b"`. `$1` is the first argument, `$#`
counts them, and `$@` is all of them. `read` waits for you to type a line.

Quote your variables, as in `"$1"`. Without quotes, a value with spaces
splits into separate words, and things break in confusing ways. Single
quotes go further and stop expansion, so `echo '$HOME'` prints `$HOME`.

## Decisions and loops

`if` with `[[ ]]` tests a condition. These are the tests you will use most:

| Test | True when |
| --- | --- |
| `-f "$p"` | `$p` is a regular file |
| `-d "$p"` | `$p` is a directory |
| `-z "$s"` | `$s` is empty |
| `"$a" == "$b"` | the strings match |
| `$n -gt 5` | the number is greater than 5 |

`for` repeats for each item in a list. `while` repeats until a condition
fails:

```bash
for f in /etc/*.conf; do echo "$f"; done
count=1
while [[ $count -le 3 ]]; do echo "$count"; count=$((count + 1)); done
```

## Exit codes

Every command reports back a number when it finishes. `0` means success.
Anything else means something went wrong. `$?` holds the last one:

```bash
ls /nonexistent
echo $?
```

By default, a script keeps going after a failure. That is rarely what you
want. I start almost every script with `set -euo pipefail`. `-e` stops on
the first failed command. `-u` treats an unset variable as an error. `-o
pipefail` makes a pipeline fail if any part of it fails.

## Build the report script

Now put it together. This script takes a directory and reports its size,
file count, and largest items:

```bash
#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 DIRECTORY" >&2
  exit 1
}

[[ $# -eq 1 ]] || usage
dir="$1"

if [[ ! -d "$dir" ]]; then
  echo "Error: $dir is not a directory" >&2
  exit 2
fi

total=$(du -sh "$dir" | cut -f1)
files=$(find "$dir" -type f | wc -l)

echo "Report for $dir on $(date +%F)"
echo "Total size: $total"
echo "Files: $files"
echo "Largest items:"
for item in $(du -s "$dir"/* 2>/dev/null | sort -rn | head -3 | cut -f2); do
  echo "  $(du -sh "$item" | cut -f1)  $item"
done
```

`usage` is a function, and you call it by name. `$(...)` runs a command and
drops its output into place. `>&2` sends errors to standard error, where
they belong. Test every path:

```bash
./report.sh /usr/share/doc
./report.sh /nonexistent; echo "exit: $?"
./report.sh; echo "exit: $?"
```

You should see a report, then exit code `2`, then the usage line and exit
code `1`. Try `./report.sh /etc` too. `du` cannot read some files there, so
`set -e` stops the script early. That is `-e` doing its job.

> [!NOTE]
> The `for` loop splits on spaces, so file names with spaces break it.
> ShellCheck will tell you about it.

Install [ShellCheck](https://www.shellcheck.net/) with
`sudo apt install shellcheck`, then run `shellcheck report.sh`. It catches
the mistakes everyone makes, including me. Read each warning, fix it, and
re-run your three test commands (valid directory, missing directory, and
no argument) to verify the exit codes still behave as expected.

Bash shines for short glue scripts like this one. Once a script starts
parsing complex data or managing lots of state, switch to Python. You
will practice that in Phase 2; first, learn how Linux packs and inspects
archive files.
