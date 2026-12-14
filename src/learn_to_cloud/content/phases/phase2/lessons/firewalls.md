A firewall decides which packets get through and which do not. In the cloud,
most "it works on my machine but not on the server" problems end at a
firewall rule. Half the networking lab is reading rules and finding the one
that is wrong.

## Packet filtering

A firewall looks at each packet and checks a few fields from its headers:

- **Source IP.** Where it came from, often written as a CIDR range.
- **Destination IP.** Where it is going.
- **Destination port.** Which service it wants, such as 22 or 443.
- **Protocol.** TCP, UDP, or ICMP.
- **Direction.** Inbound or outbound.

A rule matches on some of those fields and says *allow* or *deny*. For
example: allow inbound TCP to port 443 from anywhere. Allow inbound TCP to
port 22 only from `198.51.100.7`. The firewall does not read your data. It
only reads the labels on the envelope.

## Rule order and default deny

Most firewalls check rules in priority order and stop at the first match.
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

**Least privilege** follows from this. Allow only what you need, from only
where you need it. `0.0.0.0/0` means every IPv4 address on the internet. That
is right for a public website on 443. It is wrong for SSH on 22.

> [!WARNING]
> Never open port 22 to `0.0.0.0/0`. Bots scan the whole internet for open
> SSH all day. Restrict SSH to your own public IP with a `/32`.

Find your public IP with `curl https://ifconfig.me`. It can change, so
update the rule when it does.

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
The reply needs its own outbound rule: allow TCP from port 443 to the
ephemeral port range, such as 1024–65535. Forget that rule, and the
handshake never finishes. The client sees a timeout.

Most firewalls you touch are stateful. When requests arrive but replies
vanish, suspect a stateless layer.

## Where firewalls live

| Type | Where it runs | Examples |
| --- | --- | --- |
| Host | On the machine itself | `ufw`, `iptables`, `nftables`, Windows Defender Firewall |
| Network | A device or VM in the path | A hardware firewall, a firewall appliance |
| Cloud | In the provider's network, around your resources | Security groups, NSGs, network ACLs, VPC firewall rules |

A packet often passes more than one. Traffic to a cloud VM can cross a
network ACL, then a security group, then `ufw` on the VM. Any one of them can
drop it. When you troubleshoot, check every layer.

## AWS: security groups and network ACLs

AWS has two layers.

A **security group** attaches to an instance, or more exactly its network
interface. It is stateful and allow-only. There is no deny rule. Anything you
do not allow is blocked. A new security group you create has no inbound
rules and allows all outbound traffic.

Every VPC also has a security group named `default`. It allows inbound
traffic only from resources in that same group, and all outbound traffic.
AWS recommends you create your own groups instead of using it.

A **network ACL** attaches to a subnet. It is stateless and has both allow
and deny rules. Rules have numbers and are checked from lowest to highest.
The first match wins. You must allow return traffic yourself. Most
people leave the default network ACL alone and work in security groups.

Read more in the
[AWS default security group docs](https://docs.aws.amazon.com/vpc/latest/userguide/default-security-group.html).

## Azure: network security groups

Azure uses a **network security group (NSG)**. It is stateful and has both
allow and deny rules. Each rule has a priority number from 100 to 4096. Azure
checks lower numbers first and stops at the first match.

Every NSG also has default rules at priorities 65000 and above. In short:
traffic inside the virtual network is allowed, the Azure load balancer is
allowed in, outbound internet is allowed, and all other traffic in either
direction is denied. You cannot delete the default rules, but your rules come
first.

You attach an NSG to a subnet, to a network interface (NIC), or to both. If
both have one, traffic must pass both. That is a classic cause of confusion:
you open a port on one NSG and forget the other.

Read more in the
[Azure NSG overview](https://learn.microsoft.com/azure/virtual-network/network-security-groups-overview).

## Google Cloud: VPC firewall rules

Google Cloud defines **VPC firewall rules** on the network, not on the VM.
They are stateful and can allow or deny. Each rule has a priority from 0 to
65535, and the default is 1000. Lower numbers win.

You pick which VMs a rule applies to with a target: all instances in the
network, instances with a **network tag** such as `web`, or instances that
run as a given **service account**.

Every network has two implied rules at the lowest priority. One allows all
outbound traffic. The other denies all inbound traffic. The `default` network
also comes with pre-made rules. One of them allows SSH from anywhere, so
review it before you use that network for anything real.

Read more in the
[Google Cloud VPC firewall rules overview](https://docs.cloud.google.com/firewall/docs/firewalls).

## Example: a web server

Here is one rule set that works on any provider. The web server must be
reachable on 443 from anywhere. SSH must only work from your IP. This example
uses `198.51.100.23` as your public IP.

| Direction | Protocol | Port | Source | Action | Why |
| --- | --- | --- | --- | --- | --- |
| Inbound | TCP | 443 | `0.0.0.0/0` | Allow | Public HTTPS. |
| Inbound | TCP | 22 | `198.51.100.23/32` | Allow | SSH from you only. |
| Inbound | Any | Any | Any | Deny | Everything else. |
| Outbound | Any | Any | `0.0.0.0/0` | Allow | Updates and API calls. |

On AWS, you only write the two allow rules. The final deny is built in. On
Azure, give your rules priorities like 100 and 110. On Google Cloud, the
implied rules already cover the last two rows.

## Look at the host firewall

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

When a rule looks right and traffic still drops, ask three questions in
order. Did a higher-priority deny match first? Did default deny catch it? Is
a second layer, such as a network ACL, a subnet NSG, or a stateless rule
without return traffic, blocking it? Next, look at load balancers, which sit
in front of your servers and have their own health checks and rules.

Prefer video? [How Firewalls Work](https://www.youtube.com/watch?v=kDEX1HXybrU) covers the same ideas.
