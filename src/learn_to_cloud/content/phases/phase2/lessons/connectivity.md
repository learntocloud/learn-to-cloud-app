"It cannot connect" is the most common networking ticket you will ever get.
It is also the vaguest. This lesson gives you a few tools and, more
importantly, an order to use them in. Work through the layers, and the
problem usually shows itself.

Use an Ubuntu terminal, native or WSL. macOS has all of these tools too.

## ping and ICMP

`ping` sends small ICMP echo requests and waits for replies. ICMP is a helper
protocol that sits next to TCP and UDP. It carries control messages like
"are you there" and "I could not deliver that".

```bash
ping -c 4 example.com
```

`-c 4` sends four requests and stops. Each reply line shows the round-trip
`time` in milliseconds. The summary at the end shows packet loss and the
min, average, and max time.

Read the result honestly:

- Replies come back. The name resolved, there is a route, and the host is up.
- `Name or service not known`. DNS failed. You never sent a packet.
- No replies, `100% packet loss`. Something did not answer. That is all you
  know.

That last one catches people. Many cloud firewalls and security groups do not
allow ICMP unless you add a rule for it. A VM can be running a perfectly
healthy web server and still ignore every ping. No reply does not mean down.

## traceroute

`traceroute` shows the routers between you and a destination. It sends
packets that are allowed only a few hops, then more each time. Each router
that drops one sends back a message, which reveals where it is.

```bash
sudo apt install traceroute
traceroute example.com
```

On Windows, the command is `tracert example.com`. Each line is one hop, with
three round-trip times. Times usually grow as you go further.

A line of `* * *` means that hop did not reply in time. Many routers and most
cloud networks do not answer these probes. If later hops still show up, the
`* * *` lines are harmless. If everything after a certain hop is `* * *`, the
path may stop there, or the rest of the route just stays quiet. Treat it as a
hint, not proof.

If you want ping and traceroute in one live view, `mtr` does that. Install it
with `sudo apt install mtr-tiny` and run `mtr example.com`. It is optional,
but I like it for spotting a hop that drops packets now and then.

## Test a TCP port

Most cloud apps speak TCP. The question that matters is usually "can I open a
connection to this port", not "does it answer ping".

```bash
nc -zv -w 3 example.com 443
nc -zv -w 3 example.com 22
```

`-z` only checks the port and sends no data. `-v` prints the result. `-w 3`
gives up after three seconds. If the name has several addresses, `nc` tries
each one in turn. Port `443` should print `succeeded`. Port `22`
will likely time out, because that server does not offer SSH to the public.

The result tells you a lot:

| Result | Likely meaning |
| --- | --- |
| `succeeded` | The path is open and something is listening. |
| `Connection refused` | You reached the host. Nothing listens on that port. |
| Timeout | A firewall dropped it, or there is no route. |

No `nc`? `curl` can do the same check. Press `Ctrl+C` to quit once it
connects:

```bash
curl -v telnet://example.com:443
```

Look for a `Connected to` line in the output. Newer versions of `curl` print
`Established connection to` instead. Both mean the port is open.

## A troubleshooting order

Check from the bottom up. Each step depends on the one before it, so do not
skip ahead:

| Step | Question | Tool |
| --- | --- | --- |
| 1. DNS | Does the name resolve to the right address? | `dig +short` |
| 2. Route | Is there a path to that address? | `ip route`, `traceroute` |
| 3. Port | Can I open a TCP connection to the port? | `nc -zv`, `curl -v telnet://` |
| 4. App | Does the app answer correctly? | `curl -v https://...` |

> [!TIP]
> Test from more than one place. If it works from inside the network but not
> from your laptop, look at firewalls and public routes. If it fails
> everywhere, look at the app or the host.

This is the exact routine you will use in the networking lab. The lab
breaks things on purpose at each of these layers, and writing down what
each step showed you is half the work.

Keep three habits from this lesson: do not assume a host is down just
because `ping` gets no reply, treat `* * *` lines in `traceroute` as
clues rather than proof, and use `nc -zv` to separate a refused port
(nothing listening) from a timeout (filtered or unrouted). Next, you
will map all of these pieces onto your cloud provider's VPC or VNet.
