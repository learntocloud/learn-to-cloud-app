Every cloud resource talks over a network. When something "cannot connect",
the cause is usually one of a few things: no address, no route, a name that
does not resolve, or nothing listening on the port. This lesson gives you a
command for each, so you can check them in order instead of guessing.

Use an Ubuntu terminal, native or WSL.

## Interfaces and routes

An interface is a network connection on your machine. A route tells the
system where to send traffic. Check both:

```bash
ip addr
ip a
ip route
```

`ip addr`, or the short `ip a`, lists your interfaces. `lo` is loopback. Its
address, `127.0.0.1`, always means "this machine". Another interface, often
`eth0`, holds the address other machines use to reach you. Find its `inet`
line, such as `172.24.18.5/20`. The `/20` is the prefix length of the
subnet.

`ip route` shows the routing table. The `default via` line is your gateway.
Any traffic outside your local subnets goes there.

Older tutorials use `ifconfig` and `iwconfig`. They are legacy, and many
systems no longer install them. You can ignore them and use `ip`. The one
exception is macOS, which has no `ip` command. Use `ifconfig` and
`netstat -rn` there.

## DNS: names to addresses

Computers connect to IP addresses. People type names. DNS is the system in
between. Install the tools first, because a minimal Ubuntu does not ship
them:

```bash
sudo apt update
sudo apt install dnsutils
```

Now ask some questions:

```bash
dig example.com
dig +short example.com
dig +short learntocloud.guide A
dig +short example.com MX
dig +short example.com NS
nslookup learntocloud.guide
```

Plain `dig` shows the full answer, including the time to live (TTL) of each
record. Most days, I just want the value, so I use `+short`. These record
types are the ones to know first:

| Record type | What it holds |
| --- | --- |
| `A` | An IPv4 address for the name. |
| `MX` | The mail servers for the domain. |
| `NS` | The name servers that hold the domain's records. |

`nslookup` is older and gives a similar answer. It is worth knowing because
it also exists on Windows.

## The resolver files

Two files decide how your machine looks up names:

```bash
cat /etc/hosts
cat /etc/resolv.conf
```

`/etc/hosts` maps names to addresses by hand. In a default setup, the system
checks it before DNS. That is where `localhost` comes from.
`/etc/resolv.conf` lists your DNS servers on `nameserver` lines. On Ubuntu,
it often points to `127.0.0.53`, a local resolver service. On WSL, it says
WSL generated it. Edits you make there can disappear after a restart.

## Listening ports

A service waits for connections on a port. If nothing listens, nothing can
connect. Check what is open:

```bash
ss -tulpn
sudo ss -tulpn
```

The flags are TCP (`-t`), UDP (`-u`), listening only (`-l`), process (`-p`),
and numbers instead of names (`-n`). Each line shows an address and port,
such as `127.0.0.53:53` for the local DNS resolver. `0.0.0.0` or `*` means
any interface can reach it. `127.0.0.1` means only this machine can.
Without `sudo`, you cannot see process names for services owned by other
users.

> [!TIP]
> In the CTF, run `ss -tulpn` early. A port you do not expect usually points
> at a service worth a closer look.

## Test a connection

```bash
ping -c 4 example.com
curl -I https://example.com
curl -I https://learntocloud.guide
```

`ping -c 4` sends four requests and stops. Without `-c`, it runs until you
press Ctrl+C. Some networks block ping. No reply does not always mean the
host is down.

`curl -I` sends a `HEAD` request and prints only the response headers. The
first line shows the status, such as `HTTP/2 200`. A `301` or `308` is a
redirect. Add `-L` to follow it. Some servers do not allow `HEAD` and reply
`405`. The site still works. To check that, send a normal `GET` and print
only the status:

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://learntocloud.guide
```

Notice the order those tools follow: `ip route` tells you where packets
leave your machine (your default gateway), `dig +short` tells you which
IP address a domain points to, `ss -tulpn` tells you what is actually
listening locally, and `curl` tests whether an HTTP server answers. Keep
that sequence handy. You will use it in the Linux CTF and across all of
Phase 1.
