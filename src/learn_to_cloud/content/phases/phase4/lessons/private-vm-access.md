You built a network with no public SSH port. Now prove you can still administer
a Linux VM inside it, and prove that your firewall rules allow the traffic you
want and block the traffic you do not.

Pick one provider and use its section. You can ignore the other two.

## What you will prove

1. **Identity-aware access works:** you open a shell on the VM without opening
   port `22` to `0.0.0.0/0`.
2. **Audit trail exists:** you find the IAM permission that authorized the
   session and the log entry recording it.
3. **Paths match your design:**
   - HTTPS (`443`) to the app VM is allowed.
   - SSH (`22`) from the public internet is denied.
   - PostgreSQL (`5432`) from the public internet is denied, and allowed only
     from the app tier.

## Azure (Azure Bastion + Network Watcher)

> [!WARNING]
> Azure Bastion bills by the hour (even the Developer SKU is free only when
> available in your region; Standard/Basic SKUs bill hourly). Delete Bastion as
> soon as you finish this lesson.

1. Launch a small VM in `snet-app` with **no public IP**:
   ```bash
   az vm create \
     --resource-group rg-ltc-net \
     --name vm-ltc-app \
     --vnet-name vnet-ltc --subnet snet-app \
     --nsg "" --public-ip-address "" \
     --image Ubuntu2404 --size Standard_B1s \
     --admin-username azureuser --generate-ssh-keys
   ```
2. Connect using [Azure Bastion](https://learn.microsoft.com/azure/bastion/bastion-connect-vm-ssh-linux)
   (use the **Bastion Developer** SKU if offered in your region, or create a
   `AzureBastionSubnet` with a Basic Bastion and delete it right after).
3. In the Azure Portal, open **Activity log** on `rg-ltc-net` to locate the
   session/Bastion audit event, and note that Bastion requires Reader access on
   the VM, its NIC, and the Bastion resource.
4. Run **Network Watcher > IP flow verify** on `vm-ltc-app`:
   - Inbound TCP `443` from `1.1.1.1` → should report **Allowed** (`allow-https`).
   - Inbound TCP `22` from `1.1.1.1` → should report **Denied** (`DenyAllInBound`).

Save screenshots or CLI output of both results.

## AWS (Systems Manager Session Manager + Reachability Analyzer)

Session Manager is free for standard EC2 instances and needs zero inbound ports
and zero SSH keys.

1. Create an IAM role for EC2 with `AmazonSSMManagedInstanceCore` attached and
   wrap it in an instance profile (`ltc-ssm-profile`).
2. Launch a `t3.micro` in `APP_SUBNET` with `APP_SG`, `--associate-public-ip-address`
   (so the SSM agent can reach AWS endpoints over HTTPS without a NAT gateway),
   and `--iam-instance-profile Name=ltc-ssm-profile`.
3. Open a shell without SSH (requires the AWS Session Manager plugin, or use
   **EC2 Console > Connect > Session Manager**):
   ```bash
   aws ssm start-session --region us-east-1 --target "$INSTANCE_ID"
   ```
   Inside the session, run `whoami` and `hostname`, then `exit`.
4. Open **CloudTrail > Event history** and look for the `StartSession` event.
   Note the `ssm:StartSession` IAM permission that authorized it.
5. Open **VPC > Reachability Analyzer** and run two paths from your Internet
   Gateway (`IGW_ID`) to `INSTANCE_ID`:
   - TCP port `443` → **Reachable**
   - TCP port `22` → **Not reachable** (blocked by `ltc-app-sg`)

Further reading:
[Connect through AWS Systems Manager Session Manager](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-with-systems-manager-session-manager.html).

## Google Cloud (IAP TCP Forwarding + Connectivity Tests)

Google Cloud's Identity-Aware Proxy (IAP) tunnels SSH over HTTPS using IAM
(`roles/iap.tunnelResourceAccessor`), with no public IP required on the VM.

1. Add one firewall rule allowing SSH **only** from Google's IAP IP range
   (`35.235.240.0/20`), not `0.0.0.0/0`:
   ```bash
   gcloud compute firewall-rules create ltc-allow-iap-ssh \
     --network=ltc-vpc --direction=INGRESS --action=ALLOW \
     --rules=tcp:22 --source-ranges=35.235.240.0/20 --target-tags=ltc-app
   ```
2. Launch a VM in `ltc-app` with **no external IP** (`--no-address`):
   ```bash
   gcloud compute instances create vm-ltc-app \
     --zone=us-central1-a --machine-type=e2-micro \
     --subnet=ltc-app --no-address --tags=ltc-app \
     --image-family=ubuntu-2404-lts-amd64 --image-project=ubuntu-os-cloud
   ```
3. Connect through IAP:
   ```bash
   gcloud compute ssh vm-ltc-app --zone=us-central1-a --tunnel-through-iap
   ```
   Run `whoami` and `hostname`, then `exit`.
4. Open **Logging > Logs Explorer** and search for `iap` or `tunnel` audit
   events.
5. Enable the Network Management API if needed and run **Network Intelligence
   Center > Connectivity Tests** (or `gcloud network-management connectivity-tests create`)
   to verify that `443` is allowed by `ltc-allow-https` while `22` from a
   public IP like `1.1.1.1` is dropped.

Further reading:
[Connect through IAP TCP forwarding](https://docs.cloud.google.com/iap/docs/using-tcp-forwarding).

## Clean up (or keep only the free network)

Delete the test VM and any billable access resource (like Azure Bastion) right
now. If you are not starting the database lessons today, delete the VNet/VPC
and resource group too and confirm in the console that no billable resources
remain.

Hold on to the audit event and diagnostic proof showing `443` allowed
and public `22` blocked; they double as deployment evidence for your
capstone README. Next, decide how you will run PostgreSQL in your
private database tier.
