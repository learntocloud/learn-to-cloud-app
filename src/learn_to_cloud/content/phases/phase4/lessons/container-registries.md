So far we have done everything on one computer. That hides a small
detail. When you tell Docker to run `parcel-api:v1`, it already has
the image because you built it there.

What happens when you run that same command on a brand new VM?

A **registry** stores images. You push an image to a repository in the
registry. Another machine pulls it. You already used a registry when
Docker downloaded `python:3.14-slim` from Docker Hub.

## Read an image name

```text
registry.example.com/shipping/parcel-api:v1
|------------------| |-----------------| |--|
registry host        repository          tag
```

A **tag** is a name. You can point `v1` at a different image unless
the registry prevents it. A **digest** identifies content. If the
content changes, the digest changes.

## Push to a registry on your computer

Run a temporary registry on localhost. This exercise does not need a
cloud account.

```bash
docker run -d --name parcel-registry -p 127.0.0.1:5001:5000 registry:3
docker tag parcel-api:v1 localhost:5001/parcel-api:v1
docker image ls --filter reference='*parcel-api*'
```

Compare the image IDs. `docker tag` gives the same image a second
name. It does not build a new one.

```bash
docker push localhost:5001/parcel-api:v1
```

Copy the `sha256:` digest from the last line. Remove the registry
name from your local list. Pull it again.

```bash
docker image rm localhost:5001/parcel-api:v1
docker pull localhost:5001/parcel-api:v1
```

Compare the digest with the one you saved. Docker can reuse layers
that it already has. It still asks the registry what `v1` means.

## If Docker cannot connect to the registry

Here is another issue we ran into in WSL. `docker push` could not
connect to the registry. But `curl -fsS http://127.0.0.1:5001/v2/`
returned `{}` from the same terminal.

So was the registry running? Yes. `curl` could reach it. The part
that took some digging was that the Docker daemon does the push.
On Docker Desktop, the daemon runs in a VM. Its `localhost` can
point to a different machine than yours.

You can use [crane](https://github.com/google/go-containerregistry/tree/main/cmd/crane)
from your terminal instead. Save the two image archives outside
your Git repository:

```bash
lab=$(mktemp -d)
docker image save -o "$lab/parcel.tar" parcel-api:v1
crane push "$lab/parcel.tar" 127.0.0.1:5001/parcel-api:v1
crane digest 127.0.0.1:5001/parcel-api:v1
crane pull 127.0.0.1:5001/parcel-api:v1 "$lab/pulled.tar"
crane digest --tarball "$lab/pulled.tar"
```

Compare the two digests. Delete both archives when you finish.

## Remove the temporary registry

```bash
docker image rm localhost:5001/parcel-api:v1
docker stop parcel-registry
docker rm -v parcel-registry
```

Keep `parcel-api:v1` for the Kubernetes exercises.

## Use your cloud registry

Your cloud cluster cannot reach your laptop at `localhost`. Create a
private practice repository with your provider. Check storage costs first.

| Provider | Service | Example image name |
| --- | --- | --- |
| Azure | Azure Container Registry | `myregistry.azurecr.io/parcel-api:v1` |
| AWS | Elastic Container Registry (ECR) | `123456789012.dkr.ecr.us-east-1.amazonaws.com/parcel-api:v1` |
| Google Cloud | Artifact Registry | `us-central1-docker.pkg.dev/my-project/shipping/parcel-api:v1` |

Use your provider's CLI to sign Docker in. Replace the example host
and repository below with yours. Leave the tag off `IMAGE`.

```bash
IMAGE=registry.example.com/shipping/parcel-api
docker tag parcel-api:v1 "$IMAGE:v1"
docker push "$IMAGE:v1"
```

Find `v1` in the cloud console. Save the full image name for the
managed cluster lesson. You can delete the practice repository now if
you prefer to recreate it for that lesson.

## What did the push change?

The registry now has a copy of your image. How many running
containers did that update?

None. You could push ten more versions tonight and the app on your
VM would still run the one you started this morning. We need a
separate step to release a change.

## Go deeper

- [What is a registry?](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-registry/)
- [Azure Container Registry](https://learn.microsoft.com/training/modules/deploy-use-azure-container-registry/)
- [Push an image to Amazon ECR](https://docs.aws.amazon.com/AmazonECR/latest/userguide/docker-push-ecr-image.html)
- [Push and pull with Artifact Registry](https://cloud.google.com/artifact-registry/docs/docker/pushing-and-pulling)
- [Older Google Container Registry walkthrough](https://www.youtube.com/watch?v=D1_FC6pGutQ). Use Artifact Registry for new projects.
