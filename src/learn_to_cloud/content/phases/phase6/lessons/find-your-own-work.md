Picture a hiring manager with forty resumes for one junior cloud
role. Ten of them say "Learn to Cloud." Most of those describe the
same Journal API, the same Terraform network, and the same CI/CD
pipeline. Which one does the manager remember at the end of the day?

Finishing a curriculum, a bootcamp, or any course that anyone can
sign up for proves something real. You followed instructions for
months and finished what you started. That is the baseline. It is
not your edge, because thousands of other people can say the same
sentence.

That is okay. Accept it now, before you start applying. Then spend
your energy on the part of your work that nobody else has.

## Look for where you left the outline

Your edge is already sitting in your work. It is the places where
you went further than the lesson asked, the topics that pulled you
in, and the questions you chased on your own.

Start by listing your repositories. Run this from any terminal where
you are signed in to the GitHub CLI:

```bash
gh repo list --limit 50
```

You should see your profile README, your Journal Starter fork, and
anything else you built along the way. The last column shows when
you last pushed to each one.

Open your Journal Starter fork and read your own history:

```bash
git log --no-merges --date=short --format='%ad  %an  %s'
```

Skim for lines with your name. Commit messages are a rough diary.
A message like `fix: retry DB connection on startup` reminds you of
a bug you had to understand before you could fix it. When a commit
looks interesting, see exactly what it touched:

```bash
git show --stat <commit-hash>
```

Do not stop at Git. Check the issues and discussions you opened, the
notes you kept, and the CTF challenges you solved. Some of your best
work never landed in a commit.

## Notice what pulled you in

As you read, ask yourself three questions:

- Where did you lose track of time?
- What did you search for that the lesson never mentioned?
- What broke, and did you fix it your own way?

Those answers matter more than the list of things you completed.
Maybe the AI analysis endpoint made you curious about prompt design.
Maybe a failed rollout in Phase 4 sent you deep into readiness
probes. Maybe you rewrote a Bash script in Python because it got
too hard to read.

## Write it down

Make a folder for everything you create in this phase. You will add
to it in every lesson, and you will review it in the final
lesson.

```bash
mkdir -p ~/job-search
```

Create `~/job-search/beyond-the-outline.md` and fill in one row per
discovery:

```markdown
| Phase | What the lesson asked | What I did beyond it | What I want to try next |
| --- | --- | --- | --- |
| 5 | Deploy the API to Kubernetes | Debugged a readiness probe that returned 404 | Add a rollout alert |
```

The last column is the important one. "I liked Kubernetes" is a
feeling. "I want to see what happens to in-flight requests when a
Pod is killed" is a next step you can actually take.

If a row is thin, that is useful information too. A short list tells
you where to go deeper before you start telling people about it.
Next, you will see what employers ask for. Then you will turn the
strongest row into a few honest sentences about what makes you
different.

## Go deeper

- [What to do after the program? (community discussion)](https://github.com/learntocloud/learn-to-cloud-app/discussions/330#discussioncomment-16742472)
