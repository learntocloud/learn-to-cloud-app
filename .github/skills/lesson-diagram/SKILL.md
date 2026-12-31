---
name: lesson-diagram
description: Decide whether a lesson concept needs a staged diagram, then author it as a ```pipeline fence. Use for "add a diagram", "diagram this concept", "visualize this lesson", or reworking an existing pipeline figure.
---

# Lesson Diagram

The fence format, field reference, and validation limits live in
`docs/curriculum.md` under "Pipeline diagrams". Read that first. This
skill covers judgment: when to add a diagram and how to shape it.

## Decide

Add a diagram only if it demonstrates the concept with concrete data the
learner can watch change. If it would restate the surrounding prose as
cards, do not add it. Tell the user why instead.

Each stage must match a step, command, or question the lesson already
teaches. Do not introduce new material in a diagram.

Every term the diagram shows, such as "working tree" or "staging area",
must be defined in the lesson prose before the diagram. The prose states
the rule ("`git diff` compares the working tree with the staging area")
and the diagram shows it happening. If you find yourself explaining a
term in a `note`, fix the prose instead.

Place the diagram after the learner has run the commands it shows, so it
works as a recap of what they just saw in their terminal.

## Pick a pattern

| Pattern | Use when | Columns | Stage `label` | Reference |
|---|---|---|---|---|
| Transform | Data changes shape at each step | Data fields (`ip`, `status`, `count`) | The command that ran | `phase0/lessons/text-manipulation.md` |
| Exchange | Actors trade messages in order | `who`, `message` | The question this stage answers | `phase0/lessons/what-is-ssh.md` |
| State comparison | Some values change while others stay fixed | `location` plus `file` or `value` | The command or action that changed the state | `phase0/lessons/git-fundamentals.md` |
| Map | A message travels between several parties and the route matters | `who`, `message`, plus `nodes` and per-stage `hops` | What happens in this stage, in order, with no `note` | `phase1/lessons/dns.md` |

Read the reference lesson's fence before writing a new one. If neither
pattern fits, stop and propose a new pattern to the user before building
it.

## Write for the screen

The player shows only the stage title, the label, and the chip values.
Column names never appear. Each stage must make sense from what is on
screen, without the lesson prose.

- The `note` is the stage title, shown above the `label`. Write one short
  line, under about 50 characters, that says what happened as a result
  ("The staging area gets a copy of the file"). Do not restate the
  command: the `label` already shows it. A stage without a `note` uses
  its `label` as the title.
- Read the stage top to bottom: title, then label, then chips must tell
  one story in order. Use a `note` only when the `label` names the command
  or message the title describes (`git add notes.txt`, `SYN`). When the
  label would be an action or question that comes before the title's
  outcome ("Ask the root" under "The root refers it to .com"), drop the
  `note` and write the whole stage, in order, as the `label`.
- Make chips agree with the title. In an exchange, show what each party
  actually says, worded as the lesson's own trace or output.
- Use the real command as the `label`, exactly as the lesson runs it.
  Quote the YAML string when it contains `: `.
- Use the real data the lesson creates ("My Git practice"), not summaries
  like "1 line" or "2 lines".
- Keep chip values pure content. Do not add status suffixes such as
  "(new file)" inside a content chip; they read as part of the content.
  Put the status in the title.
- Do not join values with separators like " / ". Learners read them as
  part of the value.
- Show absence explicitly with a value chip, such as "(empty)" or
  "(none yet)". Leave a cell as `""` when a column does not apply to that
  row; an empty cell renders no chip.
- Never end on an open question. If a stage asks learners to predict
  something, a later stage must show the answer.
- Two identical consecutive stages are fine only when "nothing changed"
  is the point, as with an idempotent apply. Say so in the title. The
  player pulses the chips once on that step so it does not look broken.

## Shape

- Use 3 to 7 stages. Put `kind: accent` on the final stage.
- Keep at most 6 rows per stage.
- Give each tracked thing exactly one row. Repeating a label, such as two
  "Working tree" rows, reads as two separate things.
- To show a file's contents, use a `file` column. Write lines with `\n`.
  It renders as a small file with line numbers, and when a stage only
  appends lines, the player keeps the box and animates just the new line.
- To show what a command prints, use a `terminal` row with only that
  stage's output, or "(nothing)". A running history hides which command
  printed which line.
- Keep labels in `location` and `who` columns short, about 14 characters
  or fewer. The player widens every label to the widest one so values
  line up, so one long label squeezes every value on narrow screens.
- Keep a column only if it has content on most stages. Leave commands in
  the lesson's `bash` fences when they would be empty on most stages.
- Reuse the same column names and labels across stages so chips keep
  their color and the player can match rows between stages.
- Transform: the first stage is the raw input. Use `note` to say what the
  step did ("Keeps only the first field, the IP").
- Exchange: write each `message` as a self-explanatory verb phrase
  ("sends its host key"). Make the first `label` set the scene and the
  last one state the outcome.
- State comparison: keep the same rows in view, in the same order, so
  learners can see what changed and what stayed fixed.

## Build

1. Write the fence in the lesson markdown.
2. For a new column name, add a `.chip-<name>` rule to
   `src/learn_to_cloud/static/css/input.css` and add the name to
   `CHIP_COLUMNS` in `src/learn_to_cloud/schemas/pipeline_diagram.py`.
   Reuse an existing color family when the column plays the same role.
   Then rebuild the CSS with `uv run poe css`.
3. Increase `curriculum_version` and set `updated` in
   `src/learn_to_cloud/content/curriculum.meta.yaml`, then run
   `uv run python scripts/compile_curriculum.py --base origin/main`.
4. Run `uv run poe check`.
5. Open the lesson in a browser, for example with the `dog-food` agent.
   Step through every stage and Reset, in light and dark mode, at desktop
   width and at 375px, and once with JavaScript off. Confirm that:
   - unchanged rows and chips stay put, and only what changed animates;
   - no value drops below its label and no text is clipped or overflows;
   - the panel height stays the same on every stage;
   - each stage reads clearly from title, label, and chips alone.
6. If this adds a new pattern, add a row to the pattern table above with
   the lesson as its reference.
