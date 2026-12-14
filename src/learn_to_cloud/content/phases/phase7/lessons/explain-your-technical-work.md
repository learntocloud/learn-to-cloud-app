"Walk me through something you built." It sounds like the easiest
question in the interview. Then you start talking, jump from the
database to the pipeline to a bug you hit, and the interviewer is
lost by the second minute.

Technical interviews for cloud roles often ask you to explain a
system out loud, sometimes on a whiteboard. Some ask you to
troubleshoot one live. You built these systems already. This lesson
is about explaining them in an order someone else can follow.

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
pieces connect, not just which pieces exist.

Then check your drawing against your Terraform code, your CLI
history, and your notes. Your cloud resources are gone after Phase 6,
but the code that built them is not. Anything you forgot is
something an interviewer could ask about.

## Prepare for the follow-up questions

Interviewers ask "why" after almost every box you draw. For each part
of your diagram, write one sentence in `~/job-search/tech-notes.md`
answering questions like these:

- Why is the database on a private subnet?
- What would you change to handle ten times the traffic?
- What happens if the VM restarts?
- Where do your secrets live, and who can read them?
- How much does this cost per month, and what is the biggest line?

Saying "I chose that because the lesson said so" is fine as a
starting point, but go one step further. Explain the risk the choice
protects you from.

## Explain your pipeline

Do the same for your Phase 5 pipeline. Open your workflow file and
explain it as a story about one commit:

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

- **DNS.** An empty `dig +short` result means the name does not
  resolve. Run `dig` without `+short` and look for `status: NXDOMAIN`.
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

Explaining your work is easier when people already know who you are.
Next, you will write a short introduction you can use in interviews
and at events.

## Go deeper

- [What happens when you type a URL into your browser?](https://github.com/alex/what-happens-when)
- [Getting a Gig: Selling Them](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#selling-them)
