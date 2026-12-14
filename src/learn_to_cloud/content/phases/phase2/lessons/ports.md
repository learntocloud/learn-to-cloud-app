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

## Try it

Your system keeps a list of well-known ports in `/etc/services`. Search it:

```bash
grep -wE '^(ssh|domain|https|postgresql)' /etc/services
grep -w 6379 /etc/services
```

You see lines like `ssh 22/tcp` and `postgresql 5432/tcp`. Tools like `ss`
use this file to turn numbers into names.

On Linux, only `root` can listen on a port below 1024 by default. That is why
dev servers use ports like 8000 or 8080.

Next, look at how firewalls filter traffic to and from these ports.
