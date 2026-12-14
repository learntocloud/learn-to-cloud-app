You already used `dig +short` in Phase 1 to turn a name into an address. Now
you will read the full answer, ask specific servers, and watch a lookup walk
the DNS tree. When a cloud app "cannot be reached", this is how you prove
whether DNS is the problem or not.

Use an Ubuntu terminal, native or WSL. If you skipped the install in Phase 1,
run it now:

```bash
sudo apt update
sudo apt install dnsutils
```

On macOS, `dig` and `nslookup` are already installed.

## Read a full dig answer

```bash
dig example.com
```

The output looks noisy at first. It has the same shape every time, so learn
it once:

```output
; <<>> DiG 9.20.24-1ubuntu0.5-Ubuntu <<>> example.com
;; global options: +cmd
;; Got answer:
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 4821
;; flags: qr rd ra; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 1

;; OPT PSEUDOSECTION:
; EDNS: version: 0, flags:; udp: 65494
;; QUESTION SECTION:
;example.com.                   IN      A

;; ANSWER SECTION:
example.com.            2793    IN      A       203.0.113.10

;; Query time: 14 msec
;; SERVER: 127.0.0.53#53(127.0.0.53) (UDP)
;; WHEN: Sat Dec 12 22:26:28 EST 2026
;; MSG SIZE  rcvd: 56
```

Your version, addresses, TTL, and server will differ. A real name often
returns more than one `A` record. Here is what matters:

| Part | What it tells you |
| --- | --- |
| `status` | `NOERROR` worked. `NXDOMAIN` means the name does not exist. `SERVFAIL` means the resolver could not get an answer. |
| `flags` | `qr` is a response. `rd` means you asked for recursion. `ra` means the server offers it. `aa` means the answer came from an authoritative server. |
| `QUESTION` | What you asked: the name, class `IN`, and type `A`. |
| `ANSWER` | Name, TTL in seconds, class, type, value. |
| `SERVER` | Which resolver answered. |

`status` is the first thing I read. `NXDOMAIN` and `SERVFAIL` point at very
different problems. The first is usually a typo or a missing record. The
second is usually a broken zone or an unreachable name server.

## Ask for what you want

```bash
dig +short example.com
dig example.com MX
dig example.com AAAA
dig @1.1.1.1 example.com
dig -x 8.8.8.8
```

`+short` strips everything except the values. Put a record type after the
name to ask for it, such as `MX` or `AAAA`. The default is `A`.

`@1.1.1.1` sends the question to that server instead of your usual one. This
is the most useful trick in this lesson. If your resolver and a public one
disagree, the problem is your resolver or its cache, not the record. In the
cloud, you can also point `@` straight at a zone's authoritative server to
see what it really holds.

`-x` does a reverse lookup: address to name. It asks for a `PTR` record, and
`8.8.8.8` returns `dns.google.`. Many addresses have no `PTR` record at all.
That is normal.

## Follow the whole path

```bash
dig +trace example.com
```

`+trace` does the walk itself instead of letting your resolver do it. It asks
your resolver only for the list of root servers. You see that block of `NS`
records for `.` first. Then comes a block from a root server listing `NS`
records for `com.`, then a block from a `.com` server listing the `NS` records
for `example.com`, and finally the `A` record from an authoritative server.
This is the resolution path from the last lesson, live.

> [!NOTE]
> Some networks block outgoing DNS to anything but their own resolver. If
> `+trace` hangs or times out right after the root server list, that is
> likely why. Try it from a cloud VM instead.

## Watch the cache work

Ask your resolver the same question twice, a few seconds apart:

```bash
dig example.com | grep -A1 'ANSWER SECTION'
sleep 5
dig example.com | grep -A1 'ANSWER SECTION'
```

The TTL in the second answer is lower, by about the time you waited. The
resolver did not ask again. It served the cached answer and counted down.
When the TTL hits zero, it fetches a fresh copy and the number jumps back up.

This is why a change you just made can look "not applied". Check the TTL
before you check anything else.

## nslookup

`nslookup` is older and less detailed. It is worth knowing because it works on
Windows too, and you will meet it in other people's runbooks.

```bash
nslookup example.com
nslookup -type=MX gmail.com
nslookup example.com 1.1.1.1
```

`-type=` picks the record type. A server name at the end works like `@` in
`dig`. The `Non-authoritative answer` line just means the answer came from a
recursive resolver, often from its cache, not from the zone's own server.

In the networking lab, run `dig` against the names you are given before
you touch anything else. Compare `dig gmail.com MX` with
`nslookup -type=MX gmail.com` and watch the TTL tick down across two
queries to confirm you can read `status`, TTL, and `SERVER` cleanly.

Once DNS returns the right IP address, the next question is whether
packets can actually reach that address and open a port. That is next.
