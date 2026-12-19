"Walk me through something you built." It sounds like the easiest
question in the interview. Then you jump from the database to the
pipeline to a bug you hit, and the interviewer is lost by the second
minute. Or you say you used Terraform, and they ask, "What happens
if two people run `terraform apply` at the same time?"

Interviewers ask one level deeper to see whether you understand a
tool or only followed the steps. Some ask you to draw a system or
troubleshoot one live. You built these systems already. This lesson
puts them into words in an order someone else can follow.

## Write a note for each tool

Open the output from `count_skills.py`. Pick the skills that showed
up in at least half of your listings, plus anything in your
`favorites/` listings that the script missed. Create
`~/job-search/tech-notes.md` and answer the same four questions for
each tool:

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

For Terraform, a good "one level deeper" question is the
`terraform apply` one above. The Terraform state lesson in Phase 5
answers it: a remote backend with locking stops two runs from
writing the same state at once. For Docker, it might be the difference between an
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

## Draw your Phase 4 deployment from memory

Take a blank page. Without looking at your notes, draw the Journal
API deployment you built in Phase 4. Include:

- Where a request starts and how it finds your server (DNS).
- Where HTTPS ends (Caddy, a load balancer, or whatever you chose).
- Where the API runs and what keeps it running.
- Where PostgreSQL lives, and why it is not reachable from the
  internet.
- The call out to the AI service.
- Where the firewall rules sit.

Now explain it out loud by following one request from the user's
browser to the database and back. Following a request gives you a
natural order. It also shows the interviewer you understand how the
pieces connect, not just which pieces exist. Use the same order for
the 5-minute version of your project story.

Then check your drawing against your Terraform code, your CLI
history, and your notes. Your cloud resources are gone after Phase 6,
but the code that built them is not. Anything you forgot is
something an interviewer could ask about.

## Prepare for the follow-up questions

Interviewers ask "why" after almost every box you draw. Answer
these out loud. Add any you cannot answer as a "one level deeper"
line in `tech-notes.md`:

- Why is the database on a private subnet?
- What would you change to handle ten times the traffic?
- What happens if the VM restarts?
- Where do your secrets live, and who can read them?
- How much does this cost per month, and what is the biggest line?

Saying "I chose that because the lesson said so" is fine as a
starting point, but go one step further. Explain the risk the choice
protects you from.

## Explain your pipeline

Do the same for your Phase 5 pipeline. Open
`.github/workflows/checks.yml` in your `parcel-api` repo and explain
it as a story about one commit:

1. I push a change. Which event starts the workflow?
2. The `checks` job installs dependencies and runs the tests. Why
   does it come first?
3. The `package` job builds the image. What does `needs` do, and what
   happens to this job when a test fails?
4. Where does the image go, and how is it tagged?
5. How does the new version get deployed, and how would I roll it
   back? (Remember `kubectl rollout undo` from Phase 5.)

Then answer the question interviewers love most: "What happens when
it fails?" Pick one failure you actually hit during Phase 5 and walk
through how you found it.

## Troubleshoot "the site is down"

A common interview scenario starts with: "Users say the site is
down. What do you do?" There is no single right answer. The
interviewer is listening for a method.

Start by asking questions before touching anything. Is it down for
everyone or one user? Since when? Did anything change recently, like
a deploy or a config update? Recent changes cause a lot of outages.

Then work through the layers from the bottom up, the same order you
used in the Phase 2 connectivity lesson. Each step rules something
out:

```bash
dig +short learntocloud.guide
nc -zv -w 3 learntocloud.guide 443
curl -sS -o /dev/null -w '%{http_code} %{time_total}s\n' https://learntocloud.guide
```

```output
172.168.237.201
Connection to learntocloud.guide (172.168.237.201) 443 port [tcp/https] succeeded!
200 0.296619s
```

That output came from a healthy site, so every layer passed. Here is
what each line tells you when one fails:

- **DNS.** An empty `dig +short` result means no address came back.
  Run `dig` without `+short` and check `status:`. `NXDOMAIN` means
  the name does not exist. `NOERROR` with no answers means the name
  exists but publishes no address records.
- **Network.** A failed `nc` means DNS works, but the port is not
  answering. `Connection refused` means you reached the host and
  nothing is listening. A timeout points to a firewall, a security
  group, or a missing route.
- **HTTP.** A `5xx` status means the connection works, but the app or
  something behind it is failing.
- **Application.** Read the logs with `journalctl -u journal-api` on
  your VM or `kubectl logs` in Kubernetes.
- **Dependencies.** Can the app reach the database? Is the AI service
  responding?

You do not need to run commands in the interview. Say them out loud:
"First I'd check DNS with `dig`. If that resolves, I'd test the port
with `nc`." End with what you would do after the fix: roll back if a
deploy caused it, add an alert so you hear about it before users do,
and write down what happened. If that sounds like your Phase 6
runbook, it is.

Practice this one with a friend. Have them pick a layer in secret and
answer "it works" or "it fails" to each check you describe. See how
quickly you can find the broken layer.

## Practice without help

Close your notes. Pick a random tool and explain it out loud:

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

Now you can explain your work. Next, you will take it somewhere
people will ask about it.

## Go deeper

- [What happens when you type a URL into your browser?](https://github.com/alex/what-happens-when)
- [Getting a Gig: Your Skills](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#your-skills)
- [Anthropic's guidance on candidates' AI usage](https://www.anthropic.com/candidate-ai-guidance)
