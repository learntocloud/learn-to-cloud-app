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

The `/prompts` page groups the blocks by kind, in this order. Each prompt links
to its source lesson. Content validation rejects a plain `prompt` fence or an
unknown kind. Keep setup steps and placeholder guidance in the lesson. Do not
mark code, terminal output, or sample messages to people as prompts.

Prompts must work in any AI assistant. Do not name one tool in a prompt unless
the lesson teaches that tool. Use AI for the clarify and verify steps. Do not
use it to do the learner's first pass or first draft.

After you change lesson content, increase `curriculum_version` and set `updated`
in `src/learn_to_cloud/content/curriculum.meta.yaml`. Run
`uv run python scripts/compile_curriculum.py` to update the packaged artifact.
