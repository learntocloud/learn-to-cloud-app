Almost every interview opens with some version of "Tell me about
yourself." Almost every conversation at a tech event opens with "So,
what do you do?" Both questions are easy to answer badly. People
recite their whole resume, or they say "I'm trying to get into
cloud" and stop.

You will answer these questions dozens of times during a job search.
Write the answer once, practice it until it sounds natural, and
reuse it.

## Use three parts

A good introduction answers three questions, in this order:

- **Present.** Who are you right now, and what can you do?
- **Past.** What got you here? Pick the one or two parts of your
  background that support the present.
- **Future.** What do you want next, and why does it fit this
  conversation?

Lead with the present. "I'm a help desk analyst who has spent the
last year building and securing cloud deployments" is stronger than
starting with where you went to school. Your past is there to explain
the present, not to fill time.

## Write two versions

Create two files in `~/job-search/`.

`intro-short.md` is for events and quick introductions. Aim for about
30 seconds, which is roughly 75 words spoken at a normal pace. One
sentence for each part is enough. End in a way that invites a
question, not a full stop.

`intro-long.md` is for "Tell me about yourself" in an interview. Aim
for 60 to 90 seconds, or about 150 to 200 words. Add one concrete
example, ideally from `uniqueness.md`, and say why you want this
kind of role.

Check the lengths:

```bash
cd ~/job-search
wc -w intro-short.md intro-long.md
```

Word counts are a rough guide. The real test is saying it out loud.

## Customize the ending

The present and past parts rarely change. The future part should
change every time.

At an event, the future can be what you are curious about: "I'm
looking for my first cloud support role, and I'd love to hear how
your team handles on-call." In an interview, connect it to the
listing: "That's why this role caught my eye. You're moving workloads
to Kubernetes, and that's exactly what I've been practicing."

Before each interview, rewrite the last sentence of `intro-long.md`
for that company. Use your notes from the "Research target roles"
lesson.

## Say it without notes

Read your introduction out loud three times. Then close the file and
say it again. Use the timer from the "Prepare your stories" lesson if
you want a check:

```bash
SECONDS=0; read -p "Introduce yourself out loud, then press Enter. "; echo "That took $SECONDS seconds."
```

You are not trying to memorize a script word for word. A memorized
script sounds memorized, and if you lose one word you lose your
place. You want to know the three parts well enough to say them a
little differently each time.

Listen for the same things you listened for in your stories. Did you
start with the present? Did you get to something concrete? Did you
finish clearly, or trail off with "so, yeah"?

Now you have something to say when someone asks what you do. Time to
go somewhere people will ask.

## Go deeper

- [Getting a Gig: Selling Them](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#selling-them)
