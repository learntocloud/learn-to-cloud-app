Before TCP sends a single byte of your data, the two sides shake hands. When
a connection fails, *how* it fails tells you where to look. Timeouts, refused
connections, and resets each point at a different problem. Reading them
correctly will save you hours in the networking lab.

## SYN, SYN-ACK, ACK

Each side picks a random starting sequence number. The handshake is how they
tell each other those numbers and confirm they heard.

```text
Client (198.51.100.7:51514)              Server (203.0.113.10:443)

  SYN      seq=1000              ------>
                                 <------  SYN-ACK  seq=5000 ack=1001
  ACK      seq=1001 ack=5001     ------>

           connection is ESTABLISHED on both sides
```

1. The client sends `SYN` with its starting number, 1000. "I want to talk."
2. The server replies `SYN-ACK`. It sends its own number, 5000, and
   `ack=1001`. That means "I got your 1000. I expect 1001 next."
3. The client sends `ACK` with `ack=5001`. "Got yours too."

The SYN counts as one byte, so each `ack` is the other side's number plus
one. After three packets, data can flow. That is one full round trip before
anything useful happens. This is part of why HTTP/3 moved to UDP.

## Closing a connection

A clean close uses `FIN`. Each side closes its own direction:

```text
Client                                   Server
  FIN                            ------>
                                 <------  ACK
                                 <------  FIN
  ACK                            ------>
```

Often the server's `ACK` and `FIN` go out together, so you see three packets.

`RST` (reset) is the rude version. It means "stop, this connection is dead"
with no goodbye. A host sends `RST` when a packet arrives for a port or
connection it knows nothing about.

## What the error tells you

This table is the useful part. I check it in my head every time a connection
fails.

| What you see | What happened | Likely cause |
| --- | --- | --- |
| Timeout | Your SYN got no answer at all. | A firewall silently dropped it, a route is wrong, or the host is down. |
| Connection refused | The host answered your SYN with `RST`. | The host is reachable, but nothing listens on that port. |
| Connection reset | `RST` arrived after the connection was open. | The app crashed, or something in the middle killed the connection. |

Refused is usually good news. The network path works. Go check the service.
One exception: some firewalls *reject* instead of drop. They send back `RST`
on purpose, so a refusal can also mean a reject rule. Timeout means look at
the network: firewall rules, security groups, routes.

## Watch it with curl

`curl -v` prints each step of a request. Try a real site, a closed port, and
an address that never answers:

```bash
curl -v -o /dev/null https://example.com
curl -v http://127.0.0.1:9
curl -v --connect-timeout 5 http://192.0.2.1
```

The first shows `Trying` with an IP and port, then `Connected to`. Newer
curl versions say `Established connection to` instead. The handshake
happened between those two lines. The second fails fast with
`Connection refused`, because nothing listens on port 9. The third waits
five seconds and fails with `Connection timed out`. `192.0.2.1` is reserved
for documentation, so nothing replies.

## Watch the packets with tcpdump

This part is optional. `tcpdump` shows packets as they pass. Install it on
Ubuntu, native or WSL, with `sudo apt install tcpdump`. Open two terminals.
In the first, run:

```bash
sudo tcpdump -i any -nn 'tcp port 443' -c 10
```

`-i any` listens on all interfaces. `-nn` shows IPs and port numbers, not
names. The quoted filter keeps only TCP port 443. `-c 10` stops after ten
packets. In the second terminal, run `curl -s -o /dev/null https://example.com`.

The first three lines are the handshake. Look at the `Flags` field:

| Flag | Meaning |
| --- | --- |
| `[S]` | SYN |
| `[S.]` | SYN-ACK. The `.` means ACK. |
| `[.]` | Plain ACK |
| `[P.]` | Data being pushed, with ACK |
| `[F.]` | FIN |
| `[R]` | Reset |

You also see `seq` and `ack` values, just like the diagram above.

> [!NOTE]
> On macOS, `-i any` may not work. Use `-i en0` instead.

Those three `curl` tests gave you two distinct failure signatures:
`Connection refused` means the server answered `SYN` with `RST` (check
the service on that port), while a timeout means your `SYN` vanished
(check routes and firewalls). Next, learn the common port numbers you
will see in those connections and rules.

Prefer video? [TCP Three-Way Handshake](https://www.youtube.com/watch?v=xMtP5ZB3wSk) covers the same ideas.
