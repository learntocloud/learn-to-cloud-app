Network Address Translation (NAT) is why your laptop can reach the internet
with a private address. It is also why a private cloud VM can download
updates, yet nobody on the internet can connect to it. Once you understand
NAT, a lot of "why can't I reach it" questions answer themselves.

## Why NAT exists

IPv4 has about 4.3 billion addresses. There are far more devices than that.
The fix was to give most devices private addresses, from ranges like
`192.168.0.0/16` and `10.0.0.0/8`, and share a few public ones.

Private addresses cannot travel on the public internet. Routers there drop
them. So something at the edge of your network has to swap the private
address for a public one on the way out, and swap it back on the way in. That
swap is NAT.

## Source NAT: how your home router does it

Source NAT (SNAT) rewrites the source address of outgoing packets. Your home
router does this every second you are online.

Say two laptops at home both open a website at the same moment. The router has
one public address, `203.0.113.7`. Both laptops even picked the same source
port. The router keeps a translation table to tell them apart:

| Inside (private) | Outside (public) | Destination |
| --- | --- | --- |
| `192.168.1.20:51000` | `203.0.113.7:40001` | `198.51.100.10:443` |
| `192.168.1.21:51000` | `203.0.113.7:40002` | `198.51.100.10:443` |

The website only ever sees `203.0.113.7`. When it replies to port `40002`, the
router looks up that row, rewrites the destination to `192.168.1.21:51000`,
and sends it to the right laptop. The port is what makes sharing one address
possible.

Notice what this means. A row only exists because someone inside started the
connection. A packet that arrives from the internet with no matching row has
nowhere to go, so the router drops it. That is why you cannot connect to your
laptop from outside your home. Even with no firewall, there is simply no
entry to follow.

## Destination NAT and port forwarding

Destination NAT (DNAT) rewrites the destination address of incoming packets.
It is how you let the outside world in on purpose.

Port forwarding is the classic example. You tell the router: "anything that
arrives on port 8080, send to my home server."

```text
Internet                 Router                    Inside
client -> 203.0.113.7:8080  ==DNAT==>  192.168.1.30:80
```

The router creates a fixed rule instead of waiting for a connection from
inside. Cloud load balancers do a version of this. They accept traffic on a
public address and forward it to private VMs behind them.

## NAT in the cloud

Cloud networks use the same two ideas.

- **Public subnet.** VMs get a public IP, or sit behind a load balancer.
  Inbound traffic can reach them.
- **Private subnet.** VMs only have private IPs. To reach the internet, their
  `0.0.0.0/0` route points at a NAT gateway. The NAT gateway does SNAT, just
  like your home router.

A NAT gateway lets private VMs start connections out, for package updates or
API calls. It does not let anyone start a connection in. That is exactly what
you want for databases and backend servers.

> [!TIP]
> If a private VM cannot reach the internet, check two things. Does its
> subnet's route table send `0.0.0.0/0` to a NAT gateway? Is that NAT gateway
> attached and working? This is a common fault in the networking lab.

## See NAT from your own machine

```bash
ip -4 addr
curl -s https://ifconfig.me
echo
```

`ip -4 addr` shows your private address, such as `192.168.1.20` or, on WSL, a
`172.` address. `curl` asks a public server what source address it saw. That
is your public address. The two are different because at least one NAT sits
between you and the internet. On WSL there are often two: WSL to Windows, then
your router.

Run the `curl` command from a phone hotspot or another network and the public
address changes. Your private address may not. That is NAT doing its job.

Pause and sketch that translation table for two laptops sharing one
public IP: notice why an unsolicited inbound packet gets dropped without
a matching row or a DNAT rule, and why a private cloud subnet still
needs a NAT gateway for outbound updates. Next, look at how clients find
the right IP address in the first place using DNS.

Prefer video? [Network Address Translation](https://www.youtube.com/watch?v=FTUV0t6JaDA) covers the same ideas.
