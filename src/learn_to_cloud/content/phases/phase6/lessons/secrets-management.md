A `.env` file is convenient on your laptop. You edit one file,
restart Uvicorn, and keep moving.

Now picture that same `.env` file on a production VM or inside a
container image. One missing line in `.gitignore` or `.dockerignore`
puts your database password in Git history or a registry layer.
Even if you keep it out of Git, a plain file on a server has no
audit trail, no version history, and no easy way to rotate across
multiple Pods.

## What a secrets manager gives you

Every major cloud provides a managed vault for runtime secrets.

| Provider | Service | How the app reads a secret |
| --- | --- | --- |
| Azure | Azure Key Vault | Managed identity + `azure-keyvault-secrets` SDK or CSI driver |
| AWS | AWS Secrets Manager | IAM role + `boto3` SDK or CSI driver |
| Google Cloud | Secret Manager | Service account + `google-cloud-secret-manager` SDK or CSI driver |

A secrets manager encrypts values at rest, controls access with
IAM, logs every read, and supports secret versions so you can
rotate a password without editing files on a server.

## Keep secrets out of code and logs

Before you touch a cloud vault, build a small practice app so you
can test how your code handles secrets. Keep this separate from
your Journal Starter fork.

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

Notice two choices here. First, the app fails during startup if a
required secret is missing, rather than crashing later on the first
user request. Second, `/health` reports only a boolean. Never print
or return a secret value in a health check, exception message, or
log line.

## Test both the failure and the mounted file

Run the loader without setting `API_KEY`:

```bash
uv run python -c "from secrets_loader import load_secret; load_secret('API_KEY')"
```

```output
RuntimeError: Missing required secret: API_KEY
```

The error names the missing setting so you can fix the deployment,
without dumping the rest of your environment.

Now create a local secret file outside your code and lock its file
permissions to your user account:

```bash
mkdir -p /tmp/secure-lab-secrets
printf 'demo-secret-value\n' > /tmp/secure-lab-secrets/api_key
chmod 600 /tmp/secure-lab-secrets/api_key
```

Start the API using the file path instead of putting the secret
value directly into an environment variable:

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

Why bother with a mounted file when `API_KEY=...` is shorter? On a
host running containers, anyone who can run `docker inspect` or
read process environment dumps can see plain environment variables.
Kubernetes CSI drivers and cloud secret agents mount vault secrets
as in-memory files for this reason, and your `load_secret` helper
works with both patterns.

Stop Uvicorn with `Ctrl+C` and delete `/tmp/secure-lab-secrets`
when you finish.

## What changes in production

When you deploy to the cloud, your app should fetch secrets from
your provider's secrets manager at startup (or read them from a
vault-backed mounted file) using its workload identity. Once that
works, delete the `.env` file from the server. Leaving an old
`.env` file behind is a common way retired credentials stay
exposed.

Next, we will create a dedicated workload identity in your cloud
account and prove it can read one secret and nothing else.

## Go deeper

- [Azure Key Vault](https://learn.microsoft.com/azure/key-vault/general/overview)
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)
- [Google Secret Manager](https://docs.cloud.google.com/secret-manager/docs/overview)
