Suppose your API stops reaching PostgreSQL after a Terraform
change, or someone asks whether an unknown IP address connected to
your private subnet last night. You check your FastAPI logs and
find nothing.

Application logs only show traffic that reached your application.
If a cloud firewall dropped the packet first, your app never knew
the packet existed. That is what **network flow logs** capture.

## What a flow log records

A flow log records metadata about IP traffic entering and leaving
your virtual network interfaces or subnets. Each record contains
the connection summary:

- **Source IP and port**
- **Destination IP and port**
- **Protocol** (such as TCP or UDP)
- **Action** (`ACCEPT` or `REJECT` / denied)
- **Packets, bytes, and timestamps**

| Provider | Flow log service |
| --- | --- |
| AWS | VPC Flow Logs |
| Azure | Virtual Network (VNet) Flow Logs |
| Google Cloud | VPC Flow Logs |

On Azure, use **VNet Flow Logs** for any new setup. Microsoft
blocked creating new Network Security Group (NSG) flow logs in
June 2025 and is retiring NSG flow logs completely in September
2027.

## What flow logs do not capture

Flow logs are metadata, not packet captures. They do not store
HTTP paths, headers, SQL queries, or encrypted TLS payloads. That
keeps their storage volume manageable and avoids dumping sensitive
application data into network logs.

## Three practical questions flow logs answer

1. **Why is my app timing out?** Filter flow logs by your database
   IP and port `5432`. If you see `REJECT` records from your API
   subnet, you have a firewall rule problem, not a database bug.
2. **Did an unexpected host reach a private subnet?** Look for
   `ACCEPT` records to port `5432` from any source outside your API
   subnet CIDR.
3. **Is a compromised container exfiltrating data?** Watch for large
   outbound byte counts to unfamiliar public IP addresses.

> [!NOTE]
> Flow logs generate storage and ingestion charges proportional to
> traffic volume. In a lab account, enable them only on the subnet
> or VNet you are investigating, set a short retention period, and
> disable them when you clean up.

Network controls protect the path to your service. Next, we move
into your repository itself to catch security bugs in your Python
code and dependencies before they ever deploy.

## Go deeper

- [AWS VPC Flow Logs](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html)
- [Azure VNet Flow Logs](https://learn.microsoft.com/azure/network-watcher/vnet-flow-logs-overview?tabs=Americas)
- [GCP VPC Flow Logs](https://docs.cloud.google.com/vpc/docs/flow-logs)
