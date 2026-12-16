Now that you can move around a terminal, you will start hitting errors
you have not seen before. That is normal. An AI assistant gives you
someone to ask at 2 AM when a command fails and you do not know why. Set
one up now, and treat it as a tutor, not a shortcut.

## Choose a tool

Developers use these four AI assistants the most. Pick one. Every prompt
in this curriculum works in any of them.

| Tool | Where it runs | Get started |
|---|---|---|
| Claude Code | Terminal, VS Code, desktop app, web | [Claude Code overview](https://code.claude.com/docs/en/overview) |
| GitHub Copilot | VS Code, terminal, GitHub Copilot app | [Copilot quickstart](https://docs.github.com/en/copilot/get-started/quickstart) |
| OpenAI Codex | Terminal, VS Code, ChatGPT app | [Codex docs](https://developers.openai.com/codex) |
| Cursor | Its own editor, based on VS Code | [Cursor docs](https://cursor.com/docs) |

You can also use a chat app such as ChatGPT, Claude, or Gemini in your
browser. It needs no setup. But it cannot see your files or your
terminal, so paste in what it needs to know.

Plans and prices change. Some tools, such as GitHub Copilot and Cursor,
have a free plan with usage limits. That is plenty for learning. Check
the current terms before you sign up.

## Set it up

Most of these tools run inside Visual Studio Code (VS Code) or an editor
based on it. If you do not have VS Code yet, get it from the
[official download page](https://code.visualstudio.com/download).

1. Open the setup guide for your tool from the table.
2. Install the extension, app, or command-line tool.
3. Sign in with your account.
4. Open a chat and ask a short question to confirm that it answers.

> [!NOTE]
> On Windows with WSL, also install the **WSL** extension in VS Code. Then
> you can run `code .` in your Ubuntu terminal and VS Code opens that Linux
> directory. Install terminal tools inside Ubuntu, not in Windows.

## Where AI fits in a study session

Here is the mental model. Your AI assistant is a study partner who has
read a lot but was not in the room with you. It only knows what you tell
it. So give it context, and ask it to explain rather than to do the work
for you.

If AI writes every command, you finish the task and learn nothing. If
you write the command and use AI to check your thinking, you learn fast.

Use this loop for each lesson:

1. **First pass, no AI.** Read the lesson from start to end. Do not stop
   to look things up. Many answers come later in the lesson.
2. **Second pass, with AI.** Read it again. Ask your AI assistant about
   each word, command, or error you did not understand.
3. **Write it down, no AI.** Close everything. Write what you learned in
   your own words, from memory.
4. **Verify, with AI.** Ask your AI assistant to check what you wrote and
   list your gaps. Close each gap with the lesson, not with AI.

AI does steps 2 and 4. You do the rest. The
[Prompts page](/prompts) has a prompt for each step. It also has a prompt
to test your understanding of each lesson.

## Clarify

Ask it to explain a command:

```prompt-clarify
Explain each part of this command: mkdir -p ~/projects/demo && cd $_
```

Ask it about an error. Include what you ran and what you saw:

```prompt-clarify
I ran "cd notes" and got "No such file or directory". What does that mean,
and what should I check?
```

Ask it to compare options:

```prompt-clarify
When should I use ">" and when should I use ">>" in Bash?
```

## Quiz yourself

Ask it to quiz you:

```prompt-quiz
Ask me five questions about Linux file permissions, one at a time.
Wait for my answer before you give feedback.
```

Explaining something back is how you find out whether you actually
understand it.

## Verify what you wrote

After you write your summary, give it to your AI assistant with this
prompt:

```prompt-verify
I just studied [LESSON OR PHASE NAME] and wrote this summary from
memory. Check that my writing and my understanding are correct. List
the concepts I need to revisit. Do not improve my summary. Do not
explain anything.

[PASTE YOUR SUMMARY]
```

The last two sentences matter most. If AI explains your gaps, it does
the learning for you. Go back to the lesson, find the answer, and fix
your summary yourself. Then verify again.

## Check every answer

AI can be wrong, and it sounds just as confident when it is. It can
invent flags, suggest outdated commands, or give code that runs but does
something different from what you asked.

- Read a command before you run it. Ask about any part you do not follow.
- Check flags with `man` or `--help`.
- Test new commands in a practice directory, never on files you care about.
- For anything important, compare with the official documentation.
- Slow down with anything that deletes data, uses `sudo`, or changes cloud
  resources. Those mistakes cost real time or real money.

> [!WARNING]
> Never paste passwords, tokens, keys, or other secrets into chat. Replace
> them with placeholders such as `YOUR-TOKEN` before you share an error.

## Practice

Open a chat in your AI assistant and try these:

1. Ask what `ls -la` does. Run it and compare the output with the answer.
2. Ask it to quiz you on five commands from the terminal practice
   lesson. Answer without looking anything up.
3. Close this page. Write five sentences about the terminal practice
   lesson from memory. Check them with the verify prompt. Fix each gap
   with the lesson.
4. Ask about a command you already know. Check its answer against `man`
   or `--help`.

Notice whether the answer in step 4 matched `man` or `--help` word for
word, or skipped an edge case. Keeping that verification habit will save
you hours when you start debugging real cloud errors.
