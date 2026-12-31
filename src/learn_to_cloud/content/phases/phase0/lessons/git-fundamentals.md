You now have local notes in VS Code, and soon you will have scripts,
infrastructure files, and application code. Without version control, one
bad edit can erase working code with no way back. Git records every
change so you can see what changed, when, and why. You will install Git,
configure your identity, work on a branch, push to GitHub, and update your
public profile README with the pull-edit-commit-push loop.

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

Check the install:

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
only when the commit email matches a verified email on that account. If it
does not match, your work does not show up on your profile.

If you do not want your personal email in public history, use your GitHub
noreply address instead. Find it under **Settings > Emails** on GitHub. It
ends in `@users.noreply.github.com`.

> [!WARNING]
> In a public repository, anyone can read the name and email in every
> commit. Decide which email to use before you make your first commit.

## Set useful defaults

```bash
git config --global init.defaultBranch main
git config --global core.editor "code --wait"
```

The first line makes new repositories start on a branch called `main`, which
is what GitHub uses. The second line makes Git open VS Code when it needs a
message from you, instead of Vim or nano. `--wait` tells Git to pause until
you close the editor tab.

The editor setting needs the `code` command, so run `code --version` to check.
If it is missing on macOS or Linux, open VS Code, press Ctrl+Shift+P
(Cmd+Shift+P on macOS), and run **Shell Command: Install 'code' command in
PATH**. On WSL, install the WSL extension in VS Code on Windows, then open a
new Ubuntu terminal.

Check your settings:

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

To fix a value, run the same `git config --global` command with the right
value.

## Create a repository

Run the rest of this lesson in a new practice directory, not in an existing
project.

```bash
mkdir ~/git-practice
cd ~/git-practice
git init
```

Git creates a `.git` directory for the repository's history and settings. The
repository starts on `main` because of the default you set.

## Make a commit

Create a file, inspect the repository, and stage the file:

```bash
echo "My Git practice" > notes.txt
git status
git add notes.txt
git status
git commit -m "Add practice notes"
```

Git keeps your work in three places. The working tree is your project
folder, the files you see and edit. The staging area holds what goes into
the next commit. `git add` copies a file there exactly as it is right now.
`git commit` saves everything in the staging area as a new snapshot in
history. `git status` compares the three: a new file Git has never seen is
untracked, an edit only in the working tree is unstaged, and an edit you
have added is staged. A later edit is not part of that snapshot until you
stage and commit it.

## Inspect changes and history

```bash
echo "I am learning to use Git." >> notes.txt
git diff
git add notes.txt
git diff --staged
git commit -m "Expand practice notes"
git log --oneline
git status
```

`git diff` compares the working tree with the staging area.
`git diff --staged` compares the staging area with the last commit. The
log shows your commits, newest first. After the commit, status should
report a clean working tree.

```pipeline
caption: Where each version of notes.txt lives
blocks:
  - label: echo "My Git practice" > notes.txt
    columns: [location, file, value]
    lines:
      - ["Working tree", "My Git practice", ""]
      - ["Staging area", "", "(empty)"]
      - ["Last commit", "", "(none yet)"]
    note: The new file is only in the working tree
  - label: git add notes.txt
    columns: [location, file, value]
    lines:
      - ["Working tree", "My Git practice", ""]
      - ["Staging area", "My Git practice", ""]
      - ["Last commit", "", "(none yet)"]
    note: The staging area gets a copy of the file
  - label: git commit -m "Add practice notes"
    columns: [location, file, value]
    lines:
      - ["Working tree", "My Git practice", ""]
      - ["Staging area", "My Git practice", ""]
      - ["Last commit", "My Git practice", ""]
    note: The commit saves it, and all three places match
  - label: echo "I am learning to use Git." >> notes.txt
    columns: [location, file, value]
    lines:
      - ["Working tree", "My Git practice\nI am learning to use Git.", ""]
      - ["Staging area", "My Git practice", ""]
      - ["Last commit", "My Git practice", ""]
    note: The new line is only in the working tree
  - label: git add notes.txt
    columns: [location, file, value]
    lines:
      - ["Working tree", "My Git practice\nI am learning to use Git.", ""]
      - ["Staging area", "My Git practice\nI am learning to use Git.", ""]
      - ["Last commit", "My Git practice", ""]
    note: The new line is staged for the next commit
    kind: accent
```

## Work on a branch

A branch lets you make a change without moving the `main` branch.

```bash
git switch -c add-goal
echo "Goal: use Git with confidence." >> notes.txt
git add notes.txt
git commit -m "Add a learning goal"
git switch main
cat notes.txt
```

On `main`, the file does not yet include the goal. Merge the branch and
inspect the result:

```bash
git merge add-goal
cat notes.txt
git log --oneline --graph --all
```

The goal is now on `main`. If Git reports a merge conflict, it has stopped
before completing the merge. Read `git status`, resolve the marked lines in
the file, stage the resolved file, and run `git commit`.

## Authenticate with GitHub

GitHub does not accept your account password for Git over HTTPS. Git needs a
token instead. Let a credential helper create and store one for you. Pick one
option.

**Option 1: GitHub CLI (recommended).** Install `gh` with the
[official instructions](https://github.com/cli/cli#installation) for your
system. Then run:

```bash
gh auth login
```

Choose **GitHub.com**, then **HTTPS**. Answer **Yes** when it asks to
authenticate Git with your GitHub credentials. Choose **Login with a web
browser**, copy the one-time code, and paste it into the page that opens.
Then check:

```bash
gh auth status
```

You should see that you are logged in to `github.com` with your username.

**Option 2: Git Credential Manager.** Install it with the
[official instructions](https://github.com/git-ecosystem/git-credential-manager#install).
They cover how WSL can use the Windows install. The first time you push, Git
opens a browser so you can sign in.

> [!WARNING]
> Never paste a token into a file, a commit, or a chat. Let `gh` or the
> credential manager store it for you.

## Share the repository

Create a new, empty repository on GitHub. Do not initialize it with a README,
license, or `.gitignore`: your local repository already has commits. Copy its
HTTPS repository URL from GitHub.

In the next command, replace the example URL with the URL you copied:

```bash
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git remote -v
git push -u origin main
```

`origin` is a local name for the remote repository. The first push sets the
upstream branch, so later commits can be sent with `git push`. If the push
asks for a username and password, authentication is not set up yet. Go back
to the previous section. Refresh the GitHub repository page and check that
`notes.txt` and your commits appear.

> [!WARNING]
> Do not put passwords, tokens, or other secrets in this repository. Git
> history can retain committed content even after you remove it from a file.

## Clone, pull, edit, and push

Most of the time, the repository already exists on GitHub. Practice that loop
on a live public repository: your GitHub profile README. Its repository has
the same name as your username. Replace `YOUR-USERNAME` in both places:

```bash
mkdir -p ~/projects
cd ~/projects
git clone https://github.com/YOUR-USERNAME/YOUR-USERNAME.git
cd YOUR-USERNAME
git pull
code .
```

`git clone` downloads the repository and its full history. It also sets
`origin` and the upstream branch, so you do not need `git remote add` or
`-u`. `git pull` gets changes from GitHub that you do not have yet. Right
after a clone, it reports `Already up to date`. Run it anyway at the start of
every session. You will edit files on github.com, on another computer, or with
teammates, and a pull first prevents conflicts later.

In VS Code, replace the content of `README.md` with a short bio in Markdown:

- A heading with your name
- Two or three sentences about what you are learning and why
- A list of links to your social or professional profiles

Save the file. Then review, commit, and push:

```bash
git status
git diff
git add README.md
git commit -m "Update profile README with bio and links"
git push
```

Read the diff before every commit. That is where you catch typos and files
you did not mean to change. If the push is rejected because GitHub has
commits you do not have, run `git pull`, resolve any conflict, and push
again.

## Check your work

Before moving on, verify these things:

- `git config --list --show-origin` shows your name, email, `main`, and
  editor.
- In `~/git-practice`, `cat notes.txt` on `main` includes the merged goal,
  and GitHub shows the same file and commits.
- `https://github.com/YOUR-USERNAME` shows your new bio and links.
- `git status` in your profile repository reports that `main` is up to date
  with `origin/main` and the working tree is clean.

If your GitHub profile does not link the commits to your account, check the
email in `git log -1` against your verified emails on GitHub.

Use the pull-edit-commit-push loop for every repository in this curriculum.
Next, you will sign in to your cloud provider from the terminal.
