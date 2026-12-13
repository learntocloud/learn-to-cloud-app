Locally, you ran `uv run uvicorn api.main:app --reload` inside a terminal and
hit `http://localhost:8000`. That will not pass the Phase 4 capstone. On a real
cloud server, two things break immediately if you stop there:

1. The moment you close your terminal session, `uvicorn` dies.
2. `http://your-ip:8000` is unencrypted HTTP. The verifier requires **public
   HTTPS with a trusted certificate**.

This lesson covers the three pieces that turn a local FastAPI app into a
running cloud service: a persistent process, a TLS reverse proxy (or managed
HTTPS ingress), and runtime secrets.

## 1. Keep the app running after you log out (`systemd`)

On a Linux VM, `systemd` is the service manager that starts your app on boot
and restarts it automatically if it crashes.

Bind `uvicorn` to `127.0.0.1:8000` (localhost only, not `0.0.0.0`) when a
reverse proxy runs on the same VM, so nothing can bypass HTTPS. Put your
secrets in a root-owned environment file readable only by the service user:

```bash
sudo chmod 600 /etc/journal-api.env
```

Then create `/etc/systemd/system/journal-api.service`:

```ini
[Unit]
Description=Journal API (FastAPI)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=journal
WorkingDirectory=/opt/journal-starter
EnvironmentFile=/etc/journal-api.env
ExecStart=/opt/journal-starter/.venv/bin/uvicorn api.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Enable, start, and inspect it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now journal-api
sudo systemctl status journal-api
journalctl -u journal-api -n 50 --no-pager
```

Now log out, log back in, and check `systemctl status journal-api`. The service
stays up.

## 2. Terminate HTTPS with a trusted certificate

A self-signed certificate will fail verification. The client must trust the
certificate authority (such as Let's Encrypt or your cloud provider's managed
certificate).

You have two clean patterns:

- **VM + reverse proxy with automatic TLS (simplest on a VM):** Point a domain
  name (or a free subdomain / DNS record) at your VM's public IP, open ports
  `80` and `443` in your app firewall, and put **Caddy** in front of `uvicorn`.
  Caddy obtains and renews a Let's Encrypt certificate automatically with a
  three-line `/etc/caddy/Caddyfile`:
  ```text
  api.yourdomain.example {
      reverse_proxy 127.0.0.1:8000
  }
  ```
  (You can also use **Nginx + Certbot** for the same result.)
- **Managed HTTPS compute or load balancer:** Run the app on Azure Container
  Apps / App Service (with VNet integration), AWS App Runner / ECS behind an
  ALB with ACM, or Google Cloud Run (with VPC egress). These give you a
  trusted `https://` URL and process restarts automatically. Just verify your
  chosen service can reach your **private** PostgreSQL tier over private IP.

```text
Internet (HTTPS :443)
   |
   v
Caddy / Nginx / Cloud Load Balancer  (trusted TLS cert)
   |
   |  HTTP on localhost:8000 or private app subnet
   v
uvicorn (FastAPI Journal API, managed by systemd or platform)
   |
   |  TCP 5432 over private IP + TLS
   v
Private PostgreSQL (career_journal)
```

> [!WARNING]
> The Phase 4 verifier requires **direct JSON responses without redirects**.
> Always submit the exact `https://` base URL (not `http://`, and without a
> trailing redirect path) and test `curl -i https://your-api.example.com/entries`
> to confirm you get JSON directly instead of a `301`/`302`.

## 3. Keep secrets out of Git and logs

- Never commit `/etc/journal-api.env` or `.env` to Git.
- Verify your systemd unit and reverse proxy logs do not print `DATABASE_URL`
  or your AI API key (Phase 3's `SecretStr` and `Field(repr=False)` already
  protect Python's settings printout).
- Check `git status` before you push your updated README so no temporary key
  or `.env` file slips in.

## Check your understanding

Why should `uvicorn` listen on `127.0.0.1:8000` when Caddy or Nginx runs on the
same VM? What happens if you run `uvicorn` in an SSH session without `systemd`?
Why does a self-signed TLS certificate fail the capstone verifier?

You are done when you know which HTTPS hosting pattern you will use for the
capstone and can explain how the API stays running after your admin session
ends.
