You know which skills keep showing up in the roles you want. Now
make your resume say so, in words that both software and a busy
person can find.

## Two readers, in order

Most companies collect applications in an **applicant tracking
system** (ATS) such as Greenhouse, Lever, or Workday. You may have
heard that these systems reject most resumes automatically. That
claim has been traced back to a company that closed in 2013 and
never published its data. An ATS mostly stores applications, pulls
text out of your resume, and lets a recruiter search and sort.

Two things do matter:

- **Recruiters search by keyword.** If a listing says "Terraform" and
  your resume says "infrastructure as code tooling," a search for
  `terraform` skips you.
- **Knockout questions can reject you automatically.** These are the
  yes or no questions on the application form, such as work
  authorization or willingness to relocate. Read them slowly and
  answer honestly. Nothing in your resume can override them.

After the software, a person reads your resume. Recruiters often
decide in seconds whether to keep reading. Your job is to make the
important parts impossible to miss.

## Build the page

Keep it to one page. Early in your career, a second page usually
means less important lines pushed the strong ones down.

From top to bottom:

1. **Your name, big.** Make it the largest text on the page.
2. **Links.** GitHub, LinkedIn, and a portfolio or blog if you have
   one. Do not make a reviewer search for you.
3. **Projects.** Put the work from `~/job-search/uniqueness.md`
   first. This is your differentiator, so give it the best spot.
4. **Experience.** Past jobs, including ones outside tech. Help desk,
   retail, and support roles all show troubleshooting and working
   with people.
5. **Skills.** Group them so they scan quickly, for example "Cloud:
   Azure, Terraform" and "Languages: Python, Bash, SQL."

Skip the generic objective statement. Nobody reads "Seeking a
challenging role where I can grow." Use that space for a project.

Skip the photo and your full street address unless local norms
expect them. Your city or region is enough.

## Write bullets that show what you did

A bullet that only names the curriculum tells the reader nothing new:

```text
Completed the Learn to Cloud capstone project.
```

A stronger bullet starts with what you did, names the tools, and
says why it mattered:

```text
Deployed a FastAPI and PostgreSQL API to Kubernetes with Terraform and
a GitHub Actions pipeline that runs tests before every rollout.
```

That second bullet is true for every Learn to Cloud graduate, so it
is still not your edge. Put your differentiator right after it, in
the same shape. Before you write each bullet, answer five questions
for yourself: what you made, why you made it, how you built it, when
you did it, and who you did it with.

Use the listing's exact words where they are true for you. If the
listing says "GitHub Actions," write "GitHub Actions," not "CI
tooling." If you have never touched a tool, leave it off. Every word
on the page is something an interviewer can ask you about.

If you use an AI assistant to edit, read every line out loud
afterward. Each one must be true, and it must sound like you. You
will be asked about all of it.

Write your bullets yourself first. Then use this prompt to find claims
you cannot back up. It lists problems. It does not rewrite your bullets.

```prompt-verify
Compare my resume bullets with my notes on what I did. List each bullet
that claims something my notes do not support. Then list each skill in
the job listing that my bullets do not show. Do not rewrite any bullet.
Do not suggest new wording.

## Job listing
[PASTE THE LISTING]

## My notes on what I did
[PASTE YOUR NOTES]

## My bullets
[PASTE YOUR BULLETS]
```

Fix each item on the list yourself. If a skill is missing because you
have not used it, leave it off.

## Close the obvious gaps

Open the output from `count_skills.py` again. For every skill in
most of your listings, ask yourself three questions:

- Can I say what it is?
- Can I say why teams use it?
- Can I point to somewhere I used it?

You will not have professional experience with everything a listing
asks for. Nobody early in their career does. You can still have
personal experience with most of it. If a role asks for Terraform,
there is no reason not to know what Terraform is and why a team would
pick it. You used it in Phase 4.

Pick the one or two biggest gaps. Spend a few evenings on a small,
hands-on task for each, and push it to GitHub. You will rehearse
explaining these out loud in the interview lessons.

## Check what the parser sees

Export your resume as a PDF. Then see the text a machine pulls out
of it. On Ubuntu or WSL, install the tool first:

```bash
sudo apt install poppler-utils
```

On macOS, run `brew install poppler` instead.

Run it two ways:

```bash
pdftotext resume.pdf -
pdftotext -layout resume.pdf -
```

The first command guesses at reading order. The second keeps the
visual layout. Real parsers differ in the same way, and you cannot
know which one an employer uses.

When we tested a two-column resume, the first command kept the
columns apart correctly. The second read straight across the page:

```output
SKILLS        EXPERIENCE
Linux         IT Support Technician, Contoso
Python        2022 - present
```

A parser that reads like this could file "Linux" as part of your job
title. A single-column layout came out clean both ways.

Read your own output top to bottom. Your name should come first. Each
job title should sit next to its own dates. If either command prints
nothing at all, your PDF is an image of text, and a parser cannot read
it. Export it again from your editor as a text-based PDF.

Keep one master resume in `~/job-search/`. For each favorite listing,
save a copy and adjust the project order and skill wording to match.
Next, you will prepare the stories that back up every line.

## Go deeper

- [Getting a Gig: Your Resume](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#your-resume)
- [Getting a Gig: Your Cover Letter](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#your-cover-letter)
- [Harvard Guide to Creating a Strong Resume](https://careerservices.fas.harvard.edu/resources/create-a-strong-resume)
- [ATS myths debunked (Lever)](https://www.lever.co/blog/applicant-tracking-system-myths-debunked)
