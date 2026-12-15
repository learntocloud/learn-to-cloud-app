Now that you can move around a terminal, you will start hitting errors
you have not seen before. That is normal. GitHub Copilot gives you
someone to ask at 2 AM when a command fails and you do not know why. Set
it up now, and treat it as a tutor, not a shortcut.

## Enable Copilot on your account

GitHub accounts include a free Copilot plan with monthly usage limits. That
is plenty for learning. Plans and limits change, so check the current terms
on GitHub.

1. Sign in to GitHub in your browser.
2. Select your profile picture, then **Settings**.
3. Select **Copilot** in the sidebar.
4. Start the free plan if it is not already active.

You can also start it from VS Code when you sign in. Either path works.

## Install the extension in VS Code

If you do not have Visual Studio Code (VS Code) yet, get it from the
[official download page](https://code.visualstudio.com/download).

1. Open VS Code and select the **Extensions** view in the left bar.
2. Search for `GitHub Copilot`.
3. Install the extension published by GitHub.
4. Sign in with your GitHub account when VS Code asks.

The install can also add Copilot Chat. When setup finishes, a Copilot icon
appears in the status bar. Open the Chat view from that icon or from the
**View** menu.

> [!NOTE]
> On Windows with WSL, also install the **WSL** extension in VS Code. Then
> you can run `code .` in your Ubuntu terminal and VS Code opens that Linux
> directory.

## Use chat as a tutor

Here is the mental model. Copilot is a study partner who has read a lot but
was not in the room with you. It only knows what you tell it. So give it
context, and ask it to explain rather than to do the work for you.

If Copilot writes every command, you finish the task and learn nothing. If
you write the command and use Copilot to check your thinking, you learn
fast.

Ask it to explain a command:

```prompt
Explain each part of this command: mkdir -p ~/projects/demo && cd $_
```

Ask it about an error. Include what you ran and what you saw:

```prompt
I ran "cd notes" and got "No such file or directory". What does that mean,
and what should I check?
```

Ask it to quiz you:

```prompt
Ask me five questions about Linux file permissions, one at a time.
Wait for my answer before you give feedback.
```

Ask it to compare options:

```prompt
When should I use ">" and when should I use ">>" in Bash?
```

The quiz prompt is the one I would use most. Explaining something back is
how you find out whether you actually understand it.

## Check every answer

Copilot can be wrong, and it sounds just as confident when it is. It can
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

Open the Chat view and try these:

1. Ask Copilot what `ls -la` does. Run it and compare the output with the
   answer.
2. Ask Copilot to quiz you on five commands from the terminal practice
   lesson. Answer without looking anything up.
3. Ask Copilot about a command you already know. Check its answer against
   `man` or `--help`.

Check the VS Code status bar for the signed-in Copilot icon. Notice
whether Copilot's answer in step 3 matched `man` or `--help` word for
word, or skipped an edge case. Keeping that verification habit will save
you hours when you start debugging real cloud errors.
