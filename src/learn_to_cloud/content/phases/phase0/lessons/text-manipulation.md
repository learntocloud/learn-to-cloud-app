On Linux, almost everything you need to read is text. Logs, configuration
files, and command output. When a service breaks at 2 AM, nobody opens a
spreadsheet. You search the log, count what matters, and narrow it down
with a few small commands joined together.

Use an Ubuntu terminal, native or WSL. These commands also work on macOS,
except where noted.

## Make a log to practice on

Real logs are large and messy. Start with a small one, so you can check
every answer by eye:

```bash
mkdir -p ~/text-practice
cd ~/text-practice
cat > access.log <<'EOF'
10.0.0.5 GET /index.html 200
10.0.0.7 GET /login 200
10.0.0.5 POST /login 401
10.0.0.9 GET /admin 403
10.0.0.5 POST /login 401
10.0.0.7 GET /images/logo.png 200
10.0.0.9 GET /admin 403
10.0.0.5 POST /login 200
10.0.0.8 GET /missing 404
10.0.0.9 GET /ADMIN 403
EOF
```

`cat > access.log` writes every line up to `EOF` into the file. Each line
has a client IP address, a method, a path, and a status code.

## Read files

```bash
cat access.log
less access.log
head -n 3 access.log
tail -n 3 access.log
wc -l access.log
```

`cat` prints the whole file. That is fine for ten lines and painful for ten
thousand. For big files, use `less`. Press space to page, `/` to search, and
`q` to quit. `head` and `tail` show the start and the end. `wc -l` counts
lines.

`tail -f` follows a file and prints new lines as they arrive. This is how
you watch a service while you test it. Run `tail -f access.log`. In a second
terminal, run `echo "10.0.0.1 GET / 200" >> ~/text-practice/access.log`.
The line appears in the first terminal. Press Ctrl+C to stop.

## Search with grep

If you learn one command from this lesson, make it `grep`. It prints the
lines that match a pattern.

```bash
grep 401 access.log
grep -n admin access.log
grep -i admin access.log
grep -v 200 access.log
grep -E '40[13]' access.log
grep -r flag ~/text-practice
```

`-n` adds line numbers. `-i` ignores case, so it also catches `/ADMIN`. `-v`
flips the match and shows lines without `200`. `-E` enables extended
patterns, and `40[13]` matches `401` or `403`. `-r` searches every file
under a directory. The last command prints nothing, because no file
contains `flag` yet. In the CTF, `grep -r` is how you search a directory
full of files for one string.

## Join commands with pipes

The pipe, `|`, sends one command's output into the next command. This is the
idea that makes the shell powerful. Small tools, chained together.

```bash
cut -d ' ' -f 1 access.log
cut -d ' ' -f 1 access.log | sort
cut -d ' ' -f 1 access.log | sort | uniq -c
cut -d ' ' -f 1 access.log | sort | uniq -c | sort -rn
cut -d ' ' -f 3 access.log | tr 'a-z' 'A-Z'
```

`cut -d ' ' -f 1` keeps the first space-separated field, the IP. `uniq -c`
counts repeated lines, but only when they are next to each
other. That is why you sort first. `sort -rn` puts the biggest numbers on
top. `tr` swaps characters. Here it
prints each path in upper case.

```pipeline
caption: Six of the ten lines in access.log through the full pipeline
blocks:
  - label: access.log
    columns: [ip, method, path, status]
    lines:
      - ["10.0.0.5", "GET", "/index.html", "200"]
      - ["10.0.0.7", "GET", "/login", "200"]
      - ["10.0.0.9", "GET", "/admin", "403"]
      - ["10.0.0.5", "POST", "/login", "401"]
      - ["10.0.0.9", "GET", "/admin", "403"]
      - ["10.0.0.9", "GET", "/ADMIN", "403"]
    note: Six requests, one per line
  - label: cut -d ' ' -f 1
    columns: [ip]
    lines:
      - ["10.0.0.5"]
      - ["10.0.0.7"]
      - ["10.0.0.9"]
      - ["10.0.0.5"]
      - ["10.0.0.9"]
      - ["10.0.0.9"]
    note: Keeps only the first field, the IP
  - label: sort
    columns: [ip]
    lines:
      - ["10.0.0.5"]
      - ["10.0.0.5"]
      - ["10.0.0.7"]
      - ["10.0.0.9"]
      - ["10.0.0.9"]
      - ["10.0.0.9"]
    note: Puts identical IPs next to each other
  - label: uniq -c
    columns: [count, ip]
    lines:
      - ["2", "10.0.0.5"]
      - ["1", "10.0.0.7"]
      - ["3", "10.0.0.9"]
    note: Counts each run of identical lines
  - label: sort -rn
    columns: [count, ip]
    lines:
      - ["3", "10.0.0.9"]
      - ["2", "10.0.0.5"]
      - ["1", "10.0.0.7"]
    kind: accent
    note: Puts the biggest count on top
```

Each stage only sees what the stage before it passed through the pipe.
Run the full pipeline on `access.log` yourself. With all ten lines, the counts
are bigger, but each step does the same thing:

```text
      4 10.0.0.5
      3 10.0.0.9
      2 10.0.0.7
      1 10.0.0.8
```

## Replace text with sed

```bash
sed 's/10.0.0.5/CLIENT-A/g' access.log
cp access.log copy.log
sed -i 's/10.0.0.5/CLIENT-A/g' copy.log
grep CLIENT-A copy.log
```

`s/old/new/g` replaces every match on each line. Without `-i`, `sed` only
prints the result, and the file stays the same. With `-i`, it edits the
file in place.

> [!WARNING]
> `sed -i` has no undo. Run the command without `-i` first, and try it on a
> copy. On macOS, use `sed -i ''`.

## Redirect output

```bash
grep 403 access.log > denied.txt
grep 401 access.log >> denied.txt
ls /nonexistent 2> errors.txt
ls ~/text-practice /nonexistent > all.txt 2>&1
cat all.txt
```

`>` writes to a file and replaces what was there. `>>` appends. `2>` sends
error messages to a file. `2>&1` sends errors to the same place as normal
output, so `all.txt` holds both.

Now put it together. Which IP got the most `403` responses?

```bash
grep ' 403$' access.log | cut -d ' ' -f 1 | sort | uniq -c | sort -rn | head -1
```

You should see:

```output
      3 10.0.0.9
```

Try dropping `sort` before `uniq -c` to see what breaks: `uniq` only
collapses adjacent lines, so the counts split apart. Remove the practice
folder with `rm -r ~/text-practice` once you can trace what each stage
of the pipeline did.
