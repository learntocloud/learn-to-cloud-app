"It cannot connect" is the most common networking ticket you will ever get.
It is also the vaguest. This lesson gives you an order to check things in,
and a tool for each step. Work through the layers, and the problem usually
shows itself. Phase 1 introduced `ping`, `ss`, and `curl`. Here you use them
together, with a few new tools.

Use an Ubuntu terminal, native or WSL.

## The order

Check from the bottom up. Each step depends on the one before it, so do not
skip ahead:

| Step | Question | Tool |
| --- | --- | --- |
| 1. DNS | Does the name resolve to the right address? | `dig +short` |
| 2. Route | Is there a path to that address? | `ip route get`, `ping`, `traceroute` |
| 3. Port | Can I open a TCP connection to the port? | `nc -zv`, `curl -v telnet://` |
| 4. Host | Is the service listening, on the right address? | `ss -lntp` |
| 5. App | Does the app answer correctly? | `curl -v https://...` |

You already know step 1 from the `dig` lesson. The rest of this lesson
covers steps 2 to 4.

> [!TIP]
> Test from more than one place. If it works from inside the network but not
> from your laptop, look at firewalls and public routes. If it fails
> everywhere, look at the app or the host.

## Route: ping and traceroute

`ping` uses ICMP, a helper protocol next to TCP and UDP that carries control
messages like "are you there".

```bash
ping -c 4 example.com
```

Read the result honestly:

- Replies come back. The name resolved, there is a route, and the host is up.
- `Name or service not known`. DNS failed. You never sent a packet.
- `100% packet loss`. Something did not answer. That is all you know.

Many cloud firewalls do not allow ICMP unless you add a rule for it. A VM can
run a healthy web server and still ignore every ping. No reply does not mean
down.

`traceroute` shows the routers between you and a destination:

```bash
sudo apt install traceroute
traceroute example.com
```

On Windows, the command is `tracert example.com`. Each line is one hop, with
three round-trip times. A line of `* * *` means that hop did not reply in
time. Many routers and most cloud networks ignore these probes. If later hops
still show up, the `* * *` lines are harmless. If everything after one hop is
`* * *`, the path may stop there. Treat it as a hint, not proof.

`mtr` combines ping and traceroute in one live view. It is optional. Install
it with `sudo apt install mtr-tiny` and run `mtr example.com`.

## Port: nc

Most cloud apps speak TCP. The question that matters is usually "can I open a
connection to this port", not "does it answer ping".

```bash
nc -zv -w 3 example.com 443
nc -zv -w 3 example.com 22
```

`-z` only checks the port and sends no data. `-v` prints the result. `-w 3`
gives up after three seconds. Port `443` should print `succeeded`. Port `22`
will likely time out, because that server does not offer SSH to the public.

Read the result with the handshake lesson in mind. `succeeded` means the path
is open and something listens. `Connection refused` means you reached the
host, but nothing listens on that port. A timeout means a firewall dropped
the packet, or there is no route.

No `nc`? `curl` can do the same check. Press `Ctrl+C` to quit once it
connects:

```bash
curl -v telnet://example.com:443
```

Look for a `Connected to` line. Newer versions of `curl` print
`Established connection to` instead. Both mean the port is open.

## Host: is it listening, and where?

If the port is refused or times out, log in to the server and look at its
sockets. Add `sudo` to see process names for services owned by other users:

```bash
sudo ss -lntp
```

The `Local Address` column is the one that matters. It tells you who can
reach the service.

| Local address | Who can connect |
| --- | --- |
| `0.0.0.0:22` | Anyone who can reach any IPv4 address on this machine. |
| `[::]:22` | The same, for IPv6. On Linux, often IPv4 too. |
| `127.0.0.1:8000` | Only programs on this same machine. |
| `10.0.1.5:5432` | Only traffic sent to that one address. |

A service bound to `127.0.0.1` is invisible to the network, no matter what
your firewall or security group says. This is a classic lab bug. The app
works with `curl localhost` on the VM. From your laptop, it times out or is
refused. You open the security group, and it still fails. Then `ss` shows
`127.0.0.1:8000`. The fix is in the app's config: bind to `0.0.0.0` or to
the VM's private IP.

Try it. In a second terminal, start a small web server bound to loopback:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

In your first terminal, find it and talk to it:

```bash
ss -lnt 'sport = :8000'
curl -I http://127.0.0.1:8000
```

`sport` means source port, which for a listener is its own port. You see
`LISTEN` on `127.0.0.1:8000`, and `curl` gets `HTTP/1.0 200 OK`. Stop the
server with `Ctrl+C`, then run the `ss` command again. Only the header line
is left.

On macOS, `ss` does not exist. Use `lsof -i :8000` instead. It also works on
Linux. Older guides use `netstat -lntup`. It is a legacy tool, so prefer `ss`.

## Connection state

Drop `-l` to see connections that are open right now:

```bash
ss -tn
```

`ESTAB` means established. `Peer Address:Port` is the other end. Over SSH,
you see your laptop's IP and port `22` on the local side. `SYN-SENT` means a
connection is still trying to open. Many of those to one address usually
means a firewall drops the traffic.

## Use it in the lab

This is the exact routine for the networking lab. The lab breaks things on
purpose at each of these layers. Write down what each step showed you. That
record is half the work. Next, you move up to HTTP, status codes, headers,
and TLS.
