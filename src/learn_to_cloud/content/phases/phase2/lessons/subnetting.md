Subnetting is how you cut one big address range into smaller pieces. Every
cloud network you build starts here: you pick a range for the network, then
split it into subnets for web servers, databases, and everything else. It
looks scary at first. It is mostly one idea, applied over and over.

## CIDR notation: network bits and host bits

An IPv4 address has 32 bits. A CIDR block like `10.0.0.0/24` splits those bits
into two parts. The number after the slash says how many bits, from the left,
belong to the network. Those bits are fixed. The rest are host bits, and you
can change them to give each machine its own address.

```text
10.0.0.0/24
00001010.00000000.00000000 . 00000000
|------ 24 network bits ---| |8 host|
```

With 8 host bits, you get 2^8 = 256 addresses, from `10.0.0.0` to
`10.0.0.255`. A bigger slash number means fewer host bits and a smaller
network. That feels backwards at first. It stops feeling backwards quickly.

The subnet mask is the same idea written as an address. Network bits are 1,
host bits are 0. `/24` is `11111111.11111111.11111111.00000000`, which is
`255.255.255.0`.

## Network, broadcast, and usable hosts

Two addresses in every subnet are not for machines:

- The **network address** has all host bits set to 0. It names the subnet
  itself, like `10.0.0.0`.
- The **broadcast address** has all host bits set to 1. It means "everyone in
  this subnet," like `10.0.0.255`.

So the usable hosts in a classic subnet are 2^n − 2, where n is the number of
host bits. These are the sizes I reach for most:

| CIDR | Subnet mask | Host bits | Total addresses | Usable (2^n − 2) |
| --- | --- | --- | --- | --- |
| `/16` | `255.255.0.0` | 16 | 65,536 | 65,534 |
| `/20` | `255.255.240.0` | 12 | 4,096 | 4,094 |
| `/24` | `255.255.255.0` | 8 | 256 | 254 |
| `/26` | `255.255.255.192` | 6 | 64 | 62 |
| `/28` | `255.255.255.240` | 4 | 16 | 14 |

A common cloud pattern is a `/16` for the whole network and `/24` subnets
inside it. Memorize that one.

## Worked example: split a /16 into /24s

You have `10.0.0.0/16`. You want `/24` subnets. Going from 16 to 24 network
bits borrows 8 bits, so you get 2^8 = 256 subnets. Only the third octet
changes:

```text
10.0.0.0/24     10.0.0.0   - 10.0.0.255
10.0.1.0/24     10.0.1.0   - 10.0.1.255
10.0.2.0/24     10.0.2.0   - 10.0.2.255
...
10.0.255.0/24   10.0.255.0 - 10.0.255.255
```

Which subnet holds `10.0.37.200`? With `/24`, the first three octets are the
network. So it is in `10.0.37.0/24`. The network address is `10.0.37.0`, the
broadcast is `10.0.37.255`, and usable hosts run from `.1` to `.254`.

Now try it with `/26`. A `/26` has 64 addresses, so the fourth octet splits
into blocks that start at 0, 64, 128, and 192. 200 falls in the block that
starts at 192. The subnet is `10.0.37.192/26`, with broadcast `10.0.37.255`.

> [!IMPORTANT]
> Cloud providers reserve more than two addresses per subnet. AWS and Azure
> reserve 5: the first four and the last. Google Cloud reserves 4: the first
> two and the last two. A `/24` gives you 251 usable addresses on AWS or
> Azure, and a `/28` gives you only 11.

This is why subnets that look big enough on paper sometimes run out in the
cloud. Plan with the cloud's numbers, not the textbook's.

## Check your math

You do not need to install anything. Python ships with an `ipaddress` module:

```bash
python3 -c "import ipaddress; n = ipaddress.ip_network('10.0.37.192/26'); print(n.netmask, n.broadcast_address, n.num_addresses)"
python3 -c "import ipaddress; print(ipaddress.ip_interface('10.0.37.200/24').network)"
```

The first command prints `255.255.255.192 10.0.37.255 64`. The second prints
`10.0.37.0/24`, the subnet that holds the address.

If you prefer a dedicated tool, install `ipcalc` on Ubuntu:

```bash
sudo apt install ipcalc
ipcalc 10.0.37.200/24
```

It shows the network, broadcast, mask, and host range, with the binary next to
each one. Do the math by hand first, then check it. You will need this skill in
the networking lab, where a wrong CIDR is one of the classic ways to break a
network.

You are done when you can take any address and prefix, such as
`10.0.37.200/26`, and work out its network address, broadcast address, and
usable host count by hand, then confirm the result with Python or `ipcalc`.

Prefer video? [Subnetting Made Simple](https://www.youtube.com/watch?v=ecCuyq-Wprc) covers the same ideas.
