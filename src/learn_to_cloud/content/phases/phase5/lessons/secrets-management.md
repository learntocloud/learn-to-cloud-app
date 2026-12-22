In Phase 2, you kept secrets in a `.env` file outside Git. That
works on a laptop. On a production server or in a container, a
plain file has no audit trail, no version history, and no easy way
to rotate across multiple Pods.

## What a managed secret store gives you

Every major cloud provides a managed vault for runtime secrets.

| Provider | Service | How the app reads a secret |
| --- | --- | --- |
| Azure | Azure Key Vault | Managed identity + `azure-keyvault-secrets` SDK or CSI driver |
| AWS | AWS Secrets Manager | IAM role + `boto3` SDK or CSI driver |
| Google Cloud | Secret Manager | Service account + `google-cloud-secret-manager` SDK or CSI driver |

A secret store encrypts values at rest, controls access with IAM,
logs every read, and keeps secret versions. Your app reads secrets
with its workload identity, so no credential sits in the app's
configuration.

## Read a secret from a mounted file

The Kubernetes Secrets Store CSI driver mounts vault secrets as
in-memory files in the Pod. Your app reads a file path instead of
a plain environment variable. Anyone who can run `docker inspect`
or read a process environment dump can see environment variables.
A mounted file is harder to leak.

Build a small practice app to test this pattern. Keep it separate
from your Journal Starter fork. Later lessons in this phase reuse
`~/secure-lab`.

```bash
mkdir -p ~/secure-lab
cd ~/secure-lab
uv init --bare --python 3.14
uv add fastapi uvicorn
```

Save this as `secrets_loader.py`:

```python
import os
from pathlib import Path


def load_secret(name: str) -> str:
    """Read a secret from a mounted file path or environment variable."""
    file_var = f"{name}_FILE"
    secret_path = os.getenv(file_var)
    if secret_path:
        path = Path(secret_path)
        if not path.is_file():
            raise RuntimeError(f"Secret file for {name} is missing at {secret_path}")
        value = path.read_text(encoding="utf-8").strip()
        if not value:
            raise RuntimeError(f"Secret file for {name} is empty")
        return value

    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required secret: {name}")
    return value
```

Save this as `main.py`:

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI

from secrets_loader import load_secret

settings: dict[str, str] = {}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings["api_key"] = load_secret("API_KEY")
    yield
    settings.clear()


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "api_key_loaded": bool(settings.get("api_key"))}
```

`/health` reports only a boolean. Never return a secret value in a
health check, exception message, or log line.

Create a local secret file and lock its permissions to your user
account:

```bash
mkdir -p /tmp/secure-lab-secrets
printf 'demo-secret-value\n' > /tmp/secure-lab-secrets/api_key
chmod 600 /tmp/secure-lab-secrets/api_key
```

Start the API with the file path, not the secret value:

```bash
API_KEY_FILE=/tmp/secure-lab-secrets/api_key uv run uvicorn main:app --host 127.0.0.1 --port 8000
```

In a second terminal, check `/health`:

```bash
curl -s http://127.0.0.1:8000/health
```

```output
{"status":"ok","api_key_loaded":true}
```

Stop Uvicorn with `Ctrl+C` and delete `/tmp/secure-lab-secrets`
when you finish.

## Rotate without a redeploy

A secret store keeps versions. To rotate a password, add a new
version, let the app pick it up, then disable the old version.

1. Add the new value as a new secret version.
2. Restart the Pods so the app reads the new value at startup.
3. Confirm the app works with the new value.
4. Disable or delete the old version.

Rotate on a schedule, not only after an incident. A rotation you
practiced is much faster during a real leak.

## When a secret leaks

If a secret reaches Git, a log, or a screenshot, treat it as
compromised. Deleting the commit does not help. Rotate it first,
then clean up. A later lesson in this phase turns that response
into a runbook.

Once production reads secrets from the vault, delete any `.env`
file from the server. An old `.env` file is a common way retired
credentials stay exposed.

Next, we will make sure your API refuses plaintext HTTP.

## Go deeper

- [Azure Key Vault](https://learn.microsoft.com/azure/key-vault/general/overview)
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)
- [Google Secret Manager](https://docs.cloud.google.com/secret-manager/docs/overview)
