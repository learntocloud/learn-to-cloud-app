Put your Python, FastAPI, PostgreSQL, and AI API skills together by
finishing the Journal API capstone.

## Explain it back

Before you start, close the lessons. Write what you learned in this
phase from memory, in your own words. Then check it with the
[verify prompt](/prompts#verify). Fix each gap with the lessons, not with
AI.

## What to build

1. Fork the [Journal Starter Repository](https://github.com/learntocloud/journal-starter)
   into your GitHub account. Keep your fork public.
2. Complete the repository README chapters in order, implementing the
   missing routes, database persistence, tests, and AI integration.
3. Commit and push your finished implementation to your fork's `main`
   branch.
4. In GitHub, open **Actions > Verify capstone > Run workflow**, select
   the `main` branch, and wait for the workflow run to succeed.
5. Submit your fork URL below.

## What verification checks

Verification checks your public fork against four automated rules:

- **Public fork.** Confirms your signed-in GitHub account owns a public
  fork of `learntocloud/journal-starter`.
- **Manual run on `main`.** Confirms the latest run of
  `.github/workflows/verify-capstone.yml` was triggered manually
  (`workflow_dispatch`) on the `main` branch.
- **Passing conclusion.** Confirms that run finished with status
  `completed` and conclusion `success`.
- **Current commit.** Confirms that run tested the latest commit
  (`HEAD`) on your fork's `main` branch.

## If verification fails

- **Pushed a new commit after the run passed.** Rerun
  **Actions > Verify capstone > Run workflow** on `main` so the passing
  run matches your latest commit.
- **Workflow file not found.** Sync your fork with
  `learntocloud/journal-starter` to pull in
  `.github/workflows/verify-capstone.yml`, and enable GitHub Actions on
  your fork.
- **Workflow still running.** Wait for the run to complete, then submit
  again.
