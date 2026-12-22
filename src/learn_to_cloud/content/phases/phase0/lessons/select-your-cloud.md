Before a terminal can manage your cloud account, you need two things: a
provider to rent from and an account with that provider. This lesson
walks through both decisions, then installs the CLI for your provider
and signs you in. Every cloud command you run from here on depends on
getting this step right.

> [!NOTE]
> On Windows, install the CLI inside Ubuntu on WSL, and follow the Linux
> steps in the install guide. That keeps it next to Git and Terraform.

## Choose one provider

Amazon Web Services (AWS), Microsoft Azure, and Google Cloud Platform
(GCP) are the three largest providers. Their product names and consoles
differ, but each one offers virtual machines, managed databases, virtual
networks, and access controls. Learning those underlying ideas lets you
switch platforms later in your career.

Pick one provider for the entire curriculum. Search local job listings
for roles like helpdesk, system administrator, cloud engineer, and
DevOps. Count which provider appears most often. Your own interests and
learning resources matter too.

Stick with that choice through the rest of the curriculum. Switching
mid-way forces you to relearn console menus instead of learning cloud
concepts.

## Create your account

Sign up with the provider you chose:

- [Create an Azure account](https://portal.azure.com)
- [Create an AWS account](https://console.aws.amazon.com)
- [Create a Google Cloud account](https://console.cloud.google.com)

> [!WARNING]
> Read the provider's current signup and pricing terms before you create
> an account. Signup usually requires a payment card, and resources can
> incur charges even on an account with free credits. Set a budget or
> billing alert as soon as your account is active, and delete resources
> you stop using. A billing alert notifies you; it does not stop
> charges.

## What credentials are

A credential proves who you are to the provider. Once the provider knows who
you are, it checks what you are allowed to do. Those are two separate
questions: identity and permission.

Most CLIs open a browser so you can sign in. The CLI then saves a token in your
home directory, so you do not have to sign in for every command.

| Provider | Where the CLI keeps credentials |
| --- | --- |
| Azure | `~/.azure/` |
| AWS | `~/.aws/config`, `~/.aws/credentials`, `~/.aws/sso/cache/` |
| Google Cloud | `~/.config/gcloud/` |

Anyone who can read these files can act as you. Treat them like passwords.

Least privilege means an identity gets only the permissions its task needs.
It matters more than it sounds. Many cloud security problems start with an
identity that could do far more than it needed to. For daily practice, do not use
the root account or a global administrator role.

## Azure

Follow the
[Azure CLI install guide](https://learn.microsoft.com/cli/azure/install-azure-cli).
Then open a new terminal and confirm it works:

```bash
az --version
```

Sign in:

```bash
az login
```

The CLI opens a browser for you to sign in. In WSL, a browser does not always
open. If that happens, run `az login --use-device-code` and follow the printed
steps. After sign-in, the CLI may ask you to pick a subscription.

```bash
az account show
az account list --output table
az account set --subscription "SUBSCRIPTION-NAME-OR-ID"
az account show --output table
```

`az account show` prints the active subscription and the signed-in user.
`az account set` changes which subscription later commands use. Replace the
example value with a name or ID from the list. Check this before you create
anything. Building in the wrong subscription is an easy mistake to make.

## AWS

Follow the
[AWS CLI install guide](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html).
Then open a new terminal and confirm it works:

```bash
aws --version
```

To sign in, use IAM Identity Center if you can. It gives you short-lived
credentials that expire on their own. You or your account administrator must
enable it first and give you a start URL and a permission set.

```bash
aws configure sso
```

The command asks for a session name, your start URL, and your Region. It opens
a browser for you to approve access. Then you pick an account and a role, and
name the profile, for example `practice`. Now check who the CLI acts as:

```bash
aws sts get-caller-identity --profile practice
```

The output shows the account number and the ARN of the role you assumed. When
the session expires, run `aws sso login --profile practice`. To skip the
`--profile` flag in your current shell, run `export AWS_PROFILE=practice`.

You will also see `aws configure` with an access key ID and secret access key.
It works, but those keys never expire until someone deletes them. A leaked key
stays useful to an attacker until you notice. If you must use one, create it
for an IAM user with limited permissions, never for the root user, and rotate it.

## Google Cloud

Follow the
[gcloud CLI install guide](https://docs.cloud.google.com/sdk/docs/install-sdk).
Then open a new terminal and confirm it works:

```bash
gcloud --version
```

Sign in and pick a project:

```bash
gcloud auth login
gcloud projects list
gcloud config set project PROJECT-ID
gcloud config list
```

`gcloud auth login` opens a browser for you to sign in. If no browser opens,
add `--no-launch-browser`. `gcloud config set project` picks the project that
later commands use. Replace `PROJECT-ID` with an ID from the list.
`gcloud config list` shows the active account and project.

> [!NOTE]
> `gcloud auth application-default login` creates a separate set of
> credentials for code and tools such as Terraform. The `gcloud` CLI does not
> use them. You can skip it for now and run it when a tool asks for it.

## Keep credentials out of Git

> [!WARNING]
> Never commit `~/.aws`, `~/.azure`, `~/.config/gcloud`, or any file copied
> from them. Never paste keys or tokens into code, chat, or issues. If a
> credential leaks, revoke it in the provider console right away.

Run your provider's identity check one more time (`az account show`,
`aws sts get-caller-identity`, or `gcloud config list`). Confirm that
both the user and the target account, subscription, or project match
what you expect. Checking that output takes two seconds and prevents
creating resources in the wrong place.

You can now talk to your cloud account from the terminal. Next, look at
why teams describe cloud resources in files instead of running CLI
commands by hand.
