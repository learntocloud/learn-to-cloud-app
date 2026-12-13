At the beginning of this phase, checking our work meant running
two tests. Since then we have added a Dockerfile, a workflow,
Terraform, Kubernetes manifests, and OpenTelemetry.

If I asked you to get the parcel API ready for another release,
how many of those checks would you remember to run?

This is where I find an **Agent Skill** useful. You write down
the instructions for a task you repeat. An MCP server can give
the assistant tools. The skill tells it what you want it to do
with the tools it has.

## Write a preflight check

A **preflight check** looks for problems before you start a release.
Use the parcel API to practice. You do not need a running cluster.

```bash
cd ~/parcel-api
mkdir -p .github/skills/preflight-check
```

Save this as `.github/skills/preflight-check/SKILL.md`:

```markdown
---
name: preflight-check
description: Check the parcel API before a release. Do not deploy it.
---

Work from the repository root. Show me the commands first.
Wait for approval before you run them.

1. Look for Dockerfile, .github/workflows/checks.yml, infra/main.tf,
   k8s/deployment.yaml, and k8s/service.yaml.
2. Run `uv run pytest -q`.
3. Run `docker build -t parcel-api:preflight .`.
4. Run `terraform -chdir=infra validate`.
5. Parse both Kubernetes files with a local YAML parser.
   Report the kind and name of each object.

Report each check as passed, failed, or not run. Give the reason.
Do not edit files, install tools, publish images, or contact a cluster.
```

The first two fields help Copilot decide when to use the skill.
The instructions below them describe the work. Notice how little
of this is new. You have already done each check yourself.

## Test the skill

In VS Code, ask Copilot to run the preflight check. Review the
commands. Compare the results with your terminal. If a tool is
missing, the report should say which check did not run.

Now change the readiness probe path in `k8s/deployment.yaml` to
`/missing`. Save the file. Run the check again.

The YAML still parses. The route still does not exist. Add a check
that compares the probe path with the routes in `main.py`. Run the
skill again. Look for a failure that names `/missing`. Restore
`/health` when you finish.

Before you use the skill in your Journal Starter fork, update the
file paths and test commands. Check each command yourself first.

## Why keep the workflow?

You might be wondering why we still need GitHub Actions if Copilot
can run the same tests. Think back to the first time we ran `pytest`.
That worked locally too. We still wanted the checks to run on
every pull request, even if the person who opened it forgot.

I use the skill to catch mistakes while I am working. The workflow
checks the commit I actually pushed.

## Go deeper

- [Agent Skills in VS Code](https://code.visualstudio.com/docs/copilot/customization/agent-skills)
