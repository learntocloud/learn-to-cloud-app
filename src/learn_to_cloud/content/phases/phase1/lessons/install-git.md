Git tracks every change to your files, so you can see what changed, when,
and why. In cloud work, almost everything lives in Git: application code,
infrastructure definitions, pipeline files. Before you can use it, you need
to install it and tell it who you are.

This is a one-time setup. Do it carefully once and you will rarely think
about it again.

## Install Git

On Ubuntu, including Ubuntu on WSL:

```bash
sudo apt update && sudo apt install git
```

`apt update` refreshes the list of packages your system knows about.
`apt install git` installs Git. `sudo` runs both with administrator rights,
so the terminal asks for your Linux password. Nothing appears as you type it.
That is normal. Type `y` and press Enter if `apt` asks you to confirm.

On macOS, install Apple's Command Line Tools:

```bash
xcode-select --install
```

A window opens. Select **Install** and wait. If you already use
[Homebrew](https://brew.sh), `brew install git` works too.

> [!NOTE]
> On Windows, install Git inside WSL with the Ubuntu command above, and run
> Git from your Ubuntu terminal. That keeps your setup the same as the Linux
> servers you will work on later.

## Verify the install

```bash
git --version
```

You should see something like `git version 2.43.0`. Your number may differ,
and that is fine. If you get `command not found`, run the install again and
open a new terminal.

## Tell Git who you are

Every commit records a name and an email. Git will not let you commit until
you set them. Replace the example values with your own:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

`--global` saves these in a file in your home directory. Every repository on
this computer uses them, unless a repository sets its own.

The email matters more than it looks. GitHub links a commit to your account
only when the commit email matches an email on that account. If it does not
match, your work does not show up on your profile.

If you do not want your personal email in public history, use your GitHub
noreply address instead. Find it under **Settings > Emails** on GitHub. It
ends in `@users.noreply.github.com`. That page also has an option to keep
your email private.

> [!WARNING]
> In a public repository, anyone can read the name and email in every
> commit. Decide which email to use before you make your first commit.

## Set useful defaults

New repositories should start on a branch called `main`. That is what GitHub
uses, and it avoids confusion later:

```bash
git config --global init.defaultBranch main
```

Sometimes Git opens an editor, for example for a merge commit message. Out
of the box, that may be Vim or nano, which surprises a lot of people. Point
it at VS Code instead:

```bash
git config --global core.editor "code --wait"
```

`--wait` tells Git to pause until you close the editor tab. This needs the
`code` command in your terminal, so run `code --version` to check. If it is
missing on macOS or Linux, open VS Code, press Ctrl+Shift+P (Cmd+Shift+P on
macOS), and run **Shell Command: Install 'code' command in PATH**. On WSL,
install the WSL extension in VS Code on Windows, then open a new Ubuntu
terminal.

## Check your settings

```bash
git config --list --show-origin
```

This lists every setting and the file it came from. Look for lines like
these:

```output
file:/home/yourname/.gitconfig    user.name=Your Name
file:/home/yourname/.gitconfig    user.email=you@example.com
file:/home/yourname/.gitconfig    init.defaultbranch=main
file:/home/yourname/.gitconfig    core.editor=code --wait
```

On macOS, the path starts with `/Users/`. Git shows the names in lowercase.
To read a single value, run `git config --global user.email`. To fix a
value, run the same `git config --global` command with the right value.

You are done when `git --version` prints a version number, and
`git config --list --show-origin` shows your name, your email,
`init.defaultbranch=main`, and `core.editor=code --wait` from your global
configuration file.
