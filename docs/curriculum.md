# Curriculum

Curriculum content lives in `src/learn_to_cloud/content/phases/phaseN/`. Each
phase has a `_phase.yaml`, lesson markdown in `lessons/`, and hands-on project
requirements in `requirements/`. The compiler builds them into the packaged
`curriculum.json`.

## Prompts

Use a fenced prompt block for each ready-to-copy AI chat prompt in a lesson.
Tag each block with one kind:

| Fence | Use it to |
|---|---|
| `prompt-clarify` | Explain a word, command, or error after a first pass. |
| `prompt-quiz` | Ask the learner questions one at a time. |
| `prompt-verify` | Check the learner's own summary. List gaps. Do not explain or rewrite. |
| `prompt-tools` | Give an AI agent a task with tools. |

Content validation rejects a plain `prompt` fence or an unknown kind. Keep setup steps and placeholder guidance in the lesson. Do not
mark code, terminal output, or sample messages to people as prompts.

Prompts must work in any AI assistant. Do not name one tool in a prompt unless
the lesson teaches that tool. Use AI for the clarify and verify steps. Do not
use it to do the learner's first pass or first draft.

## Pipeline diagrams

Use a `pipeline` fence to show data or a request moving through ordered
stages. The payload is small YAML: an optional `caption` plus a `blocks`
list. Each block needs a `label` and `text`, `code`, or `lines`, and may
add a `note` and a `kind` of `data`, `action`, `accent`, or `warn`.

Blocks that carry tabular data use chip mode: give the block `columns`
(field names, e.g. `ip`, `method`, `path`, `status`, `count`) and `lines`
(one array of cells per row, each row matching the column count). Cells
with the same column name render with the same color across stages, so
learners can watch a field survive or disappear as data moves. Column
names must be in `CHIP_COLUMNS` in `schemas/pipeline_diagram.py`, and each
needs a `.chip-<name>` rule in `static/css/input.css`. An empty cell
renders no chip. A `file` column renders its cell as a small file, one
line per `\n` with line numbers; when a stage only appends lines, the
player keeps the box and animates just the new lines. A `terminal` column
works the same way without line numbers, for command output. A diagram with any
chip block also gets a player from `static/js/pipeline-player.js`: one
panel replaces the card grid and morphs the data between stages (rows
slide, dropped chips fade, added chips pop, merged rows collapse). The
panel header shows the stage title (the `note`, or the `label` when there
is no note) with the `label` below it, usually the command that ran. The
no-JavaScript cards use the same order.
Step and Reset drive it, and Reset returns to the raw input. Step is
disabled on the last stage. When a stage's data is identical to the stage
before it, such as an idempotent apply, its chips pulse once so the step
does not look broken. The panel height stays constant across stages
(the header and canvas are pinned to the tallest stage and re-measured when
the width changes). It is progressive
enhancement: without JavaScript the card grid stays fully visible.

To show parties exchanging messages across a network, add a top-level
`nodes` list. Each node has an `id` (lowercase letters, digits, hyphens),
a `label`, and a `col` and `row` from 1 to 4 on a small grid. Blocks then
list `hops`, ordered `[from, to]` pairs of node ids. The player draws the
links between nodes, draws each stage's hops as arrows, and moves a packet
along them in order. Links used so far turn solid and the stage's nodes
highlight. Without JavaScript the map stays above the cards as a legend.

Content validation rejects invalid payloads, more than seven stages, more
than six rows in a chip block, and chip columns without a color. Diagrams
render to plain HTML and CSS on the server, and the payload stays readable
in the raw lesson markdown that AI assistants read. Do not put HTML or
scripts in a payload.

For when to add a diagram, which pattern to use, and the authoring
workflow, see the `lesson-diagram` skill in
`.github/skills/lesson-diagram/SKILL.md`.

## Study prompts

Each lesson page needs a `study_prompt` in its `_phase.yaml` entry. Content
validation fails without one. The lesson page ends with a "Test your
understanding with GitHub Copilot" button. The button uses a
[deep link](https://docs.github.com/copilot/how-tos/github-copilot-app/open-with-deep-links)
to start a new session with the prompt pre-filled. The site adds a
`Lesson: <URL>` line after the prompt. Nothing is sent until the learner
submits it. Requests use the learner's own Copilot plan.

The `/prompts` page has one reusable Clarify prompt and one reusable Verify
prompt. It also lists every study prompt by phase, with the same
`Lesson: <URL>` line. Learners who use a different AI assistant can copy the
prompt from there. A link under the button opens the lesson's prompt at
`/prompts#study-<phase>-<slug>`. Lesson prompt fences stay in their lessons.
The `/prompts` page does not collect them.

Write each study prompt for its lesson. Name the concepts, commands, or files
that the lesson teaches. Quiz the learner, or check the learner's own work and
list gaps. Do not summarize the lesson or do the work. Keep the prompt
tool-neutral and under 1,000 characters. Do not use placeholders, because
the learner can send the prompt as it is.

## Publishing changes

After you change lesson content, increase `curriculum_version` and set `updated`
in `src/learn_to_cloud/content/curriculum.meta.yaml`. Run
`uv run python scripts/compile_curriculum.py --base origin/main` to update the
packaged artifact and check the version. The pre-commit hooks validate content
and catch an artifact that is out of date.
