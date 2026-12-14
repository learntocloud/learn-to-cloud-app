Reading about least privilege is easy. Proving it works means testing both
sides: the allowed action succeeds, and the forbidden action fails with an
access-denied error.

In this lab you will create a storage bucket or container, upload a test file
as your admin identity, create a restricted read-only identity for that storage
only, prove it can read and cannot write or delete, and clean everything up.

Pick one provider and use its section. You can ignore the other two.

## What you are proving

1. **Read succeeds:** the restricted identity can list and download `hello.txt`.
2. **Write fails:** uploading a new file is denied.
3. **Delete fails:** deleting `hello.txt` is denied.

## Azure

Create a resource group, a storage account (names must be globally unique and
lowercase), a container, and a test file:

```bash
STORAGE="stltcphase4$RANDOM"
az group create --name rg-ltc-iam-practice --location eastus

az storage account create \
  --name "$STORAGE" \
  --resource-group rg-ltc-iam-practice \
  --location eastus \
  --sku Standard_LRS

az storage container create \
  --name practice \
  --account-name "$STORAGE" \
  --auth-mode login

echo "hello least privilege" > hello.txt
```

Grant yourself **Storage Blob Data Contributor** on that storage account if
your subscription role does not include data-plane blob access, then upload
`hello.txt`:

```bash
SCOPE=$(az storage account show --name "$STORAGE" --resource-group rg-ltc-iam-practice --query id -o tsv)
MY_ID=$(az ad signed-in-user show --query id -o tsv)

az role assignment create \
  --assignee "$MY_ID" \
  --role "Storage Blob Data Contributor" \
  --scope "$SCOPE"

# Wait ~30 seconds for RBAC propagation, then upload:
az storage blob upload \
  --account-name "$STORAGE" \
  --container-name practice \
  --name hello.txt \
  --file hello.txt \
  --auth-mode login
```

Now create a service principal with **only** `Storage Blob Data Reader` scoped
to that storage account:

```bash
SP=$(az ad sp create-for-rbac \
  --name sp-ltc-blob-reader \
  --role "Storage Blob Data Reader" \
  --scopes "$SCOPE")
```

Note the `appId`, `password`, and `tenant` from the JSON output. Sign in as that
service principal in a separate shell or with a temporary config directory so
you do not overwrite your main login:

```bash
export AZURE_CONFIG_DIR=/tmp/az-reader
az login --service-principal -u "<appId>" -p "<password>" --tenant "<tenant>" --allow-no-subscriptions

# 1. Read should succeed:
az storage blob download \
  --account-name "$STORAGE" \
  --container-name practice \
  --name hello.txt \
  --file /tmp/downloaded.txt \
  --auth-mode login
cat /tmp/downloaded.txt

# 2. Upload should fail with AuthorizationPermissionMismatch:
az storage blob upload \
  --account-name "$STORAGE" \
  --container-name practice \
  --name blocked.txt \
  --file hello.txt \
  --auth-mode login

# 3. Delete should fail with AuthorizationPermissionMismatch:
az storage blob delete \
  --account-name "$STORAGE" \
  --container-name practice \
  --name hello.txt \
  --auth-mode login
```

Clean up the temporary login, service principal, and resource group:

```bash
unset AZURE_CONFIG_DIR
rm -rf /tmp/az-reader /tmp/downloaded.txt hello.txt
az ad sp delete --id "<appId>"
az group delete --name rg-ltc-iam-practice --yes --no-wait
```

## AWS

Create a bucket and upload a test file:

```bash
BUCKET="ltc-iam-practice-$RANDOM"
REGION=us-east-1
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
CALLER_ARN=$(aws sts get-caller-identity --query Arn --output text)

aws s3 mb "s3://$BUCKET" --region "$REGION"
echo "hello least privilege" > hello.txt
aws s3 cp hello.txt "s3://$BUCKET/hello.txt"
```

Create an IAM role that your current identity can assume, with an inline policy
allowing only `s3:ListBucket` and `s3:GetObject` on that one bucket:

```bash
cat > trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"AWS": "$CALLER_ARN"},
    "Action": "sts:AssumeRole"
  }]
}
EOF

cat > readonly.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::$BUCKET"},
    {"Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::$BUCKET/*"}
  ]
}
EOF

aws iam create-role --role-name ltc-s3-readonly --assume-role-policy-document file://trust.json
aws iam put-role-policy --role-name ltc-s3-readonly --policy-name read-one-bucket --policy-document file://readonly.json
```

Assume the role and test read, write, and delete (wait ~10 seconds if AWS says
the role cannot be assumed yet):

```bash
CREDS=$(aws sts assume-role \
  --role-arn "arn:aws:iam::$ACCOUNT_ID:role/ltc-s3-readonly" \
  --role-session-name ltc-test \
  --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]' \
  --output text)

read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN <<< "$CREDS"
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN

# 1. Read should succeed:
aws s3 ls "s3://$BUCKET"
aws s3 cp "s3://$BUCKET/hello.txt" /tmp/downloaded.txt && cat /tmp/downloaded.txt

# 2. Upload should fail with AccessDenied:
aws s3 cp hello.txt "s3://$BUCKET/blocked.txt"

# 3. Delete should fail with AccessDenied:
aws s3 rm "s3://$BUCKET/hello.txt"
```

Clear the temporary credentials and delete the bucket and role:

```bash
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
aws s3 rb "s3://$BUCKET" --force
aws iam delete-role-policy --role-name ltc-s3-readonly --policy-name read-one-bucket
aws iam delete-role --role-name ltc-s3-readonly
rm -f trust.json readonly.json hello.txt /tmp/downloaded.txt
```

## Google Cloud

Create a bucket, upload a file, and create a read-only service account:

```bash
PROJECT_ID=$(gcloud config get-value project)
BUCKET="ltc-iam-practice-$RANDOM"
SA_NAME="ltc-gcs-reader"
SA_EMAIL="$SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"

gcloud storage buckets create "gs://$BUCKET" --location=us-central1
echo "hello least privilege" > hello.txt
gcloud storage cp hello.txt "gs://$BUCKET/hello.txt"

gcloud iam service-accounts create "$SA_NAME" --display-name="LTC Read-Only Practice"

gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/storage.objectViewer"
```

Impersonate the service account (no key file needed!) and test read, write, and
delete. Your own account needs the **Service Account Token Creator** role to
impersonate it.

```bash
# 1. Read should succeed:
gcloud storage ls "gs://$BUCKET" --impersonate-service-account="$SA_EMAIL"
gcloud storage cat "gs://$BUCKET/hello.txt" --impersonate-service-account="$SA_EMAIL"

# 2. Upload should fail with 403 / PERMISSION_DENIED:
gcloud storage cp hello.txt "gs://$BUCKET/blocked.txt" --impersonate-service-account="$SA_EMAIL"

# 3. Delete should fail with 403 / PERMISSION_DENIED:
gcloud storage rm "gs://$BUCKET/hello.txt" --impersonate-service-account="$SA_EMAIL"
```

Clean up the bucket and service account:

```bash
gcloud storage rm --recursive "gs://$BUCKET"
gcloud iam service-accounts delete "$SA_EMAIL" --quiet
rm -f hello.txt
```

Seeing the read succeed and both write and delete fail with an explicit
access-denied error is what proves least privilege is enforced, not just
assumed. Once you have deleted both the practice bucket and the test
identity, move on to cloud virtual networks, where you will isolate your
application tier from your database tier.
