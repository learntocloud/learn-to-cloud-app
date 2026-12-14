Knowing Git commands is one thing. Using them on a real repository that other
people can see is another. You will copy your GitHub profile README to your
computer, edit it, and push the change back. This is the loop you will use on
every project: pull, change, commit, push.

You learned these commands in Install and practice Git. This time the stakes
are a little higher, because the result shows up on your public profile.

## Authenticate with GitHub

This is the step that trips most people up, so start here. GitHub does not
accept your account password for Git over HTTPS. Git needs a token instead.
You do not want to manage tokens by hand. Let a credential helper create and
store one for you. Pick one option.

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

## Clone your profile repository

Your profile README repository has the same name as your username. Replace
`YOUR-USERNAME` in both places:

```bash
mkdir -p ~/projects
cd ~/projects
git clone https://github.com/YOUR-USERNAME/YOUR-USERNAME.git
cd YOUR-USERNAME
ls
git log --oneline
```

`git clone` downloads the repository and its full history into a new
directory. It also sets `origin` to the GitHub URL, so you do not need
`git remote add`. `ls` shows `README.md`, and the log shows the commits you
made on github.com.

## Start with a pull

Before you change anything, get whatever is on GitHub that you do not have
yet:

```bash
git pull
```

Right after a clone, Git says `Already up to date`. Do it anyway. Build the
habit now. You will edit files on github.com, on another computer, or with
teammates, and a pull at the start saves you from conflicts later.

## Edit the README

Open the repository in VS Code:

```bash
code .
```

The `.` means "this directory". Open `README.md` and replace its content
with a short bio in Markdown:

- A heading with your name
- Two or three sentences about what you are learning and why
- A list of links to your social or professional profiles

Keep it short and true. Save the file and check it in the Markdown preview.

## Commit and push

Back in the terminal, in the repository directory:

```bash
git status
git diff
git add README.md
git commit -m "Update profile README with bio and links"
git push
```

`git status` shows `README.md` as modified. `git diff` shows exactly what you
removed and added. Read it. I still run `git status` and `git diff` before
every commit, because that is where I catch typos and files I did not mean
to change. `git add` stages the file, `git commit` records it, and `git push`
sends it to `origin`. A clone already tracks `origin/main`, so a plain
`git push` is enough.

If the push asks for a username and password, authentication is not set up
yet. Go back to the first section.

If the push is rejected because GitHub has commits you do not have, run
`git pull`, resolve any conflict, and push again.

Open `https://github.com/YOUR-USERNAME` and refresh. Your new bio and
links should appear at the top of your profile, and `git status` in your
local folder should report that `main` is up to date with `origin/main`
with a clean working tree.

That pull-edit-commit-push loop works for every repository you will touch
in this curriculum. Next, you will sign in to your cloud provider from
the terminal the same way you just authenticated to GitHub.
