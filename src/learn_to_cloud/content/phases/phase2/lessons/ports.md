An IP address gets traffic to the right machine. A port gets it to the right
program on that machine. Almost every firewall rule, security group, and
connection string you write in the cloud includes a port. You should know
the common ones without looking them up.

## What a port is

Think of a server as an office building with one street address. That is the
IP address. Inside, every company has its own suite number. That is the port.
A visitor needs both to reach the right desk.

A port is just a number from 0 to 65535. A program asks the operating system
to *listen* on a port. When a TCP or UDP packet arrives for that port, the OS
hands it to that program. Only one program can listen on a given IP, port,
and protocol at a time.

Every connection has two ports. The server side uses a fixed port everyone
knows, like 443. The client side gets a random high port that the OS picks
for this one connection. You saw that in the handshake diagram:
`198.51.100.7:51514` talking to `203.0.113.10:443`.

## Port ranges

| Range | Name | Used for |
| --- | --- | --- |
| 0–1023 | Well-known | Standard services such as SSH, DNS, and HTTP. |
| 1024–49151 | Registered | Databases, app servers, and other common software. |
| 49152–65535 | Ephemeral | Short-lived client ports. |

Those are the official ranges. Linux uses its own ephemeral range by
default, usually 32768–60999. Check yours:

```bash
cat /proc/sys/net/ipv4/ip_local_port_range
```

This matters when you write stateless firewall rules. Return traffic comes
back to a port in that range.

## Ports you need to know

| Port | Protocol | Service |
| --- | --- | --- |
| 22 | TCP | SSH |
| 25, 587 | TCP | SMTP. 25 for server to server, 587 for sending from apps. |
| 53 | UDP and TCP | DNS |
| 80 | TCP | HTTP |
| 443 | TCP (and UDP for HTTP/3) | HTTPS |
| 3306 | TCP | MySQL |
| 3389 | TCP | RDP, remote desktop to Windows |
| 5432 | TCP | PostgreSQL |
| 6379 | TCP | Redis |
| 8080 | TCP | Alternate HTTP, common for dev servers and proxies |

A short rule I follow: 22, 3389, and database ports should never be open to
the whole internet. Open them only to your own IP or a private network.
Many cloud providers also block outbound port 25 to fight spam. That is why
apps send mail on 587 through an email service.

These are defaults, not laws. Anyone can run SSH on port 2222. The port only
tells you what is *likely* there.

## Why low ports need root

On Linux, only `root` can listen on a port below 1024. The idea is old. A
client could trust that a service on a low port was started by the admin,
not by some random user. Today it is mostly a nuisance, but it is still the
default. It is why web servers start as root and then drop privileges, and
why dev servers use 8000 or 8080.

## Try it

Your system keeps a list of well-known ports in `/etc/services`. Search it:

```bash
grep -wE '^(ssh|domain|https|postgresql)' /etc/services
grep -w 6379 /etc/services
```

You see lines like `ssh 22/tcp` and `postgresql 5432/tcp`. Tools like `ss`
use this file to turn numbers into names.

Now run a real listener. In a practice directory, start a small web server:

```bash
mkdir -p ~/ports-practice
cd ~/ports-practice
python3 -m http.server 8000
```

It prints `Serving HTTP on 0.0.0.0 port 8000`. Leave it running. In a second
terminal, ask for the headers:

```bash
curl -I localhost:8000
ss -tln
```

`curl -I` returns `HTTP/1.0 200 OK` and a `Server: SimpleHTTP` line. `ss -tln`
lists listening TCP sockets, and you will find `0.0.0.0:8000`. On macOS, use
`lsof -iTCP -sTCP:LISTEN` instead of `ss`.

Stop the server with `Ctrl+C`. Then try port 80 as a normal user:

```bash
python3 -m http.server 80
```

On Linux it fails with `PermissionError: [Errno 13] Permission denied`. That
is the low port rule. Recent macOS versions allow it, so you may not see the
error there. Clean up with `cd ~` and `rm -r ~/ports-practice`.

Now that you can recognize the common ports (22, 53, 80, 443, 3306,
3389, 5432, 6379, 8080) and explain how clients pick ephemeral ports,
look at how firewalls filter traffic to and from those ports.
