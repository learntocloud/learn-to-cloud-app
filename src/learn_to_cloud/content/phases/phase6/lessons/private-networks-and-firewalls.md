In Phase 4, you placed PostgreSQL in a private subnet. Did a
temporary public IP or an open firewall rule stay behind while you
were debugging?

Never trust a firewall rule you have not tested from both sides. A
database exposed on port `5432` to `0.0.0.0/0` gets scanned by
automated bots within minutes of going live.

## What private isolation requires

Good network isolation uses two layers so a single mistake does
not expose your data:

1. **No public address.** The database lives in a private subnet
   (or behind a private endpoint) with no public IP attached.
2. **Narrow inbound rules.** The database firewall accepts TCP
   port `5432` only from the API subnet's CIDR range (or the API's
   security group), not from the entire internet or every subnet in
   your virtual network.
3. **Encrypted connections in transit.** Even inside a private
   network, require TLS (`sslmode=require` in PostgreSQL) so
   credentials and query results are not sent in plaintext between
   hosts.

## Practice two-sided isolation with Docker

You can practice the exact same mental model locally before
checking your cloud account. Docker's `--internal` flag creates a
network with no route to the outside world.

Create the private network and start a small TCP listener on port
`5432` with no published host ports:

```bash
docker network create --internal lab-private
docker run -d --name lab-db --network lab-private python:3.14-slim \
  python -c "import socket; s=socket.socket(); s.bind(('0.0.0.0', 5432)); s.listen(); c, _ = s.accept(); c.sendall(b'db-ready\n'); c.close()"
```

First, check that nothing is published to your host:

```bash
docker port lab-db
```

Empty output means no port on your machine forwards to `lab-db`.

Second, try to connect from outside the private network (using
Docker's default bridge network):

```bash
docker run --rm python:3.14-slim \
  python -c "import socket; socket.create_connection(('lab-db', 5432), timeout=3)"
```

That connection fails. The outside container cannot even resolve
or reach `lab-db`.

Third, connect from a container attached to `lab-private`:

```bash
docker run --rm --network lab-private python:3.14-slim \
  python -c "import socket; s=socket.create_connection(('lab-db', 5432), timeout=3); print(s.recv(64).decode().strip())"
```

```output
db-ready
```

Clean up the practice container and network:

```bash
docker rm -f lab-db
docker network rm lab-private
```

## Run the same check in your cloud account

When you harden your Journal API later in this phase, verify all
four items in your cloud provider:

- **Public IP:** Confirm the database VM or managed PostgreSQL
  instance has public access disabled and no public IP attached.
- **Firewall rules:** Confirm inbound port `5432` allows only your
  API subnet CIDR (or API security group / private endpoint).
- **Outside test:** Attempt a connection to port `5432` from your
  local machine. It must time out or fail to resolve.
- **Inside test:** Connect from your API VM or Kubernetes Pod. It
  must succeed.

If your outside test connects, check for a leftover `0.0.0.0/0`
rule or a managed database "allow public access" toggle that was
turned on during initial setup.

Your database is off the public internet, and your API enforces
HTTPS. What about hostile HTTP traffic aimed directly at your
public API endpoint? We will look at Web Application Firewalls and
DDoS protection next.

## Go deeper

- [AWS VPC Security Best Practices](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-best-practices.html)
- [Azure Network Security Best Practices](https://learn.microsoft.com/azure/security/fundamentals/network-best-practices)
- [GCP Networking Security Best Practices](https://docs.cloud.google.com/docs/security/infrastructure/design#network-security)
