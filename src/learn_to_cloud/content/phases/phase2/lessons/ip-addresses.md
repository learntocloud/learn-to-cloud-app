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

> [!NOTE]
> IPv6 addresses are 128 bits, written in hex like `2001:db8::1`. IPv6 exists
> because IPv4 ran out of addresses. Clouds support it, but most cloud
> networks you build will still start with IPv4. Focus on IPv4 for now.

## See your own addresses

```bash
ip -4 addr
```

`ip -4 addr` lists every network interface and its IPv4 address. Look for two
entries. `lo` has `127.0.0.1`. Your main interface, often `eth0` or `wlan0`,
has something like `inet 172.20.157.25/20`. On macOS, use `ifconfig` instead.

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

Before moving on, pick one octet from your own IP address, convert it to
binary by hand, and verify you can name the three private ranges on
sight. Notice the `/20` or `/24` after your address in `ip -4 addr`:
next, you will see how that slash number cuts a network into subnets.

Prefer video? [IP Addresses Explained](https://www.youtube.com/watch?v=LIzTo6e4FgY) covers the same ideas.
