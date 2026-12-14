Someone asks what you have been working on. You say, "Oh, just some
cloud stuff. I deployed an API." The conversation moves on. You did
something interesting, but you described it in a way nobody will
remember.

The project you are excited about is your best asset in a job
search. Interviewers remember enthusiasm and specifics. This lesson
turns your project into a story you can tell in 30 seconds or in 5
minutes, and makes sure the repo backs it up.

## Pick the project

Open `~/job-search/uniqueness.md`. Pick the project you would talk
about even if nobody was hiring. It does not have to be the biggest
thing you built. It has to be the one you light up about.

If you finished the "Find your own work" lesson with nothing of your
own yet, pick the Learn to Cloud project where you went furthest
beyond the instructions, and keep building on it.

## Write the story

Create `~/job-search/project-story.md` and answer five questions in
short notes:

```markdown
## What it is

(One sentence a non-engineer would understand.)

## Why I built it

(The problem, or what made me curious.)

## How it works

(The main parts and how a request or job moves through them.)

## What was hard

(One real problem, what I tried, and what finally worked.)

## What I'd do next

(What I would add or change with more time.)
```

"Why I built it" matters more than people expect. It is what makes
the project yours. "The lesson told me to" is not a reason. "I wanted
to see what it would cost to run this for a month" is.

"What was hard" is your built-in behavioral story. If it is already
in `stories.md`, reuse it. If it is not, add it there too.

"What I'd do next" shows you think beyond the current version. It
also gives the interviewer an easy follow-up question, and you
already know the answer.

## Tell it at two lengths

The **30-second version** is for events and the end of your
introduction. It is the first two answers and one detail from the
third. End with something that makes people ask a question.

The **5-minute version** is for "Walk me through a project" in an
interview. Use all five parts. Draw the architecture the same way you
practiced in "Explain your technical work," following one request
through the system.

Say both versions out loud. Record the long one and listen back. Do
you sound like you care about it? If you sound bored, the interviewer
will be too. Pick a different project, or find the part that excited
you and lead with it.

## Make the repo back it up

Anyone you talk to might look up the project later. Make sure what
they find matches the story. Check what a visitor sees first:

```bash
gh repo view YOUR-USERNAME/YOUR-REPO
```

```output
name:	learntocloud/journal-starter
description:	A starter project to help you practice Python + API skills
--
# Learn to Cloud Phase 3 Capstone: Journal API
```

That example shows a real public repo. The description and the top
of the README are the first things people read. Your README should
cover what the project is, why you built it, an architecture diagram
or screenshot, and how to run it. Your `project-story.md` notes are a
good first draft.

If the description is empty or out of date, set it, and add a few
topics so the repo is easier to find:

```bash
gh repo edit YOUR-USERNAME/YOUR-REPO --description "One clear sentence about what it does" --add-topic terraform,kubernetes
```

Then pin the repo on your GitHub profile so it is the first thing
people see. Go to your profile, select **Customize your pins**, and
choose it.

> [!TIP]
> Before you share the link, check that there are no secrets in the
> repo or its history. Turn on GitHub secret scanning and push
> protection, as your Phase 6 runbook recommends. If you find a
> secret, rotate it first, then clean up the history.

You now have stories, notes on the tools, an introduction, and a
project you can talk about. Last, you will build a routine that keeps
all of it moving.

## Go deeper

- [Getting a Gig: Building Them](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#building-them)
- [Managing your profile README](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme)
- [Pinning items to your profile](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/pinning-items-to-your-profile)
