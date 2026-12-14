An interviewer leans in and asks, "Tell me about a time you had to
learn something quickly." You know you have an answer somewhere. You
spend ten seconds searching your memory, grab the first story that
shows up, and start with the background. Three minutes later you are
still explaining the background.

An interview is about communicating your skills. If you have to find
the story on the spot, you are spending your attention on recall
instead of on telling it well. You want to be prepared, not
preparing during the interview.

## Use a simple shape

Most behavioral answers fit one structure, called **STAR**:

- **Situation.** Where were you, and what was going on?
- **Task.** What were you responsible for?
- **Action.** What did you do, step by step, and why?
- **Result.** How did it turn out, and what did you learn?

Aim for about two minutes. Spend a sentence or two on the situation
and task. Spend most of your time on the action, because that is the
part the interviewer is actually grading. End with a result, even if
the result is a lesson.

Say "I," not "we." Your team may have shipped the project, but the
interviewer is trying to hire you. Name what you did.

## Gather your raw material

You have more stories than you think. Look in four places:

- **Past jobs.** A help desk ticket you closed, an angry customer you
  calmed down, a process you made faster. Jobs outside tech count.
- **Learn to Cloud.** A CTF challenge that stumped you, a failing
  pipeline, a rollout that would not go ready.
- **Your own work.** Everything in `~/job-search/beyond-the-outline.md`
  and `~/job-search/uniqueness.md`.
- **Everything else.** Volunteering, school projects, open source, a
  community you help run.

## Write 4 to 6 stories

Create `~/job-search/stories.md`. Write each story as short notes,
not a script. Notes help you remember the beats. A script makes you
sound like you are reading.

```markdown
## The rollout that would not go ready

- Situation: Phase 5, rolling out a new version of parcel-api.
- Task: I had to get the new version live without downtime.
- Action: (what I checked first, what I found, what I changed, and why)
- Result: (what happened, and what I would do differently next time)
```

Cover a range. You want at least one technical problem, one time you
learned something fast, one time you worked with other people, and
one mistake you owned. Interviewers ask about failure more often than
most people expect.

For each story, check the action. "I fixed the bug" is a summary.
"I saw the old Pods were still serving, read the new Pod's events,
found the readiness probe was hitting `/missing`, and fixed the path
in the manifest" is an action. Concrete details make an answer sound
like something that really happened, because it did.

## Map your stories to the universal questions

A few questions show up in almost every interview:

- Tell me about a time you implemented something.
- Tell me about a difficult challenge and how you overcame it.
- Tell me about a time you gave or received feedback, and how you
  handled it.
- Tell me about a time you made a mistake.
- Tell me about a time you had to learn something quickly.

Add a table at the top of `stories.md` that maps each question to the
story you would use. One story can answer more than one question. If
a question has no story yet, that is your next one to write.

## Write your project story

Interviewers also ask, "Walk me through a project." Pick the project
you would talk about even if nobody was hiring, usually the one in
`uniqueness.md`. It does not have to be the biggest thing you built.
It has to be the one you light up about.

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

"What was hard" is a behavioral story too. Reuse it from
`stories.md`, or add it there.

"What I'd do next" shows you think beyond the current version, and
it hands the interviewer a follow-up you already know how to answer.

Tell it at two lengths:

- **30 seconds** for events. Use the first two answers and one
  detail from the third. End with something that invites a question.
- **5 minutes** for "Walk me through a project." Use all five parts.
  In the next lesson, you will practice drawing the architecture by
  following one request through it.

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

## Say them out loud

Answering in your head feels smooth. Answering out loud exposes every
place you stall, ramble, or skip a step. Time yourself. Run this in a
terminal, answer the question out loud, and press Enter when you
finish:

```bash
SECONDS=0; read -p "Answer out loud, then press Enter. "; echo "That took $SECONDS seconds."
```

If a story runs much past 120 seconds, find what to cut. It is
usually the situation. Say the project story at both lengths too.

If you can, record yourself on your phone and listen back. Listen for
these things:

- How long did it take to reach the action?
- How many times did you say "we"?
- Did you finish with a result, or trail off?
- Do you sound like you care? If you sound bored, the interviewer
  will be too.

Fix one thing, then record it again. Keep a steady rhythm after this
phase too. Practicing one new question a week keeps your stories
sharp for when the interview actually arrives.

Your stories cover the behavioral half of an interview. The other
half is technical questions about the tools and systems you built.

## Go deeper

- [Getting a Gig: Your Skills](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#your-skills)
- [Getting a Gig: Building Them](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#building-them)
- [AWS recruiters share 10 ways to excel in your interview](https://aws.amazon.com/careers/life-at-aws-recruiters-share-10-ways-to-excel-in-your-aws-in-person-interview)
- [Pinning items to your profile](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/pinning-items-to-your-profile)
