`curl` is the tool I reach for first when something on the web does not work.
It sends one HTTP request and shows you exactly what came back, with no browser
cache, extensions, or JavaScript in the way. You will use it all through the
networking lab and every time you deploy an API.

All examples use httpbin.org, a public test service that echoes back what you
send. It is safe to experiment against.

> [!WARNING]
> Never put real passwords, tokens, or API keys in test requests. httpbin.org
> is a public service, and every command you type lands in your shell history
> (`~/.bash_history`). Use fake values like `test` when you practice.

## See what is happening

These flags control how much curl shows you.

| Flag | What it does |
| --- | --- |
| `-v` | Verbose. Shows connection steps (`*`), request (`>`), and response (`<`). |
| `-I` | Sends `HEAD`. Shows response headers only. |
| `-i` | Shows response headers, then the body. |
| `-s` | Silent. Hides the progress bar and error messages. |
| `-S` | With `-s`, still shows errors. |
| `-o FILE` | Writes the body to a file. `-o /dev/null` throws it away. |
| `-L` | Follows redirects. |

```bash
curl -i https://httpbin.org/get
curl -sL https://httpbin.org/redirect/2
```

The first command prints the status line and headers, then the JSON body. The
second starts at a URL that redirects twice. Without `-L`, curl stops at the
first `302`. With `-L`, it follows the `Location` header and prints the final
body from `/get`.

My default is `curl -sS`. It is quiet when things work and loud when they fail.

## Send data

By default curl sends `GET`. You change that with a few flags.

| Flag | What it does |
| --- | --- |
| `-X METHOD` | Sets the method, such as `PUT` or `DELETE`. |
| `-H 'Name: value'` | Adds a request header. Repeat for more. |
| `-d DATA` | Sends a body. Switches the method to `POST`. |
| `--json DATA` | Sends JSON and sets the right headers. Needs curl 7.82 or later. |

Send form data:

```bash
curl -sS -d 'name=test' https://httpbin.org/post
```

`-d` alone sends `Content-Type: application/x-www-form-urlencoded`. httpbin.org
shows your data under `"form"`.

Send JSON:

```bash
curl -sS --json '{"name":"test"}' https://httpbin.org/post
```

httpbin.org shows it under `"json"`. Check your version with `curl --version`.
If it is older than 7.82, use the long form. It does the same thing:

```bash
curl -sS -H 'Content-Type: application/json' -H 'Accept: application/json' \
  -d '{"name":"test"}' https://httpbin.org/post
```

Use `-X` for methods that `-d` does not imply:

```bash
curl -sS -X DELETE https://httpbin.org/delete
```

You do not need `-X POST` when you use `-d`. It is harmless, but redundant.

## Check status and timing

`-w` prints values after the request finishes. You already saw it for status
codes. It also measures time, which tells you *where* a request is slow:

```bash
curl -s -o /dev/null \
  -w 'dns:%{time_namelookup} connect:%{time_connect} tls:%{time_appconnect} total:%{time_total}\n' \
  https://httpbin.org/delay/2
```

Each number is seconds since the start, so they add up as you go:

```output
dns:0.002418 connect:0.022145 tls:0.048301 total:2.072695
```

Read it as a timeline. DNS took 2 ms. TCP connect was done at 22 ms. TLS was
done at 48 ms. Then the server took about 2 seconds to answer, because
`/delay/2` waits on purpose. If `dns` is large, look at DNS. If `connect` is
large or never finishes, look at the network path and firewalls. If only
`total` is large, the app is slow. Your numbers will be different.

## Time limits and pinned addresses

curl can wait a long time by default. In scripts, always set a limit:

```bash
curl -sS --max-time 3 https://httpbin.org/delay/5
```

This fails after 3 seconds with error `(28) Operation timed out`. A timeout
is useful information. In the networking lab, a hang usually means traffic is
being dropped somewhere.

`--resolve` makes curl use an IP address you choose for a host name, without
touching DNS:

```bash
curl -sSI --resolve example.com:443:203.0.113.10 https://example.com
```

The format is `HOST:PORT:IP`. Replace the example IP with a real server
address. curl still sends the right `Host` header and SNI, so TLS works. Use
it to test a new server or one instance behind a load balancer before you
change DNS.

Keep those four habits ready for the networking lab: send JSON bodies
with `--json` (or `-H` and `-d`), follow redirects with `-L`, cap hangs
with `--max-time`, and use `-w` timing output to separate DNS, TCP, TLS,
and server delays. Next, look at the browser side of those same requests
in DevTools.
