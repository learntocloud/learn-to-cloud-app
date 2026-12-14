# Copilot Instructions

Automated checks enforce most repository rules. `uv run poe check` must pass
before you push. Do not weaken a test or assertion to make it pass.

- Commit, push, or open a pull request only when asked. Merge only with
  explicit approval.
- Report Git errors. Do not rewrite history to work around them.
- Do not add `Co-authored-by` or `Copilot-Session` trailers to commits.
- Comment only code that needs clarification. Keep docstrings to one line; do
  not restate names, parameters, or change history.
- For Azure research, use the azure-skills plugin.
- Be short and direct. Add detail or teaching only when asked.
