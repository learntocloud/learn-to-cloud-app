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

## Say them out loud

Answering in your head feels smooth. Answering out loud exposes every
place you stall, ramble, or skip a step. Time yourself. Run this in a
terminal, answer the question out loud, and press Enter when you
finish:

```bash
SECONDS=0; read -p "Answer out loud, then press Enter. "; echo "That took $SECONDS seconds."
```

If you see a number much higher than 120, find what to cut. It is
usually the situation.

If you can, record yourself on your phone and listen back. Listen for
three things:

- How long did it take to reach the action?
- How many times did you say "we"?
- Did you finish with a result, or trail off?

Fix one thing, then record it again. Keep a steady rhythm after this
phase too. Practicing one new question a week keeps your stories
sharp for when the interview actually arrives.

Your stories cover the behavioral half of an interview. The other
half is technical questions about the tools on the listing.

## Go deeper

- [Getting a Gig: Your Skills](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#your-skills)
- [Getting a Gig: Selling Them](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#selling-them)
- [AWS recruiters share 10 ways to excel in your interview](https://aws.amazon.com/careers/life-at-aws-recruiters-share-10-ways-to-excel-in-your-aws-in-person-interview)
