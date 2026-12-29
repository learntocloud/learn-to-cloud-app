SSH (Secure Shell) is how you get a terminal on a computer somewhere else.
Almost every Linux server in the cloud is managed over SSH, and it is how you
will get into the Learn to Cloud Linux CTF lab. You will create a key pair now,
so you are ready to connect to a real VM in the next step.

## How SSH works

SSH has two sides. The client runs on your computer; that is the `ssh`
command. The server runs on the remote machine and listens on TCP port 22 by
default. Everything between them is encrypted, including your commands and
their output.

The connection has to answer two questions:

- **Is this the right server?** The server proves it with a host key.
- **Are you allowed in?** You prove it, usually with a key pair.

```pipeline
caption: One handshake, four steps
blocks:
  - label: Nothing is encrypted yet, this is a plain TCP connection
    columns: [who, message]
    lines:
      - ["you", "open a connection to the server on port 22"]
  - label: Question 1, is this the right server?
    columns: [who, message]
    lines:
      - ["server", "sends its host key"]
      - ["you", "compare the fingerprint with known_hosts, first time, accept"]
  - label: Question 2, are you allowed in?
    columns: [who, message]
    lines:
      - ["server", "sends a random challenge"]
      - ["you", "sign it with your private key, it never leaves your machine"]
  - label: Verified, the shell is encrypted from here on
    columns: [who, message]
    lines:
      - ["server", "check the signature against authorized_keys"]
      - ["you and the server", "exchange commands, all encrypted"]
    kind: accent
```

Check that the client is installed:

```bash
ssh -V
```

It prints a version such as `OpenSSH_9.6p1`. Ubuntu, WSL, and macOS include
the client.

## Host keys and the first connection

The first time you connect to a server, SSH has never seen its host key. It
shows you a fingerprint and asks
`Are you sure you want to continue connecting (yes/no/[fingerprint])?`

Type `yes`. SSH saves the key in `~/.ssh/known_hosts`. On every later
connection, it checks that the server still presents the same key. If the key
changes, SSH refuses to connect and prints a loud warning.

That warning is usually harmless in the cloud. Often you destroyed a VM and
got a new one at the same IP address. You will see this in the CTF lab if you
rebuild it. Be sure that is the reason, then remove the old entry with
`ssh-keygen -R HOST`. Do not get in the habit of ignoring it on servers you did
not rebuild yourself.

## Create a key pair

A key pair is two files that belong together. The private key stays on your
computer. The public key goes on every server you want to log in to. The
server uses the public key to check that you hold the matching private key.
The private key itself never leaves your machine.

```bash
mkdir -p ~/.ssh
ssh-keygen -t ed25519 -C "you@example.com" -f ~/.ssh/ltc_ed25519
```

`-t ed25519` picks a modern key type. `-C` adds a comment that helps you
recognize the key later. `-f` sets the file name, so you do not overwrite a key
you may already have. `mkdir -p` makes sure the directory exists first. When asked, enter a passphrase. It protects the key if
someone copies the file.

```bash
ls -l ~/.ssh/ltc_ed25519*
cat ~/.ssh/ltc_ed25519.pub
```

You get `ltc_ed25519`, the private key, and `ltc_ed25519.pub`, the public key.
The `.pub` file is a single line. That line is what you paste into your cloud
provider when you create a VM.

SSH refuses to use a private key that other users can read. Set the
permissions now, so you never hit that error:

```bash
chmod 700 ~/.ssh
chmod 600 ~/.ssh/ltc_ed25519
```

> [!WARNING]
> Never share, upload, or commit your private key. If you think someone has a
> copy, create a new key pair and remove the old public key from every server.

## Connect, copy files, and disconnect

With a VM running, you connect with its user name and public IP address. Your
provider shows both. Replace the example values below with yours:

```bash
ssh -i ~/.ssh/ltc_ed25519 USERNAME@203.0.113.10
```

Typing that every time gets old. Open `~/.ssh/config` in your editor, or
create it, and add an alias:

```text
Host practice-vm
    HostName 203.0.113.10
    User USERNAME
    IdentityFile ~/.ssh/ltc_ed25519
```

Now `ssh practice-vm` does the same thing. I keep one entry per lab VM. It
saves typing and mistakes.

`scp` copies files over the same connection. Use `HOST:PATH` for the remote
side:

```bash
scp notes.txt practice-vm:~/
scp practice-vm:~/notes.txt ./notes-copy.txt
```

To end a session, type `exit` or press `Ctrl+D`. If a session freezes, press
`Enter`, then type `~.` to force the client to disconnect.

Confirm that `ls -l ~/.ssh/ltc_ed25519` shows `-rw-------` and that
`~/.ssh/ltc_ed25519.pub` exists next to it. Keep the private key on your
machine; paste only the `.pub` line into your cloud provider in the next
step when you create and connect to a real VM.
