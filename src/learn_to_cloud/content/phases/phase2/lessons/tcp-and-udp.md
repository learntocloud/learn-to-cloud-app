Every connection you make in the cloud picks one of two delivery styles: TCP
or UDP. Knowing which one an app uses tells you which ports to open, which
firewall rules to write, and what "slow" or "broken" probably means. You will
lean on this in the networking lab when traffic does not get through.

## Where the transport layer sits

IP gets a packet from one machine to another. That is all it promises. It
does not care which program on the machine should get the data. It does not
care if packets arrive out of order or not at all.

The transport layer sits on top of IP and fixes the first problem with ports.
A port number says which program gets the data. TCP and UDP are the two
transport protocols you will meet every day. They differ in how much they do
about the second problem.

## TCP: reliable, ordered, connected

TCP sets up a connection before any data moves. Both sides agree to talk,
and both sides keep track of what they sent and what they received. You will
see exactly how in the next lesson on the handshake.

Once connected, TCP gives you four things:

- **Ordering.** Every byte has a sequence number. The receiver puts data back
  in order, even if packets took different paths.
- **Retransmission.** The receiver acknowledges what it got. If the sender
  hears nothing back in time, it sends the data again.
- **Flow control.** The receiver says how much it can accept right now. The
  sender does not flood a slow receiver.
- **Congestion control.** The sender slows down when the network looks busy.

The app just sees a clean stream of bytes. That is why most things you build
use TCP. The cost is extra round trips and waiting. One lost packet holds up
everything behind it until it is resent.

## UDP: fire and forget

UDP has no connection. The sender wraps data in a datagram, adds a port, and
sends it. There is no handshake, no acknowledgment, and no retry. If a packet
is lost, UDP does not know or care.

That sounds worse. Sometimes it is exactly what you want. The header is tiny,
there is no setup delay, and a late packet does not block the next one. On a
voice call, a word that arrives half a second late is useless anyway. Better
to skip it and play the next one.

If an app over UDP needs reliability, the app builds it itself.

## Side by side

| | TCP | UDP |
| --- | --- | --- |
| Connection | Yes, handshake first | No |
| Delivery | Guaranteed or the connection fails | Best effort |
| Order | Kept | Not kept |
| Overhead | Higher | Low |
| Good for | Web, APIs, SSH, databases | DNS lookups, voice, video, games |

## Where you will see each one

- **HTTP/1.1 and HTTP/2** run over TCP, usually on port 443.
- **SSH** runs over TCP port 22. A lost keystroke is not acceptable.
- **DNS** mostly uses UDP port 53. Queries are small, and one packet each way
  is fast. When a response is too big, or for zone transfers, DNS falls back
  to TCP port 53. Open both.
- **Voice and video calls** usually use UDP. Speed beats perfection.
- **HTTP/3** runs over QUIC, which runs over UDP port 443. QUIC adds its own
  reliability and encryption on top. It is a good example of building what
  you need on UDP instead of taking all of TCP.

That last one catches people. A firewall that only allows TCP 443 still
works, because browsers fall back to HTTP/2. It just never uses HTTP/3.

## See it on your machine

`ss` lists sockets. Run it in an Ubuntu terminal, native or WSL:

```bash
ss -tn
ss -uan
```

`-t` shows TCP, `-u` shows UDP, `-n` shows numbers instead of names, and `-a`
includes listening sockets. The TCP list shows connections in `ESTAB` state
with a local and a peer address. On native Ubuntu, the UDP list often shows
port 53 on `127.0.0.53`. That is the local DNS resolver. On macOS, use
`netstat -an -p tcp` and `netstat -an -p udp` instead.

Notice the trade-off you just saw in `ss`: TCP adds ordering,
retransmission, flow control, and congestion control at the cost of a
handshake; UDP skips all of that for speed, which is why DNS uses UDP
port 53 (falling back to TCP 53 for large answers) and HTTP/3 runs over
QUIC on UDP 443. Next, look closely at what happens during that TCP
handshake and why each failure looks different.

Prefer video? [TCP and UDP Explained](https://www.youtube.com/watch?v=uwoD5YsGACg) covers the same ideas.
