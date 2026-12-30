Every program running on a Linux machine is a process. When a cloud server is
slow, or a port is busy, or a job did not run, the answer is almost always
"which process, and what is it doing?" This lesson gives you the tools to
answer that.

Use an Ubuntu terminal, native or in WSL.

## Find running processes

The kernel gives each process a number called a process ID, or PID. Every
command that controls a process needs that number, so finding it comes
first.

```bash
ps aux | head -5
ps -ef | head -5
```

Both list every process. `ps aux` shows owner, PID, CPU, memory, and the
full command. `ps -ef` adds the parent PID (`PPID`), which shows what started
each process. I reach for `ps aux`.

The full list is long, so filter it:

```bash
ps aux | grep bash
pgrep -a bash
```

The `grep` output includes `grep` itself. That is normal. `pgrep -a` skips
the noise. In the CTF,
this is how you spot a process that should not be there.

For a live view, run `top` and press `q` to quit. `htop` is friendlier, but
you install it first with `sudo apt install htop`.

## Control jobs in your shell

A job is a process started by your current shell. Adding `&` runs it in the
background, so you get your prompt back:

```bash
sleep 300 &
jobs
fg %1
```

The shell prints a job number and a PID. `fg` brings the job back to the
front. Now press Ctrl+Z. The job pauses. Run `bg %1` and it continues in
the background.

```pipeline
caption: One sleep process, the same PID at every step
blocks:
  - label: sleep 300 &
    columns: [pid, status, message]
    lines:
      - ["PID 12345", "Running", "Prompt available"]
    note: The shell starts job %1 in the background. Your actual PID will differ.
  - label: fg %1
    columns: [pid, status, message]
    lines:
      - ["PID 12345", "Running", "Shell waits"]
    note: The same process moves to the foreground without restarting.
  - label: Ctrl+Z
    columns: [pid, status, message]
    lines:
      - ["PID 12345", "Paused", "Prompt available"]
    note: The process stops running but does not exit.
  - label: bg %1
    columns: [pid, status, message]
    lines:
      - ["PID 12345", "Running", "Prompt available"]
    note: The same job resumes in the background, so you can keep typing commands.
    kind: accent
```

| Keys or command | What it does |
| --- | --- |
| Ctrl+C | Asks the foreground process to stop |
| Ctrl+Z | Pauses the foreground process |
| `fg %N` | Moves job N to the foreground |
| `bg %N` | Resumes paused job N in the background |

## Send signals

A signal is a short message to a process. `kill` sends one. Despite the
name, it does not always kill.

```bash
pgrep -a sleep
kill 12345
```

Replace `12345` with your PID. By default `kill` sends `TERM`, which politely
asks the process to clean up and exit. If it ignores you, `kill -9 12345`
sends `KILL`. That one cannot be ignored, and the process gets no chance to
clean up. Try `TERM` first. Always.

> [!WARNING]
> `pkill NAME` signals every process whose name matches. Run
> `pgrep -a NAME` first so you see exactly what you are about to stop.

## Change priority

The nice value decides who gets CPU first. It runs from -20 (most) to 19
(least). You will rarely tune it, but you should recognize it.

```bash
nice -n 10 sleep 300 &
renice -n 15 -p $!
ps -o pid,ni,comm -p $!
```

`$!` holds the PID of the last background job. The `NI` column shows `15`.
A normal user can only make a process nicer. Going the other way needs
`sudo`.

## Services and schedules

Web servers and databases run as services. systemd starts them, restarts
them, and keeps their logs.

```bash
systemctl status cron
journalctl -u cron -n 20
```

`status` tells you if the service is active and shows its main PID.
`journalctl -u` shows its recent log lines. If you see `System has not been
booted with systemd`, your WSL setup does not run systemd yet. The
[WSL systemd guide](https://learn.microsoft.com/windows/wsl/systemd) shows
how to turn it on.

Cron runs commands on a schedule. Admins and attackers both use it, so CTFs
like to hide things there.

```bash
crontab -l
crontab -e
cat /etc/crontab
ls /etc/cron.d
```

`crontab -l` lists your schedule. `crontab -e` edits it. System schedules
live in `/etc/crontab` and `/etc/cron.d/`, with a user field before the
command.

| Field | Range | Example `30 2 * * 1` |
| --- | --- | --- |
| Minute | 0–59 | `30` |
| Hour | 0–23 | `2` |
| Day of month | 1–31 | `*` (every day) |
| Month | 1–12 | `*` (every month) |
| Day of week | 0–7 (0 and 7 are Sunday) | `1` (Monday) |

That example runs at 02:30 every Monday. `*/5 * * * *` means every five
minutes. Pick one line from `/etc/crontab` and read its five fields out
loud to make sure you can translate it to a real time.

Clean up any `sleep` background jobs you started earlier: run
`pgrep -a sleep` to find their PIDs and stop them with `kill`. Notice
that every process inherits a set of key-value settings when it starts;
next, you will see how environment variables pass those settings down.
