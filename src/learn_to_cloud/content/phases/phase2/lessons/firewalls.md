A firewall decides which packets get through and which do not. In the cloud,
most "it works on my machine but not on the server" problems end at a
firewall rule. Half the networking lab is reading rules and finding the one
that is wrong.

## Packet filtering

A firewall looks at each packet and checks a few fields from its headers:

- **Source IP.** Where it came from.
- **Destination IP.** Where it is going.
- **Destination port.** Which service it wants, such as 22 or 443.
- **Protocol.** TCP, UDP, or ICMP.
- **Direction.** Inbound or outbound.

A rule matches on some of those fields and says *allow* or *deny*. For
example: allow inbound TCP to port 443 from anywhere. Allow inbound TCP to
port 22 only from `198.51.100.7`. The firewall does not read your data. It
only reads the labels on the envelope.

## Rule order and default deny

Most firewalls check rules from top to bottom and stop at the first match.
Order matters. A broad deny above a narrow allow wins every time.

```text
Priority  Action  Protocol  Port  Source
100       Allow   TCP       443   Any
200       Allow   TCP       22    198.51.100.7
300       Deny    Any       Any   Any
```

A packet to port 22 from another IP skips rule 100 and rule 200, then hits
300. Denied. If no rule matches at all, the firewall falls back to its
default policy. For inbound traffic, that default should be deny. You open
only what you need. Everything else stays closed without you listing it.

## Stateful vs stateless

Here is the part that confuses people. A connection has traffic in both
directions. A client asks, and the server answers.

Say a client at `198.51.100.7` opens a connection to your web server at
`10.0.0.4`:

```text
Request:  198.51.100.7:51514  ->  10.0.0.4:443    (inbound)
Reply:    10.0.0.4:443        ->  198.51.100.7:51514  (outbound)
```

A **stateful** firewall remembers connections. Your inbound rule for 443
allowed the request, so it records the connection. When the reply goes out,
it matches that record and passes. You write one rule.

A **stateless** firewall remembers nothing. It judges every packet alone.
The reply needs its own outbound rule: allow TCP from port 443 to ports
1024–65535. Those are the ephemeral ports from the last lesson. Forget that
rule, and the handshake never finishes. The client sees a timeout.

Most firewalls you touch are stateful. Azure network security groups and
AWS security groups are stateful. AWS network ACLs are stateless. When
replies vanish but requests arrive, suspect a stateless layer.

## Where firewalls live

| Type | Where it runs | Examples |
| --- | --- | --- |
| Host | On the machine itself | `ufw`, `iptables`, `nftables`, Windows Defender Firewall |
| Network | A device or VM in the path | A hardware firewall, a firewall appliance |
| Cloud | In the provider's network, around your resources | Security groups, NSGs, network ACLs |

A packet often passes more than one. Traffic to a cloud VM can cross a
network ACL, then a security group, then `ufw` on the VM. Any one of them can
drop it. When you troubleshoot, check every layer.

## Look at ufw

`ufw` is the friendly front end for the Linux host firewall on Ubuntu. Start
by just looking:

```bash
sudo ufw status verbose
```

On a fresh machine, you will probably see `Status: inactive`. If it is
active, you see the default policies, such as `deny (incoming)` and
`allow (outgoing)`, and a list of rules like `22/tcp ALLOW IN Anywhere`. Read
each rule as port, action, direction, and source.

> [!WARNING]
> Enabling `ufw` turns on default deny for inbound traffic. On a remote VM,
> that can cut off your own SSH session, and you lose access. Under WSL,
> `ufw` may not work and can break networking. If you try it, use a local
> Ubuntu VM, and always run `sudo ufw allow OpenSSH` before
> `sudo ufw enable`.

If you do try it on a safe machine, this is the order:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 8000/tcp
sudo ufw enable
sudo ufw status numbered
```

`OpenSSH` is an app profile for port 22. If `ufw` says the profile is not
found, use `sudo ufw allow 22/tcp` instead. `status numbered` shows each rule
with a number. Undo everything with `sudo ufw disable` and `sudo ufw reset`.

The next time a rule looks right and traffic still drops, test three
questions in order: did a higher-priority deny rule match first, did
default deny catch it, or is a stateless layer missing return rules for
ephemeral ports? Next, look at load balancers, which sit in front of
your servers and have their own health checks and rules.

Prefer video? [How Firewalls Work](https://www.youtube.com/watch?v=kDEX1HXybrU) covers the same ideas.
