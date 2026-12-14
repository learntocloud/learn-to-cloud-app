In Phase 4, you put PostgreSQL in a private subnet and proved your
laptop could not reach it. Since then, you added Kubernetes, a
Gateway, and a delivery pipeline. Did a temporary public IP or an
open firewall rule stay behind while you were debugging?

Never trust a firewall rule you have not tested recently. A
database exposed on port `5432` to `0.0.0.0/0` gets scanned by
automated bots within minutes. In this lesson, you check your
network the way an attacker would, then confirm the result in
network flow logs.

## Probe from the outside

Run these checks against your current deployment:

1. **Public address.** Confirm the database VM or managed
   PostgreSQL instance has public access disabled and no public IP
   attached.
2. **Firewall rules.** Confirm inbound port `5432` allows only your
   API subnet CIDR (or API security group or private endpoint). Look
   for any `0.0.0.0/0` or `*` source.
3. **Outside test.** From your laptop, try to connect to port
   `5432`. It must time out or fail to resolve.
4. **Inside test.** From your API VM or Kubernetes Pod, connect to
   the database. It must succeed, with `sslmode=require`.

If the outside test connects, look for a leftover `0.0.0.0/0` rule
or a managed database "allow public access" toggle that was turned
on during setup.

## See the blocked traffic in flow logs

A failed connection from your laptop proves the rule works today.
It does not tell you who else tried. Application logs cannot help,
because a packet that the firewall drops never reaches your app.
**Network flow logs** record that traffic.

| Provider | Flow log service |
| --- | --- |
| AWS | VPC Flow Logs |
| Azure | Virtual Network (VNet) Flow Logs |
| Google Cloud | VPC Flow Logs |

On Azure, use VNet Flow Logs. Microsoft blocked new Network
Security Group (NSG) flow logs in June 2025 and retires them in
September 2027.

Each record holds the source and destination IP and port, the
protocol, the action (`ACCEPT` or `REJECT`/denied), and packet and
byte counts. Flow logs are metadata only. They do not store HTTP
paths, SQL queries, or TLS payloads.

1. Turn on flow logs for the subnet or VNet that holds your
   database.
2. Run your outside test again.
3. Wait a few minutes, then filter the flow logs by your database
   IP and port `5432`.

You should find the following:

- **Your probe denied, or no record at all.** With a private
  address and no public IP, the probe may never reach the network.
- **`ACCEPT` records only from your API subnet.** An `ACCEPT` from
  any other source means a rule is too wide.
- **No large outbound byte counts to unfamiliar public IPs.** That
  pattern can mean a compromised container is sending data out.

If your API times out on the database, check for `REJECT` records
from the API subnet. That points to a firewall rule problem, not a
database bug.

> [!NOTE]
> Flow logs add storage and ingestion charges that grow with
> traffic. In a lab account, enable them only on the subnet you
> investigate, set a short retention period, and turn them off when
> you clean up.

Your database is off the public internet, and you can prove it.
Next, we will look at hostile HTTP traffic aimed at your public API
endpoint.

## Go deeper

- [AWS VPC Security Best Practices](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-best-practices.html)
- [Azure Network Security Best Practices](https://learn.microsoft.com/azure/security/fundamentals/network-best-practices)
- [GCP Networking Security Best Practices](https://docs.cloud.google.com/docs/security/infrastructure/design#network-security)
- Flow logs: [AWS VPC Flow Logs](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html), [Azure VNet Flow Logs](https://learn.microsoft.com/azure/network-watcher/vnet-flow-logs-overview?tabs=Americas), [GCP VPC Flow Logs](https://docs.cloud.google.com/vpc/docs/flow-logs)
