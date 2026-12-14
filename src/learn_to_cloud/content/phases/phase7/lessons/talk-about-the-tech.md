You told the interviewer you have used Terraform. They nod and ask,
"What happens if two people run `terraform apply` at the same time?"
You did run Terraform. You never had to think about that question.

Interviewers do not stop at "have you used it." They ask one level
deeper to see whether you understand the tool or only followed the
steps. The good news is that you have done the work. You need to put
it into words before someone asks.

## Start from the listings

Open the output from `count_skills.py` in the "Research target roles"
lesson. Pick the skills that showed up in at least half of your
listings, plus anything in your `favorites/` listings that the script
missed. That is your list.

## Write a note for each tool

Create `~/job-search/tech-notes.md`. Give every tool its own heading
and answer the same four questions:

```markdown
## Terraform

- What it is: (one sentence, no jargon you cannot explain)
- Why teams use it: (the problem it solves)
- Where I used it: (phase, project, and what I built with it)
- One level deeper: (a question an interviewer could ask next, and my answer)
```

The first two lines show you understand the tool. The third line
proves you have touched it. The fourth line is where interviews are
won.

For Terraform, a good "one level deeper" question is the one at the
top of this lesson. The Terraform state lesson in Phase 5 answers it:
a remote backend with locking stops two runs from writing the same
state at once. For Docker, it might be the difference between an
image and a container. For Kubernetes, it might be what a readiness
probe does during a rollout. Go back to the lessons where you used
each tool. Your notes and commit history are your study guide.

## Be honest about gaps

Some listings will name tools you have not used. Do not bluff. An
experienced interviewer can tell within two follow-up questions, and
a caught bluff costs you more than an honest gap.

Instead, connect the gap to something you know:

```text
I haven't used Ansible in production. In Phase 4, I configured a VM
by hand with a systemd service and Caddy, and I used Terraform to
provision infrastructure, so I understand the problem it solves. In a
lab, I'd write a playbook that repeats that VM setup.
```

That answer is honest, shows related experience, and shows how you
learn. Add a short gap answer like this to `tech-notes.md` for any
tool you have not used yet. Then go close the gap if it shows up on
most of your listings.

## Practice without help

Once your notes are written, close them. Pick a random tool and
explain it out loud:

```bash
grep '^## ' ~/job-search/tech-notes.md | sort -R | head -n 1
```

```output
## Kubernetes
```

Talk through all four questions without looking. If you stall, that
is the line to study. Run the command again for the next tool.

Practice without autocomplete and without AI. In a live interview,
you will usually have neither.

> [!IMPORTANT]
> AI policies differ by company and by round. Some companies ban AI
> during interviews and disqualify candidates who use it. Others
> provide an AI tool in specific rounds. Many encourage AI for
> preparation. If a company has not told you a round allows AI,
> assume it does not, and ask your recruiter before the interview.

Using AI to prepare is a good idea. Ask it to quiz you on a tool
from your list, or to ask you a follow-up question about your answer.
Just make sure the words you say in the interview are your own.

Knowing each tool is one half. Next, you will practice explaining how
those tools fit together in the systems you built.

## Go deeper

- [Getting a Gig: Your Skills](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#your-skills)
- [Anthropic's guidance on candidates' AI usage](https://www.anthropic.com/candidate-ai-guidance)
