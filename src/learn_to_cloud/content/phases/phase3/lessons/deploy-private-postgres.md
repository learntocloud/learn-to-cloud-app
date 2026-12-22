Now build the private PostgreSQL tier that your Journal API will use in the
capstone. You will deploy PostgreSQL with no public internet access, create the
`career_journal` database and the `journal_app` role, apply the schema, and
prove that your app VM can connect while your laptop cannot.

Pick one provider and use its section (managed PostgreSQL is shown; if you
prefer self-hosted PostgreSQL on a private VM in your DB subnet, use the same
subnet, firewall rules, and validation checks).

## Azure (PostgreSQL Flexible Server with VNet integration)

Delegate `snet-db` to PostgreSQL Flexible Server and create a private-only
server in `rg-ltc-net`:

```bash
DB_SERVER="pg-ltc-$RANDOM"
DB_ADMIN_PASS="ReplaceWithStrongPass!23"

az postgres flexible-server create \
  --resource-group rg-ltc-net \
  --name "$DB_SERVER" \
  --location eastus \
  --tier Burstable --sku-name Standard_B1ms \
  --version 18 \
  --admin-user pgadmin --admin-password "$DB_ADMIN_PASS" \
  --vnet vnet-ltc --subnet snet-db \
  --private-dns-zone "${DB_SERVER}.private.postgres.database.azure.com" \
  --public-access None
```

Confirm `--public-access` is disabled (`Disabled`) in the server details.

Further reading:
[Azure Network Security Tutorial](https://learn.microsoft.com/azure/virtual-network/tutorial-filter-network-traffic).

## AWS (Amazon RDS in private subnets)

Create a DB subnet group using your two private subnets (`DB_SUBNET_A` and
`DB_SUBNET_B`), then launch a private-only RDS PostgreSQL instance attached to
`DB_SG`:

```bash
REGION=us-east-1
DB_ADMIN_PASS="ReplaceWithStrongPass!23"

aws rds create-db-subnet-group \
  --region "$REGION" \
  --db-subnet-group-name ltc-db-subnets \
  --db-subnet-group-description "Private DB subnets for Journal API" \
  --subnet-ids "$DB_SUBNET_A" "$DB_SUBNET_B"

aws rds create-db-instance \
  --region "$REGION" \
  --db-instance-identifier ltc-journal-db \
  --db-instance-class db.t4g.micro \
  --engine postgres --engine-version 18 \
  --allocated-storage 20 \
  --master-username pgadmin --master-user-password "$DB_ADMIN_PASS" \
  --db-subnet-group-name ltc-db-subnets \
  --vpc-security-group-ids "$DB_SG" \
  --no-publicly-accessible
```

Wait until it is available, then get its private endpoint:

```bash
aws rds wait db-instance-available --region "$REGION" --db-instance-identifier ltc-journal-db
aws rds describe-db-instances --region "$REGION" --db-instance-identifier ltc-journal-db \
  --query 'DBInstances[0].{Endpoint:Endpoint.Address,Public:PubliclyAccessible}' -o table
```

Further reading:
[Amazon VPC with Public and Private Subnets](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-example-private-subnets-nat.html).

## Google Cloud (Cloud SQL with Private IP only)

Reserve a private peering range on `ltc-vpc`, connect Private Services Access,
and create a private-only Cloud SQL PostgreSQL instance:

```bash
gcloud compute addresses create ltc-sql-range \
  --global --purpose=VPC_PEERING --prefix-length=24 --network=ltc-vpc

gcloud services vpc-peerings connect \
  --service=servicenetworking.googleapis.com \
  --ranges=ltc-sql-range --network=ltc-vpc

gcloud sql instances create ltc-journal-db \
  --database-version=POSTGRES_18 \
  --edition=ENTERPRISE \
  --tier=db-f1-micro \
  --region=us-central1 \
  --network=ltc-vpc \
  --no-assign-ip \
  --require-ssl \
  --root-password="ReplaceWithStrongPass!23"
```

Further reading:
[Cloud SQL Private IP](https://docs.cloud.google.com/sql/docs/postgres/private-ip).

## Initialize `career_journal` and prove private-only access

Connect to a VM in your **app subnet** using your identity-aware access method
from the previous lesson, install the `psql` client (`sudo apt update && sudo apt install -y postgresql-client`), and run:

1. **Verify private DNS** (the IP must be a private `10.x.x.x` address):
   ```bash
   dig +short "<DB_HOST>"
   ```
2. **Create the database, schema, and `journal_app` role** as the admin user:
   ```bash
   psql "postgresql://pgadmin@<DB_HOST>:5432/postgres?sslmode=require"
   ```
   Inside `psql`, run the `CREATE DATABASE career_journal`, `CREATE ROLE journal_app`,
   and `GRANT` statements from the previous lesson, then apply the table schema
   from your Journal Starter repository.
3. **Test from the app VM as `journal_app`** (this must succeed):
   ```bash
   psql "postgresql://journal_app@<DB_HOST>:5432/career_journal?sslmode=require" -c "\dt"
   ```
4. **Test from your local laptop** (this must time out or fail to resolve):
   ```bash
   psql "postgresql://journal_app@<DB_HOST>:5432/career_journal?sslmode=require" -c "SELECT 1;"
   ```

> [!WARNING]
> **Keep or delete?** If you are starting the capstone right away, keep this
> private database tier and record its endpoint and settings. If you are taking
> a break for a few days, delete the database now so it does not bill while
> idle, and rebuild it when you start the capstone.

Those two `psql` tests prove the boundary: `journal_app` connects over
TLS from the app subnet, and your laptop cannot reach port `5432` at
all. Save the private endpoint and those test outputs for your capstone
README, then move on to cloud AI platforms and guardrails.
