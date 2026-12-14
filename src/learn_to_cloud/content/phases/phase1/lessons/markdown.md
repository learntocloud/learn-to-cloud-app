Markdown is plain text with a few symbols that turn into formatting. That is
the whole idea. GitHub uses it for READMEs, issues, and pull requests, so it
is how people will read about your cloud projects. Clear writing is part of
the job, and Markdown is where most of it happens.

You do not need every feature. Learn the ones below and you can write almost
any README.

## Structure text

Start a line with `#` to make a heading. More `#` characters mean a smaller
heading. A blank line separates paragraphs.

```markdown
# Project notes

## Setup

This is the first paragraph.

This is the second paragraph.
```

Use one `#` heading as the document title, then `##` and `###` for sections.
Do not skip levels. Screen readers and tables of contents depend on that
order.

Emphasis and inline code:

```markdown
This word is *italic*, this word is **bold**, and `ls -la` is code.
```

Put commands, file names, and values in backticks. Readers can then tell
exactly what to type.

## Make lists and quotes

```markdown
- Install Git
- Set up VS Code
  - Install the WSL extension

1. Open a terminal.
2. Run `pwd`.
3. Run `ls`.

- [x] Create a GitHub account
- [ ] Push my first commit

> This line is a blockquote.
```

Start bullets with `-`, and indent two spaces to nest. Number steps with
`1.`, `2.`, and so on. A task list uses `- [ ]` for open items and `- [x]`
for done items. GitHub shows them as check boxes, which makes them handy for
tracking your own progress. A line that starts with `>` is a quote.

## Add links, images, and code blocks

```markdown
[Learn to Cloud](https://learntocloud.guide)

![Diagram of my app](images/diagram.png)
```

A link is text in square brackets, then the URL in parentheses. An image is
the same, with `!` in front. The bracket text becomes alt text. It describes
the image for screen readers and when the image fails to load, so make it
say something useful.

Code blocks matter most for cloud work. Every README you write will show
someone how to run something. Fence the code with three backticks and name
the language:

````markdown
```bash
mkdir demo
cd demo
```
````

The language name turns on syntax highlighting. Use `bash` for shell
commands, `python` for Python, and `yaml` for YAML.

## Add tables and alerts

Use a table when you are comparing things. Do not use one just to make text
look organized.

```markdown
| Command | Purpose                 |
| ------- | ----------------------- |
| `pwd`   | Print the current path  |
| `ls`    | List directory contents |
```

Pipes separate the columns. The row of dashes separates the header from the
data. The columns do not have to line up, but aligned columns are easier to
read as plain text.

GitHub alerts call out important information:

```markdown
> [!NOTE]
> Useful information that the reader should notice.

> [!WARNING]
> Information that can prevent a problem.
```

GitHub also supports `[!TIP]`, `[!IMPORTANT]`, and `[!CAUTION]`. Use them
sparingly. If everything is a warning, nothing is.

> [!NOTE]
> Alerts are a GitHub feature. Other viewers, including the default VS Code
> preview, may show them as plain blockquotes.

## Practice

Create a notes file and open it in VS Code:

```bash
mkdir -p ~/markdown-practice
cd ~/markdown-practice
touch notes.md
code notes.md
```

If `code` is not found, open VS Code, use **File > Open Folder** to open
`~/markdown-practice`, and create `notes.md` there.

Write notes about the terminal commands you practiced. Include:

- A `#` title and two `##` sections
- One bold word and one inline code value
- A bullet list and a task list
- A link to a page you find useful
- A fenced `bash` code block with two commands
- A two-column table
- A blockquote

Press Ctrl+Shift+V (Cmd+Shift+V on macOS) to open the preview. Check
that every heading, list, task list, link, syntax-highlighted code
block, and table renders cleanly. If a code block shows up as plain
text, check that both fences have three backticks and a blank line
before them.

Keep `notes.md`. Next, you will put files like this under Git so you can
track every edit and share them on GitHub.
