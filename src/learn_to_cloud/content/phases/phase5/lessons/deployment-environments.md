When you pushed the parcel image to your cloud registry, you signed
in with your cloud CLI. That works well when you are sitting at
your computer. Who signs in when a merge starts the workflow?

You could give GitHub a copy of your own cloud credentials. But now
a job that needs to push one image can do everything you can do
in that account.

## Give the job its own identity

In Phase 4, you gave a VM a workload identity. A GitHub Actions job
can also use a short-lived identity. The protocol is **OpenID Connect
(OIDC)**.

1. The job requests an identity token from GitHub.
2. Your cloud provider checks who issued the token and which repository
   and branch or environment the job came from.
3. If those details match your trust rules, the provider gives the job
   temporary access.

In the workflow, `id-token: write` lets the job request a token. It
does not give the job permission to change your cloud resources.
The cloud role determines what the job can do.

| Who needs access? | What do they need? |
| --- | --- |
| Pull request checks | Read the code. Run tests without cloud access. |
| Job that publishes an image | Push to one image repository. |
| Job that releases the app | Update the app in the target cluster. |
| Cluster nodes | Pull the image. |

On Azure, look for a federated identity credential. On AWS, look for
an IAM role with a GitHub OIDC trust policy. On Google Cloud, look for
Workload Identity Federation.

## Record where a release went

A GitHub **environment** names a deployment target. You can use
`staging` to try a change before customers get it. Put these fields
on the job that deploys to that environment:

```yaml
environment:
  name: staging
  url: https://staging.example.com
```

GitHub records the deployment against the commit. The URL gives you
a link to the app. It does not create a server or configure HTTPS.

Set deployment branch rules in **Settings > Environments**. If the
job uses an environment, check the subject in your cloud trust rule.
GitHub's default OIDC subject for that job names the environment
instead of the branch.

## Trace a failed release

The publish job succeeded. The cluster reports `ImagePullBackOff`.
You find the correct image in the registry. Which identity needs
your attention?

Start with the identity that pulls the image on the cluster. Giving
the publish job more access will not help the cluster download it.

This is why I start with the operation that failed. "The registry
denied access" leaves out two useful details. Who asked for access?
Were they trying to push an image or pull one?
