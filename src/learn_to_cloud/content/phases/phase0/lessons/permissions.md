Linux decides who can read, change, or run every file. Get it wrong one way,
and a private key is readable by everyone. Get it wrong the other way, and
a service cannot start. Most "Permission denied" errors you will see in
cloud work come down to the ideas in this lesson.

Use an Ubuntu terminal, native or WSL. Two steps need `sudo`.

## Users and groups

Every process runs as a user, and every user belongs to one or more groups.
Permissions are checked against those two things.

```bash
id
groups
```

`id` shows your user ID (`uid`), your primary group (`gid`), and all your
groups. `root` has `uid=0` and can do almost anything. If you are in the
`sudo` group, you can run single commands as `root`.

## Read a mode string

```bash
mkdir -p ~/perm-practice
cd ~/perm-practice
echo "practice" > notes.txt
mkdir private
ls -l
```

A line looks like `-rw-r--r-- 1 alex alex 9 Dec 12 10:00 notes.txt`. The
first character is the type: `-` for a file, `d` for a directory. The next
nine are three sets of `rwx`: owner, group, then everyone else. A `-` means
off. The two names are the owner and the group.

The same letters mean different things on a directory. This trips people up:

| Letter | On a file | On a directory |
| --- | --- | --- |
| `r` | Read the contents. | List the names inside. |
| `w` | Change the contents. | Create, delete, or rename entries. |
| `x` | Run it as a program. | Enter it and reach files inside. |

## Change permissions with chmod

Symbolic mode adds (`+`) or removes (`-`) permissions for `u` (owner), `g`
(group), `o` (others), or `a` (all):

```bash
chmod u+x notes.txt
chmod go-r notes.txt
ls -l notes.txt
```

The mode is now `-rwx------`. Octal mode sets everything at once. Each digit
is a sum: `r` is 4, `w` is 2, `x` is 1.

```bash
chmod 644 notes.txt
chmod 600 notes.txt
chmod 700 private
ls -l notes.txt
ls -ld private
```

You will see these four constantly:

| Octal | Mode | Common use |
| --- | --- | --- |
| `644` | `rw-r--r--` | Normal files others can read. |
| `755` | `rwxr-xr-x` | Programs and shared directories. |
| `600` | `rw-------` | Private files, such as SSH keys. |
| `700` | `rwx------` | Private directories. |

`ls -ld` shows the directory itself, not what is inside.

## Owners, groups, and umask

Only `root` can give a file away, so use `sudo`:

```bash
sudo chown root notes.txt
cat notes.txt
sudo chown "$USER" notes.txt
sudo chgrp root notes.txt
sudo chgrp "$(id -gn)" notes.txt
ls -l notes.txt
```

After the first `chown`, `root` owns the file and the mode is still `600`.
Your `cat` fails with `Permission denied`: you are not the owner, and
neither the group nor others have read permission.
The next commands give the file back and reset its group.

```pipeline
caption: The same mode, but a different result for your user
blocks:
  - label: Before changing ownership
    columns: [who, mode, status]
    lines:
      - ["Owner: you", "rw- --- ---", "You can read it"]
    note: Your user matches the owner, so the first triplet applies.
  - label: sudo chown root notes.txt
    columns: [who, mode, status]
    lines:
      - ["Owner: root", "rw- --- ---", "Permission denied"]
    note: Now try cat as your own user. Both non-owner triplets lack read permission.
    kind: warn
  - label: sudo chown "$USER" notes.txt
    columns: [who, mode, status]
    lines:
      - ["Owner: you", "rw- --- ---", "You can read it"]
    note: The owner triplet applies to you again. The mode never changed.
    kind: accent
```

New files get their mode from the umask, the bits to turn off. Run `umask`.
A value of `0022` removes write from group and others. New files get `644`
and new directories get `755`.

## Special bits and sudo

Three special bits matter, especially in the CTF:

```bash
ls -l /usr/bin/passwd
ls -ld /tmp
```

The `s` in `-rwsr-xr-x` is setuid. The program runs as its owner, `root`,
not as you. That is how `passwd` can update a protected file. Setgid shows
as `s` in the group set. A program runs with the file's group, and a
directory passes its group to new files. The `t` on `/tmp` is the sticky
bit. Anyone can create files there, but only the owner can delete them.

Find every setuid program:

```bash
find / -perm -4000 -type f 2>/dev/null
```

Expect standard tools like `passwd`, `sudo`, and `mount`. Anything unusual
is worth a closer look, because a flaw in a setuid program can hand out
root.

> [!WARNING]
> Never set setuid on a shell, an editor, or your own scripts. Anyone could
> then run commands as `root`.

`sudo` runs one command as `root` after it asks for your own password.
`sudo -l` lists what you may run. Use it for the one command that needs it.

Before cleaning up, confirm that `ls -l notes.txt` shows `-rw-------`
(`600`), `ls -ld private` shows `drwx------` (`700`), and `find / -perm
-4000 -type f 2>/dev/null` returns the setuid binaries on your system.
The next time you see `Permission denied`, check `ls -l` and `id` before
reaching for `sudo`.

Clean up with `cd ~` and `rm -r ~/perm-practice`. Next, you will inspect
the programs actively running under those users.
