Backups, log exports, and release downloads almost always arrive as an
archive. You need to pack them, peek inside, and unpack them without
surprises. In the CTF, you will also meet files with no extension and need
to work out what they are.

Use an Ubuntu terminal, native or in WSL.

## Two different jobs

People say "zip it up" for two separate things. Keep them apart in your head.

An archive joins many files into one. It keeps names, folders, and
permissions. `tar` does this. A plain `.tar` file is not any smaller.

Compression makes data take fewer bytes. `gzip` and `bzip2` compress one
file at a time. That is why you see `.tar.gz`: archive first, then
compress. A `.zip` file does both in one format.

## Make something to pack

```bash
mkdir -p ~/archive-practice/project/logs
cd ~/archive-practice
for i in 1 2 3; do seq 1 20000 > "project/logs/app$i.log"; done
echo "Project notes" > project/README.txt
du -sh project
```

That gives you three log files full of numbers. `du -sh` shows the
directory's total size in a readable form.

## Use tar

```bash
tar -cvf project.tar project
tar -czvf project.tar.gz project
tar -cjvf project.tar.bz2 project
ls -lh project.tar*
```

`-c` creates, `-v` lists each file as it goes, and `-f` names the archive.
`-z` adds gzip and `-j` adds bzip2. Compare the sizes. The `.tar` is about
as big as the folder. The compressed ones are much smaller.

Now look inside without unpacking:

```bash
tar -tf project.tar.gz
```

`-t` lists the paths. I always do this before extracting anything I did not
make myself. You want to know where those files are going to land.

Extract into a fresh directory and prove nothing changed:

```bash
mkdir restore
tar -xzvf project.tar.gz -C restore
diff -r project restore/project && echo "identical"
```

`-x` extracts and `-C` picks the destination. `diff -r` compares two
directory trees and stays quiet when they match, so you see `identical`.

> [!WARNING]
> `tar -x` overwrites files with the same path, without asking. When in
> doubt, extract into an empty directory.

## Use gzip, bzip2, and zip

```bash
cp project/logs/app1.log single.log
gzip single.log
ls -lh single.log.gz
gunzip single.log.gz
bzip2 -k single.log
ls -lh single.log*
```

`gzip` replaces the file with a `.gz` version, and `gunzip` brings it back.
`bzip2 -k` keeps the original next to the compressed copy. Undo `.bz2` with
`bunzip2`.

Ubuntu does not always ship `zip`, so install it if needed:

```bash
sudo apt install zip unzip
zip -r project.zip project
unzip -l project.zip
unzip -d restore-zip project.zip
```

`-r` includes the whole folder. `unzip -l` lists, and `-d` sets the
destination. Use zip when you share files with Windows users. On Linux
servers, `.tar.gz` is the norm.

## Identify mystery files

A file name can lie, or have no extension at all. `file` ignores the name
and reads the first bytes to find the real type:

```bash
cp project.tar.gz mystery
file mystery single.log project.tar.bz2
```

`mystery` shows up as `gzip compressed data`. Now you know which tool to
reach for. This is exactly the move you will make in the CTF.

> [!TIP]
> CTF data is often encoded, not compressed. `base64 -d` decodes Base64
> text. `xxd FILE | head` shows raw bytes as hex when `file` has no idea.

Try one:

```bash
echo "ZmxhZ3twcmFjdGljZX0=" | base64 -d
```

```output
flag{practice}
```

Clean up with `cd ~` and `rm -r ~/archive-practice` once `diff -r` has
confirmed your extracted `.tar.gz` matches the original folder. You now
have every tool you need for the Phase 1 Linux CTF: navigation, `grep`
and pipes, permissions, processes, environment variables, Bash, and
archives. Head to verification next to deploy the lab and solve all 18
challenges.
