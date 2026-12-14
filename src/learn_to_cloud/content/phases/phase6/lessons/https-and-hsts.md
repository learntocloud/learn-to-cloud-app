In Phase 5, you put your API behind an Ingress with a TLS
certificate. Try opening `http://yourdomain/version` instead of
`https://yourdomain/version`. Does your server still answer over
plaintext HTTP?

Even if your proxy redirects `http://` to `https://`, that first
plaintext request still crosses the network unencrypted. Someone on
the same Wi-Fi network can intercept it before the redirect ever
reaches the client.

## Lock traffic to HTTPS with HSTS

To close that gap, you need two controls working together:

1. **Refuse or redirect plaintext HTTP.** Either close port `80` in
   your firewall so plain HTTP fails to connect, or return a `301`
   or `308` redirect to `https://` at your reverse proxy or Ingress.
   Never serve API responses over `http://`.
2. **Send `Strict-Transport-Security` (HSTS).** This HTTP response
   header tells browsers to remember that your domain is HTTPS-only
   for a set number of seconds (for example `max-age=31536000`, one
   year). Future visits switch to `https://` before a single packet
   leaves the browser.

Browsers ignore `Strict-Transport-Security` on plain HTTP responses,
so send it only on HTTPS responses.

## Add HSTS to your practice API

Update `~/secure-lab/main.py` to add HSTS middleware and a
`/version` route:

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from secrets_loader import load_secret

settings: dict[str, str] = {}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings["api_key"] = load_secret("API_KEY")
    yield
    settings.clear()


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def add_hsts_header(request: Request, call_next) -> Response:
    response = await call_next(request)
    if (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto") == "https"
    ):
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


@app.get("/health")
def health():
    return {"status": "ok", "api_key_loaded": bool(settings.get("api_key"))}


@app.get("/version")
def version():
    return {"commit": "local-dev"}
```

Why check `x-forwarded-proto` as well as `request.url.scheme`?
Behind a cloud load balancer or Kubernetes Ingress, TLS usually
terminates at the proxy. The proxy forwards plain HTTP to Uvicorn
and attaches `X-Forwarded-Proto: https`. Without checking that
header (or configuring your proxy itself to set HSTS), the header
never appears in production.

## Test HTTPS and HSTS locally

Generate a throwaway self-signed certificate inside `~/secure-lab`:

```bash
cd ~/secure-lab
openssl req -x509 -newkey rsa:2048 -nodes \
  -keyout key.pem -out cert.pem -days 1 -subj "/CN=127.0.0.1"
```

Start Uvicorn with TLS on port `8443`:

```bash
API_KEY=demo-secret-value uv run uvicorn main:app \
  --host 127.0.0.1 --port 8443 \
  --ssl-keyfile key.pem --ssl-certfile cert.pem
```

In a second terminal, request `/version` with `-i` to show response
headers and `-k` to accept the local self-signed certificate:

```bash
curl -ski https://127.0.0.1:8443/version
```

```output
HTTP/1.1 200 OK
date: Sun, 13 Dec 2026 23:49:55 GMT
server: uvicorn
content-length: 22
content-type: application/json
strict-transport-security: max-age=31536000

{"commit":"local-dev"}
```

Use `-i` (`GET` with headers) rather than `-I` (`HEAD`). FastAPI
routes defined with `@app.get` return `405 Method Not Allowed` for
`HEAD` requests.

Now test what happens when a client tries plain HTTP on a closed
port (`8080`):

```bash
curl -si http://127.0.0.1:8080/version
```

`curl` fails to connect (exit code `7`). That is one valid way to
block plaintext HTTP in production. The other is returning a `301`
or `308` redirect whose `Location` header starts with `https://`.

## Watch out for `includeSubDomains`

You will often see examples with `max-age=31536000; includeSubDomains; preload`.
Hold off on `includeSubDomains` and `preload` until every subdomain
you own supports HTTPS. Once a browser caches that rule, it will
refuse plain HTTP to any subdomain until `max-age` expires.

Stop Uvicorn and remove `key.pem` and `cert.pem` so they never get
committed to Git.

Encrypting traffic to your API protects the public edge. Next, we
will verify that your database cannot be reached from the public
internet at all.

## Go deeper

- [Strict-Transport-Security (MDN)](https://developer.mozilla.org/docs/Web/HTTP/Reference/Headers/Strict-Transport-Security)
