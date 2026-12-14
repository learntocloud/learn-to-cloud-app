Headers are the notes attached to every HTTP request and response. They say
what format the data is in, who is asking, whether to cache, and where to go
next. A lot of "it works in my browser but not in my script" bugs are a
missing or wrong header.

## How headers work

A header is one line: a name, a colon, and a value.

```text
Content-Type: application/json
```

Names are case-insensitive. `Content-Type` and `content-type` mean the same
thing. HTTP/2 and HTTP/3 always send them in lowercase, so you will see both
spellings. The order of headers rarely matters.

Some headers only make sense in a request, some only in a response, and a few,
like `Content-Type`, show up in both.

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
| `Server` | Names the server software. Often vague on purpose. | `Server: nginx` |
| `Strict-Transport-Security` | Tells browsers to use HTTPS only for this site. | `Strict-Transport-Security: max-age=31536000` |

`Cache-Control` deserves respect. A wrong value in front of a CDN can serve one
user's page to another, or keep an old version live for hours after a deploy.

## Custom headers

Apps and cloud services add their own headers. Many start with `X-`, an old
habit that the standards no longer require. You will see things like a request
ID that a load balancer adds so you can trace one request across logs.

When you build something, a custom header is a fine way to pass metadata. Do
not use one to carry secrets you would not put in `Authorization`. The same
rules apply.

> [!WARNING]
> Never log the `Authorization` or `Cookie` headers. They hold live
> credentials. Anyone who can read your logs could reuse them. If your app or
> proxy logs request headers, make sure it drops or masks these two.

## Look at real headers

Fetch only the response headers with `-I`:

```bash
curl -I https://httpbin.org/get
```

`-I` sends a `HEAD` request. The server answers with the same headers a `GET`
would get, but no body. Find `content-type: application/json` in the output.

Try a site with more security headers:

```bash
curl -sI https://github.com | grep -i -E 'content-type|cache-control|strict-transport-security|server'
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

Check that your `X-Demo` header echoed back from httpbin.org and that
you can explain what `content-type`, `cache-control`, and
`strict-transport-security` tell the browser. Keep
[MDN's header reference](https://developer.mozilla.org/docs/Web/HTTP/Reference/Headers)
for lookup, and move on to TLS next to see how HTTPS encrypts all of
those headers and proves you are talking to the right server.
