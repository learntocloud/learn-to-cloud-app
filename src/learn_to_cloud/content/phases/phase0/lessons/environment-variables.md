Environment variables are named values a program reads when it starts. Cloud
tools, containers, and apps all get their settings this way, including API
keys. Once you understand how they flow from your shell to a program, a lot
of "it works on my machine" problems stop being mysterious.

Use an Ubuntu terminal, native or in WSL.

## See what is already set

Your shell starts with dozens of variables. Look at a few:

```bash
env | head
printenv HOME
echo "$HOME"
echo "$USER $SHELL"
```

`env` prints every environment variable as `NAME=value`. `printenv NAME`
prints one. In the shell, a `$` before a name swaps in its value. Names are
uppercase by convention. In the CTF, a flag can hide in a variable, so
`env` is worth a look.

## Shell variables and environment variables

This is the part that confuses people. A shell variable lives only in your
current shell. An environment variable is copied to every program that shell
starts. `export` is the difference.

```bash
GREETING=hello
echo "$GREETING"
bash -c 'echo "child sees: $GREETING"'
export GREETING
bash -c 'echo "child sees: $GREETING"'
```

No spaces around `=`. The first `bash -c` starts a child shell, and it sees
nothing. After `export`, it prints `hello`. You can do both at once with
`export GREETING=hello`.

```pipeline
caption: Which shells can see GREETING?
blocks:
  - label: GREETING=hello
    columns: [location, value, scope, terminal]
    lines:
      - ["Your shell", "GREETING=hello", "shell only", ""]
      - ["Output", "", "", "(nothing)"]
    note: GREETING exists in your shell only
  - label: echo "$GREETING"
    columns: [location, value, scope, terminal]
    lines:
      - ["Your shell", "GREETING=hello", "shell only", ""]
      - ["Output", "", "", "hello"]
    note: "echo prints its value: hello"
  - label: "bash -c 'echo \"child sees: $GREETING\"'"
    columns: [location, value, scope, terminal]
    lines:
      - ["Your shell", "GREETING=hello", "shell only", ""]
      - ["Child", "GREETING not set", "", ""]
      - ["Output", "", "", "child sees:"]
    note: The child shell does not get it
  - label: export GREETING
    columns: [location, value, scope, terminal]
    lines:
      - ["Your shell", "GREETING=hello", "exported", ""]
      - ["Child", "(exited)", "", ""]
      - ["Output", "", "", "(nothing)"]
    note: New children now get GREETING
  - label: "bash -c 'echo \"child sees: $GREETING\"'"
    columns: [location, value, scope, terminal]
    lines:
      - ["Your shell", "GREETING=hello", "exported", ""]
      - ["New child", "GREETING=hello", "", ""]
      - ["Output", "", "", "child sees: hello"]
    note: A new child shell gets a copy
    kind: accent
```

If a program cannot see a variable you set, check whether you exported it.
That is the fix more often than not.

Remove a variable with `unset`:

```bash
unset GREETING
echo "value: $GREETING"
```

## How the shell finds commands

When you type `ls`, the shell does not search your whole disk. It checks
each directory in `PATH`, in order, and runs the first match.

```bash
echo "$PATH" | tr ':' '\n'
which ls
```

`tr` swaps each colon for a newline, so you get one directory per line.
`which` shows the exact file that runs. Now make a home for your own tools
and put it first:

```bash
mkdir -p ~/bin
printf '#!/bin/sh\necho "hello from my tool"\n' > ~/bin/mytool
chmod +x ~/bin/mytool
export PATH="$HOME/bin:$PATH"
mytool
which mytool
```

Always keep `$PATH` in the new value. If you leave it out, even `ls` stops
working in that terminal. Close it and open a new one to recover.

## Make it stick

Everything so far disappears when you close the terminal. To keep a setting,
add it to `~/.bashrc`, which Bash reads every time it opens.

```bash
echo 'export PATH="$HOME/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

Use `>>` to append. A single `>` would wipe the file. `source` reruns it in
your current shell, so you do not need a new terminal.

> [!TIP]
> Ubuntu's default `~/.profile` already adds `~/bin` to `PATH` at login if
> the directory exists. Check with `grep bin ~/.profile`.

One more variable you will meet: `PS1` sets your prompt.

```bash
PS1='\u@\h:\w\$ '
```

`\u` is your user, `\h` the host, and `\w` the current directory. That
change only lasts for this session. Customizing your prompt is fun, but you
can skip it for now.

## Keep secrets in .env files

Most apps read settings from a `.env` file, one `NAME=value` per line. You
will see this pattern in every Learn to Cloud project.

```bash
mkdir -p ~/env-practice
cd ~/env-practice
printf 'APP_MODE=dev\nAPI_KEY=replace-me\n' > .env
set -a
source .env
set +a
printenv APP_MODE
echo ".env" >> .gitignore
```

`set -a` exports every variable set until `set +a`. The `.gitignore` line
tells Git never to track the file.

> [!WARNING]
> Never commit a `.env` file or a real key. Bots scan public repositories
> for leaked keys within minutes. Commit a `.env.example` with placeholder
> values instead.

Open a brand-new terminal, stay in a different directory such as `/tmp`,
and run `mytool`. If it prints `hello from my tool`, your `PATH` change
stuck across sessions. If it says `command not found`, check `~/.bashrc`
and confirm you exported `PATH` with `$HOME/bin` included. Remove
`~/env-practice` when you finish.

Next, you will combine commands, variables, and exit codes into reusable
Bash scripts.
