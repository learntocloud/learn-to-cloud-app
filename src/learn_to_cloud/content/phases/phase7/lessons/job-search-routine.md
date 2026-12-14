This one is just for you.

A job search is long. You send applications and hear nothing. You
meet someone great and forget to follow up. You practice your
stories for two weeks, get busy, and stop. Then an interview shows
up and everything feels rusty.

The market for entry-level cloud roles is hard. Sending a lot of
applications before you land the first role is normal, and it does
not mean you are doing it wrong. What helps is a routine light
enough that you keep doing it. Keep this as simple or as detailed
as you want.

## Make the plan

Create `~/job-search/plan.md`:

```markdown
# Job Search Plan

## Roles to target
- Role titles:
- Top companies this month:

## Weekly rhythm
- Applications per week:
- Networking actions per week:
- Interview practice session:

## Application + follow-up tracker
| Role | Company | Date applied | Status | Next follow-up |
| --- | --- | --- | --- | --- |
|  |  |  |  |  |
```

Fill in each section:

- **Roles to target.** Use the titles from your "Research target
  roles" notes. Add 2 or 3 companies you are actively targeting this
  month.
- **Applications per week.** Pick a number you can keep for months,
  not one you can keep for a week. Every application should still get
  a tailored copy of your resume.
- **Networking actions per week.** An event, a follow-up message, a
  check-in with someone in `contacts.md`, or a helpful reply in an
  online community all count.
- **Interview practice session.** Block a regular time to answer one
  new question from `stories.md` out loud and quiz yourself with
  `tech-notes.md`.

## Track every application

Add a row to the tracker every time you apply. Write dates as
`YYYY-MM-DD`. Set "Next follow-up" to about a week out, and update the
status when something changes.

Once the table grows, it is easy to miss a follow-up. This command
lists everything due today or earlier:

```bash
cd ~/job-search
awk -F'|' -v today="$(date +%F)" '
  { gsub(/ /, "", $6) }
  $6 ~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]$/ && $6 <= today {
    print "Follow up:" $2 "at" $3 "(due " $6 ")"
  }' plan.md
```

```output
Follow up: Cloud Support Associate at Contoso (due 2026-12-08)
```

`awk` splits each line on `|`, so the sixth field is the
"Next follow-up" column. It skips rows without a date, and because
the dates are written as `YYYY-MM-DD`, comparing them as text puts
them in the right order. That output came from a test tracker with
four rows. Only one follow-up was due.

When a referral is in play, add a follow-up date for the person who
referred you too. If you have not heard anything in a week or two,
check in with them.

## Review it every week

Pick a day and spend 15 minutes with `plan.md`:

- Run the follow-up command and send what is due.
- Look at your tracker. Which applications turned into replies? Is
  there a pattern in the roles, the companies, or how you applied?
- If something is not working, change one thing. Rewrite the top of
  your resume, try a different role title, or go to a different
  event.
- Pick next week's practice question.

Rejections and silence will be most of what you hear at first. Mark
them in the tracker and keep going. Persistence is what gets people
through this part.

Everything you built in this phase is in `~/job-search/`. The final
lesson asks you to put three pieces of it into words and review them
in your own AI tool.

## Go deeper

- [Getting a Gig: Your Search](https://github.com/cassidoo/getting-a-gig/blob/main/README.md#your-search)
- [Learn to Cloud Discussions](https://github.com/learntocloud/learn-to-cloud-app/discussions)
