Every HTTP response starts with a three-digit status code. It is the fastest
signal you get when something breaks. Learn to read the pattern, and you will
know where to look before you open a single log.

## The five classes

The first digit tells you the class. That digit alone answers most questions.

| Class | Meaning | Who should act |
| --- | --- | --- |
| `1xx` | Informational. Keep going. | Nobody. You rarely see these. |
| `2xx` | Success. | Nobody. It worked. |
| `3xx` | Redirect. Look somewhere else. | The client follows the new location. |
| `4xx` | Client error. The request was wrong. | The caller fixes the request. |
| `5xx` | Server error. The request was fine; the server failed. | The operator fixes the server. |

The split between `4xx` and `5xx` is the big one. A `4xx` says "you asked
wrong." A `5xx` says "we broke." When you are on call, that one digit tells
you whose problem it probably is.

## The codes worth knowing

You do not need to memorize the full list. These cover almost everything you
will see in cloud work:

| Code | Name | What it usually means |
| --- | --- | --- |
| `200` | OK | The request worked and there is a body. |
| `201` | Created | A `POST` or `PUT` created something. |
| `204` | No Content | It worked. There is no body. Common for `DELETE`. |
| `301` | Moved Permanently | The resource lives at a new URL for good. |
| `302` | Found | Go to another URL for now. Used for login redirects. |
| `304` | Not Modified | Your cached copy is still good. No body sent. |
| `400` | Bad Request | The server could not parse or accept what you sent. |
| `401` | Unauthorized | Missing or invalid credentials. |
| `403` | Forbidden | Credentials are fine. You are not allowed. |
| `404` | Not Found | Nothing at that path. Check the URL. |
| `409` | Conflict | The request clashes with current state. |
| `429` | Too Many Requests | You hit a rate limit. Slow down and retry later. |
| `500` | Internal Server Error | The app crashed or threw an unhandled error. |
| `502` | Bad Gateway | A proxy got a bad answer from the app behind it. |
| `503` | Service Unavailable | Nothing healthy is ready to answer right now. |
| `504` | Gateway Timeout | A proxy waited for the app and gave up. |

For redirects, the `Location` response header holds the new URL.

## 401 versus 403

These two get mixed up all the time, partly because `401` has a bad name.

- **`401` means "who are you?"** The server did not get valid credentials.
  The token is missing, expired, or wrong. Fix: sign in again or send the
  right token.
- **`403` means "I know who you are, and no."** Authentication worked.
  Authorization failed. Fix: grant the identity the right permission.

This maps straight to what you learned about cloud CLI credentials: identity
first, then permission.

## 502, 503, and 504 behind a load balancer

In the cloud, your app almost always sits behind a load balancer, gateway, or
reverse proxy. The client talks to the proxy. The proxy talks to your app.
These three codes usually come from the proxy, and each one points somewhere
different.

```text
client ──> load balancer ──> app instances
```

- **`502 Bad Gateway`.** The proxy could not get a valid answer from the app.
  Often the app crashed mid-request, closed the connection, or the proxy talks
  to the wrong port.
- **`503 Service Unavailable`.** The proxy has no healthy app to send to.
  Every instance is failing health checks, is stopped, or is overloaded. Some
  apps also return `503` during maintenance.
- **`504 Gateway Timeout`.** The proxy waited too long for the app to answer.
  Look for slow queries, a stuck dependency, or a firewall rule that silently
  drops traffic.

In the networking lab, a timeout often means a network path is blocked, not
that the app is slow. Keep that in mind.

## Check codes from the terminal

This command prints only the status code:

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://httpbin.org/status/404
```

`-s` hides the progress bar. `-o /dev/null` throws away the body.
`-w '%{http_code}\n'` prints the code and a newline. You should see `404`.

httpbin.org returns whatever code you ask for. Try a few:

```bash
for code in 200 201 301 401 403 429 503; do
  printf '%s -> ' "$code"
  curl -s -o /dev/null -w '%{http_code}\n' "https://httpbin.org/status/$code"
done
```

Each line should echo back the same code. Now look at a redirect in full:

```bash
curl -sI https://httpbin.org/status/302
```

You get `HTTP/2 302` and a `location:` header. That is where a browser would
go next.

> [!NOTE]
> Public test sites can be slow or down. If you get `000`, curl got no
> response at all. That is a network problem, not an HTTP code. Wait and try
> again.

Once your loop echoes every expected code, drill the high-signal ones
from memory: `401` (not authenticated), `403` (forbidden), `502` (bad
upstream reply), `503` (unavailable or unhealthy), and `504` (upstream
timed out). Keep
[MDN's status code reference](https://developer.mozilla.org/docs/Web/HTTP/Reference/Status)
handy for the rare ones, then look at HTTP headers next to see the
details behind those codes.
