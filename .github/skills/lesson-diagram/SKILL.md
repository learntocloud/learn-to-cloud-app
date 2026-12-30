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

## Pick a pattern

| Pattern | Use when | Columns | Stage `label` | Reference |
|---|---|---|---|---|
| Transform | Data changes shape at each step | Data fields (`ip`, `status`, `count`) | The command that ran | `phase0/lessons/text-manipulation.md` |
| Exchange | Actors trade messages in order | `who`, `message` | The question this stage answers | `phase0/lessons/what-is-ssh.md` |
| State comparison | Some values change while others stay fixed | `location`, `value` or stable identifiers and fields | The command or action that changed the state | `phase0/lessons/git-fundamentals.md` |

Read the reference lesson's fence before writing a new one. If neither
pattern fits, stop and propose a new pattern to the user before building
it.

## Shape

- Use 3 to 5 stages. Put `kind: accent` on the final stage.
- Use real-looking but short values. Keep at most 6 rows per stage.
- Keep a column only if it has content on most stages. Leave commands in
  the lesson's `bash` fences when they would be empty on most stages.
- Reuse the same column names and actor names across stages so chips keep
  their color and learners can track them.
- Transform: the first stage is the raw input. Use `note` to say what the
  step did ("keeps the first field, the IP").
- Exchange: write each `message` as a self-explanatory verb phrase
  ("sends its host key"). Make the first `label` set the scene and the
  last one state the outcome.
- State comparison: keep the same rows in view so learners can see what
  changed and what stayed fixed. Name the difference in the `note`.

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
   Step through every stage and Reset, in light and dark mode, and at a
   narrow width. Confirm old chips fade out before new ones appear and that
   no stage text is clipped.
6. If this adds a new pattern, add a row to the pattern table above with
   the lesson as its reference.
