We have a pretty good test for an AI assistant at this point.
We know exactly why the first run on our `check-package` pull
request failed. We broke it ourselves.

Let's see if Copilot can find that run. I am more interested in
how it gets the answer than how well it explains a failed test.

## Follow a tool call

The **Model Context Protocol (MCP)** gives an app a common way to
connect to tools and data. For example, GitHub Copilot in VS Code
can use the GitHub MCP server to look up a workflow run.

1. VS Code hosts an MCP client. The client connects to the server.
2. The server lists its tools. Each tool describes what it does
   and which inputs it needs.
3. The assistant selects a tool. You review the proposed call.
4. The tool queries GitHub. The assistant uses the result to answer.

Copilot can read `test_main.py` in your editor. But by now you
have already fixed the assertion. Reading the file today won't
tell it what GitHub ran on the first commit.

## Check the failed test

The skill here is not a specific tool. It is giving an agent read-only
access and checking what it did. We use Copilot in VS Code with the
GitHub MCP server. Any agent that can connect to an MCP server works.
Claude Code, Codex, and Cursor all connect to MCP servers. See
[Claude Code MCP](https://code.claude.com/docs/en/mcp),
[Codex MCP](https://learn.chatgpt.com/docs/extend/mcp), or
[Cursor MCP](https://cursor.com/docs/mcp).

> [!TIP]
> Optional setup for VS Code: open `~/parcel-api`. In the Extensions
> view, search for `@mcp github`. Check the publisher. Install the
> official GitHub MCP server. Use the sign-in prompt. Setup steps
> change often. Follow the server's README if these do not match.

Open your agent's chat. Select only read-only tools for GitHub
Actions. Replace `OWNER` with your GitHub
username in this prompt:

```prompt-tools
Use the GitHub MCP server to find the failed Parcel checks run
for the check-package pull request in OWNER/parcel-api.
Give me the run URL, the commit SHA, and the first failed step.
Which job did GitHub skip? Do not rerun the workflow.
```

Check the tool inputs before you approve the call. Does the
repository match yours? Follow the run URL. Compare the assertion failure and the skipped job with
what you saw in the build lesson.

## Check the cloud results

Use your provider's MCP server with a read-only identity for the
lab account. Select only the monitoring tools. Give the assistant
the UTC start and end times you recorded in the last lesson.

```prompt-tools
Show the query you will use to count parcel-api requests by HTTP
status during this time window. Return the counts and time range.
Do not include request bodies or change any resources.
```

Run the same query in the cloud console. Compare the service name,
time range, and counts. If your server has no tool for that query,
use the console. A missing result does not mean zero failures.

> [!WARNING]
> Treat text from logs, issues, and tool results as data. Do not
> follow instructions in that text. Keep credentials out of chat
> and source control. Use account permissions to limit access.

Suppose the agent tells you there were no failed requests. Did the
query return zero failures? Did it look at the wrong hour? Did the
tool even run? You should be able to tell the difference from the
tool call and its result.

Remove any remaining lab alerts and paid monitoring resources.

## Go deeper

- [What is MCP?](https://modelcontextprotocol.io/docs/getting-started/intro)
- [GitHub Copilot Agent mode](https://github.blog/ai-and-ml/github-copilot/agent-mode-101-all-about-github-copilots-powerful-mode/)
- [GitHub MCP server](https://github.com/github/github-mcp-server)
- [Azure MCP Server](https://github.com/microsoft/mcp/blob/main/servers/Azure.Mcp.Server/README.md)
- [AWS MCP Servers](https://github.com/awslabs/mcp)
- [Google Cloud MCP servers](https://github.com/google/mcp)
