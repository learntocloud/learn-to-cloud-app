Routing is how a packet finds its way from one network to another. Every
"I can't reach it" problem eventually asks the same question: where did the
packet go next? In the cloud, you write the rules that answer it, in route
tables. A single wrong route can cut a whole subnet off the internet.

## Packets and the first decision

Data travels in packets. Each one carries a source and a destination address,
like an envelope.

Before your machine sends a packet, it makes one decision: is the destination
on my own subnet, or somewhere else? It uses its own subnet mask to decide.

```text
My address:  10.0.1.10/24   -> my network is 10.0.1.0/24

To 10.0.1.50  -> inside 10.0.1.0/24  -> local, send it directly
To 10.0.2.50  -> outside             -> remote, send it to the gateway
To 8.8.8.8    -> outside             -> remote, send it to the gateway
```

Local destinations get the packet directly. Remote destinations go to the
default gateway. That is a router on your subnet whose job is to forward
traffic elsewhere. At home, your Wi-Fi router is the gateway. In the cloud,
the provider runs one for every subnet, usually at the subnet's first usable
address.

## Routing tables and longest-prefix match

Every machine and every router has a routing table. Each entry says "for this
range of destinations, send the packet here." Here is a small one:

```text
Destination      Next hop
0.0.0.0/0        10.0.0.1   (default route, toward the internet)
10.0.0.0/16      local      (the whole network)
10.0.5.0/24      10.0.1.4   (a firewall VM)
```

A destination can match more than one row. The rule is simple: the most
specific match wins. That means the row with the longest prefix, the biggest
slash number.

| Destination | Rows that match | Winner | Packet goes to |
| --- | --- | --- | --- |
| `10.0.5.20` | `/0`, `/16`, `/24` | `10.0.5.0/24` | Firewall at `10.0.1.4` |
| `10.0.9.9` | `/0`, `/16` | `10.0.0.0/16` | Delivered locally |
| `8.8.8.8` | `/0` | `0.0.0.0/0` | Gateway at `10.0.0.1` |

`0.0.0.0/0` matches every address, because it has zero fixed bits. It is the
route of last resort. That is why it is called the default route.

## Hops and TTL

A packet rarely reaches its destination in one step. Each router it passes
through is a hop. Every router looks at the destination, checks its own
table, and forwards the packet one step closer.

Every packet also carries a TTL, which stands for "time to live." It is a
counter, not a clock. Each router subtracts 1. If it reaches 0, the router
drops the packet and sends an error back. This stops packets from looping
forever. Linux starts most packets at a
TTL of 64.

## Read your own routes

```bash
ip route
```

Expect something like:

```output
default via 172.20.144.1 dev eth0
172.20.144.0/20 dev eth0 proto kernel scope link src 172.20.157.25
```

The first line is your default route. `via` is the gateway address. The second
line says your own subnet is reachable directly on `eth0`, with no gateway.
That is the local-versus-remote decision, written down.

Now ask the kernel what it would do with a specific address:

```bash
ip route get 8.8.8.8
ip route get 127.0.0.1
```

For `8.8.8.8`, the output includes `via` your gateway. The packet is remote.
For `127.0.0.1`, the output starts with `local` and uses `dev lo`. The packet
never leaves your machine. I use `ip route get` all the time when debugging,
because it shows the route that actually wins, not the one I assumed. On macOS,
use `netstat -rn` and `route get 8.8.8.8` instead.

## Route tables in the cloud

Cloud networks work the same way. You edit the table with a console, CLI, or
Terraform.

- Every cloud network has a built-in local route, so subnets inside it can
  reach each other.
- A public subnet has a `0.0.0.0/0` route to an internet gateway.
- A private subnet has no such route, or sends `0.0.0.0/0` to a NAT gateway.
- More specific routes can force traffic through a firewall first.

> [!TIP]
> When a cloud VM cannot reach something, check the route table for its
> subnet before anything else. Find the most specific route that matches the
> destination. That is where the packet went.

You will do exactly this in the networking lab. A missing or wrong route is
one of the faults you have to find. Look back at `ip route` and
`ip route get 8.8.8.8` on your own machine: trace which line won by
longest-prefix match.

Once a packet from a private subnet reaches your gateway, though, the
public internet still will not accept a private source IP. Next, you will
see how NAT solves that.

Prefer video? [Routers, The Internet & YouTube Offline](https://www.youtube.com/watch?v=AkxqkoxErRk) covers the same ideas.
