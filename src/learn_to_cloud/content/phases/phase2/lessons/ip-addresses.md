Every machine on a network needs an address, the same way every house needs
one for mail to arrive. In the cloud, you choose these addresses yourself when
you build a network. If you cannot read them, you cannot plan a network or fix
one. This lesson gives you the mental model the rest of Phase 2 builds on.

## What an IPv4 address really is

An IPv4 address is a 32-bit number. That is all it is. We write it as four
numbers separated by dots, like `192.168.1.20`, because 32 ones and zeros are
hard for humans to read.

Each of the four parts is called an octet, because it holds 8 bits. 8 bits can
count from 0 to 255. So no part of an IPv4 address is ever above 255. If you
see `10.0.300.1`, it is not a valid address.

## Binary to decimal for one octet

You do not need to do binary math all day. You do need it for subnetting, so
learn it once for a single octet. Each of the 8 bits has a fixed value:

```text
Bit value:  128  64  32  16   8   4   2   1
Bits:         1   0   1   0   1   1   0   0
Add the 1s: 128 + 32 + 8 + 4 = 172
```

So the binary octet `10101100` is `172` in decimal. To go the other way, start
at 128 and ask "does it fit?" For 200: 128 fits (72 left), 64 fits (8 left),
32 and 16 do not, 8 fits (0 left). That gives `11001000`.

Two values are worth memorizing: `00000000` is 0, and `11111111` is 255.

## Public, private, and special addresses

A public address is unique on the whole internet. A private address is only
meaningful inside one network. Millions of home networks and cloud networks
reuse the same private ranges, and that is fine, because those addresses never
appear on the public internet.

| Range | CIDR | Addresses | Where you see it |
| --- | --- | --- | --- |
| `10.0.0.0` – `10.255.255.255` | `10.0.0.0/8` | 16,777,216 | Cloud networks, companies |
| `172.16.0.0` – `172.31.255.255` | `172.16.0.0/12` | 1,048,576 | Docker, WSL, some clouds |
| `192.168.0.0` – `192.168.255.255` | `192.168.0.0/16` | 65,536 | Home routers |

You will learn what `/8` means in the next lesson. For now, just know these
three ranges on sight.

A few other addresses are special:

- **`127.0.0.1`** is loopback. It always means "this machine." Traffic to it
  never leaves your computer. The whole `127.0.0.0/8` block works this way.
- **`169.254.0.0/16`** is link-local. A machine gives itself one of these when
  it cannot get a real address. If you see one on a server, something is wrong
  with its network setup.
- **`169.254.169.254`** is the exception you will meet on purpose. AWS, Azure,
  and Google Cloud all serve VM metadata at this address. A VM can ask it for
  its own details without ever leaving the host.

## IPv6 in brief

IPv6 exists because IPv4 ran out of addresses. An IPv6 address is 128 bits,
written as eight groups of four hex digits, separated by colons:

```text
2001:0db8:0000:0000:0000:0000:0000:0001
2001:db8::1
```

Both lines are the same address. You can drop leading zeros in each group.
You can also replace one run of all-zero groups with `::`. Use `::` only once
per address, or the length becomes ambiguous.

A few patterns to recognize:

- **`/64`** is the standard size for one IPv6 subnet. The first 64 bits name
  the network. The last 64 bits name the host. Clouds hand out `/64` subnets.
- **`fe80::`** starts a link-local address. Every IPv6 interface has one. It
  only works on the local link, like `169.254.x.x` in IPv4.
- **`::1`** is loopback, the IPv6 `127.0.0.1`.

A dual-stack machine has both an IPv4 and an IPv6 address. A dual-stack name
has both an `A` and an `AAAA` DNS record. Most cloud networks you build still
start with IPv4, so this phase focuses on it.

## See your own addresses

```bash
ip -4 addr
```

`ip -4 addr` lists every network interface and its IPv4 address. Look for two
entries. `lo` has `127.0.0.1`. Your main interface, often `eth0` or `wlan0`,
has something like `inet 172.20.157.25/20`. On macOS, use `ifconfig` instead.

Now check IPv6:

```bash
ip -6 addr
```

`lo` has `::1`. Your main interface probably has an `inet6 fe80::...` line
with `scope link`. If you also see an `inet6` line with `scope global`, your
machine is dual-stack and can reach the internet over IPv6.

Now ask a server on the internet which address it sees:

```bash
curl -s https://ifconfig.me
echo
```

`echo` just adds a newline after the result. The two addresses do not match.
Your machine has a private address, but the internet sees a public one. That
is not a bug. Your router translates between them, and you will learn how in
the NAT lesson.

Check which range your private address falls in. On WSL, you will usually see
a `172.` address. On a home network, you will usually see `192.168.`.

Before moving on, convert one octet of your own IP address to binary by
hand. Notice the `/20` or `/24` after your address in `ip -4 addr`. Next,
you will see how that slash number cuts a network into subnets.

Prefer video? [IP Addresses Explained](https://www.youtube.com/watch?v=LIzTo6e4FgY) covers the same ideas.
