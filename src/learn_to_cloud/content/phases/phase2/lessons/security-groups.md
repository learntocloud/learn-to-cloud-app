Every cloud provider puts a firewall in front of your VMs. You write rules
that say which traffic may reach a machine and which traffic may leave it.
When an app "won't connect" in the cloud, a missing or wrong firewall rule is
the first thing I check. In the networking lab, it is often the answer.

## The mental model

A cloud firewall rule answers a few simple questions:

- **Direction.** Inbound (traffic coming to the VM) or outbound (traffic
  leaving it).
- **Source or destination.** Which IP range it applies to, in CIDR form.
- **Protocol and port.** For example, TCP port 443.
- **Action.** Allow or deny. Some providers only have allow.

Two ideas make the rest easy.

**Stateful rules remember connections.** If you allow inbound TCP 443, the
replies to those requests go back out automatically. You do not write a
second rule for the return traffic. Stateless rules do not remember. You must
allow both directions, including the high, random ports that clients use for
replies.

**Least privilege.** Allow only what you need, from only where you need it.
`0.0.0.0/0` means every IPv4 address on the internet. That is right for a
public website on 443. It is wrong for SSH on 22.

> [!WARNING]
> Never open port 22 to `0.0.0.0/0`. Bots scan the whole internet for open
> SSH all day. Restrict SSH to your own public IP with a `/32`.

Find your public IP with `curl https://ifconfig.me`. It can change, so
update the rule when it does.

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
direction is denied. You cannot delete the default rules, but your rules come first.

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

Because cloud security groups are stateful, you do not need an outbound
return rule for established connections; if traffic still drops after
your rule looks right, check for a second layer such as an AWS Network
ACL or a subnet-level Azure NSG. Next, check the host itself with `ss`
and `lsof` to prove a process is actually listening on the port you
opened.
