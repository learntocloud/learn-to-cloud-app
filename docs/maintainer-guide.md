# Maintainer Guide

## Azure and Terraform

Infrastructure work needs Azure CLI, GitHub CLI, and the Terraform version
selected in the
[`CI workflow`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/workflows/ci.yml).
Database investigations also need `jq` and `psql`. These are not required for
ordinary application development.

Check the signed-in account and subscription before operational work:

```bash
az account show --output table
terraform version
gh auth status
```

Use the repository's
[`review-terraform` procedure](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/skills/review-terraform/SKILL.md)
for plans and permission review. Planning does not authorize applying or changing
state. Infrastructure applies and application releases both run through
[`deploy.yml`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/workflows/deploy.yml).

## Optional Copilot tooling

The
[`skill directory`](https://github.com/learntocloud/learn-to-cloud-app/tree/main/.github/skills)
owns workflow instructions and authorization boundaries. Consult the relevant
skill rather than maintaining a second command reference here.

Install only the integrations you use, as configured in
[`.github/mcp.json`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/mcp.json).
Configure Tavily and Context7 at the user level.
Browser QA uses a separate Playwright Python installation, not MCP browser
setup.

## Issue triage

Edit
[`issue-triage.md`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/workflows/issue-triage.md),
then compile and commit its generated `.lock.yml` alongside it. Never edit the
generated workflow by hand.

```bash
gh aw --version
gh aw compile
```

Review the generated diff, especially permissions, credential requirements,
allowed outputs, and pinned actions. Upgrade the compiler intentionally rather
than treating regenerated output as harmless formatting.
The current compiled workflow requires `COPILOT_GITHUB_TOKEN`; keep setup aligned
with the generated workflow rather than assuming a different inference mode.

Organization owners manage issue types and the Priority field under
**Organization Settings > Planning**. **Agent suggestions for issues** controls
whether suggestions apply automatically or await review. After an authorized
workflow change, use a clearly marked test issue to confirm the expected type and
Priority suggestions without comments or assignments.

## Documentation

Preserve section anchors used by alert descriptions, workflows, and agent
instructions.

## Curriculum prompts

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

### Pipeline diagrams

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
needs a `.chip-<name>` rule in `static/css/input.css`. A diagram with any
chip block also gets a player from `static/js/pipeline-player.js`: one
panel replaces the card grid and morphs the data between stages (rows
slide, dropped chips fade, added chips pop, merged rows collapse). The
panel header shows the stage label and a subtitle for what changed.
Step and Reset drive it, and Reset returns to the raw input. The panel
height stays constant across stages (the canvas is pinned to the tallest
stage and re-measured when the width changes). It is progressive
enhancement: without JavaScript the card grid stays fully visible.

Content validation rejects invalid payloads, more than five stages, more
than six rows in a chip block, and chip columns without a color. Diagrams
render to plain HTML and CSS on the server, and the payload stays readable
in the raw lesson markdown that AI assistants read. Do not put HTML or
scripts in a payload.

For when to add a diagram, which pattern to use, and the authoring
workflow, see the `lesson-diagram` skill in
`.github/skills/lesson-diagram/SKILL.md`.

### Study prompts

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

After you change lesson content, increase `curriculum_version` and set `updated`
in `src/learn_to_cloud/content/curriculum.meta.yaml`. Run
`uv run python scripts/compile_curriculum.py` to update the packaged artifact.
