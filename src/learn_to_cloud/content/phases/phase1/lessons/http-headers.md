Headers are the notes attached to every HTTP request and response. They say
what format the data is in, who is asking, whether to cache, and where to go
next. A lot of "it works in my browser but not in my script" bugs are a
missing or wrong header.

You saw the `Name: value` format in the HTTP lesson. Names are
case-insensitive, so `Content-Type` and `content-type` mean the same thing.
This lesson covers the headers you will actually check when something breaks.

## Request headers

These are what the client sends to describe itself and what it wants.

| Header | What it does | Example |
| --- | --- | --- |
| `Host` | Names the site you want. One IP can serve many sites. | `Host: api.example.com` |
| `User-Agent` | Identifies the client software. | `User-Agent: curl/8.5.0` |
| `Accept` | Lists formats the client can handle. | `Accept: application/json` |
| `Authorization` | Carries credentials, often a token. | `Authorization: Bearer <token>` |
| `Content-Type` | Says what format the request body is in. | `Content-Type: application/json` |
| `Cookie` | Sends back cookies the server set earlier. | `Cookie: session=abc123` |

`Host` is the one people forget. Load balancers and web servers use it to
decide which app gets the request. Send the wrong `Host` and you can land on
the wrong site, or get a `404` from a server that is otherwise fine.

## Response headers

These are what the server sends back to describe the answer.

| Header | What it does | Example |
| --- | --- | --- |
| `Content-Type` | Says what format the body is in. | `Content-Type: text/html; charset=utf-8` |
| `Cache-Control` | Tells browsers and CDNs whether and how long to cache. | `Cache-Control: max-age=3600` |
| `Set-Cookie` | Asks the client to store a cookie. | `Set-Cookie: session=abc123; HttpOnly; Secure` |
| `Location` | The new URL for a redirect or a created resource. | `Location: /notes/42` |
| `Strict-Transport-Security` | Tells browsers to use HTTPS only for this site. | `Strict-Transport-Security: max-age=31536000` |

`Cache-Control` deserves respect. A wrong value in front of a CDN can serve one
user's page to another, or keep an old version live for hours after a deploy.

## Proxy and custom headers

Load balancers and proxies add their own headers. Many start with `X-`, an
old habit that the standards no longer require. Two are worth knowing:

- **`X-Forwarded-For`** holds the original client IP. Behind a load balancer,
  your app sees the load balancer as the client. Read this header to find the
  real one.
- **A request ID**, such as `X-Request-ID`. Many proxies add one. Log it, and
  you can trace one request across every service it touched.

> [!WARNING]
> Never log the `Authorization` or `Cookie` headers. They hold live
> credentials. Anyone who can read your logs could reuse them. If your app or
> proxy logs request headers, make sure it drops or masks these two.

## Look at real headers

Fetch the response headers from a site with security headers:

```bash
curl -sI https://github.com | grep -i -E 'content-type|cache-control|strict-transport-security'
```

You should see `strict-transport-security` with a long `max-age`. That is the
site telling browsers "only ever talk to me over HTTPS."

Now send your own request headers. httpbin.org echoes back what it received:

```bash
curl -H 'Accept: application/json' https://httpbin.org/headers
curl -H 'Accept: application/json' -H 'X-Demo: l2c' https://httpbin.org/headers
```

`-H` adds a header. You can repeat it. The JSON response lists `Accept`,
`Host`, `User-Agent`, and your `X-Demo` header. Notice that curl added `Host`
and `User-Agent` for you. Clients do that quietly, which is why a request can
behave differently in curl and in a browser.

> [!TIP]
> When an API returns HTML when you expected JSON, check `Accept` on the
> request and `Content-Type` on the response first. I have lost more time to
> that than I want to admit.

Keep
[MDN's header reference](https://developer.mozilla.org/docs/Web/HTTP/Reference/Headers)
for lookup. Next, see how TLS encrypts all of those headers and proves you are
talking to the right server.
