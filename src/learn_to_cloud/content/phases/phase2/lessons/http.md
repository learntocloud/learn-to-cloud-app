HTTP is the language web browsers, APIs, and most cloud services speak. When
an app in the cloud breaks, the first clue is almost always in an HTTP request
or response. Once you can read one by eye, a lot of debugging gets easier.

## Request and response

HTTP is a conversation with strict turns. The client sends a request. The
server sends back one response. Then that exchange is over.

The client is anything that asks: your browser, `curl`, or a Python script.
The server is anything that answers: a web server, an API, or a load balancer
in front of both. HTTP runs on top of a TCP connection (or QUIC for HTTP/3),
usually on port 443 with TLS, or port 80 without it.

## Anatomy of a request

Under the hood, an HTTP/1.1 request is plain text. Here is a real shape:

```text
POST /api/notes HTTP/1.1
Host: api.example.com
User-Agent: curl/8.5.0
Content-Type: application/json
Content-Length: 21

{"title":"read logs"}
```

Read it line by line:

- **Request line.** The method (`POST`), the path (`/api/notes`), and the
  version (`HTTP/1.1`).
- **Headers.** One `Name: value` per line. They describe the request.
- **Blank line.** This marks the end of the headers. It matters.
- **Body.** Optional data. A `GET` usually has none.

## Anatomy of a response

The response has the same shape, with a status line instead of a request line:

```text
HTTP/1.1 201 Created
Content-Type: application/json
Content-Length: 29

{"id":42,"title":"read logs"}
```

The status line gives the version, a status code (`201`), and a short reason
phrase. The code is what you check first. The next lesson covers codes in
detail.

## Methods

The method tells the server what you want to do with the path. Two properties
matter in practice. A **safe** method only reads; it should not change
anything. An **idempotent** method has the same effect whether you send it once
or five times.

| Method | Typical use | Safe | Idempotent |
| --- | --- | --- | --- |
| `GET` | Read a resource | Yes | Yes |
| `POST` | Create something or trigger an action | No | No |
| `PUT` | Replace a resource fully | No | Yes |
| `PATCH` | Change part of a resource | No | Not guaranteed |
| `DELETE` | Remove a resource | No | Yes |

Why care? Clients, proxies, and load balancers retry failed requests. Retrying
a `GET` or `PUT` is fine. Retrying a `POST` can create two orders. When you
design or debug an API, this table explains a lot of weird duplicates.

## Stateless, with cookies on top

HTTP is stateless. Each request stands alone, and the server does not remember
the last one. That is great for the cloud: any of ten servers behind a load
balancer can answer any request.

Apps still need to know who you are. The usual fix is a cookie. The server
sends a `Set-Cookie` header once. Your browser sends that value back in a
`Cookie` header on every later request. The state lives in the request, not in
the connection.

## HTTP/1.1, HTTP/2, and HTTP/3

The meaning is the same in all three: methods, paths, headers, and status
codes do not change. What changes is how bytes move. HTTP/1.1 sends text, one
request at a time per connection. HTTP/2 sends binary frames and runs many
requests at once on one TCP connection. HTTP/3 does the same over QUIC, which
runs on UDP. For now, learn to read 1.1. The rest is an optimization.

## See it with curl

`curl -v` prints the whole conversation:

```bash
curl -v https://example.com -o /dev/null
```

`-o /dev/null` throws away the HTML so you can focus on the rest. Look at the
start of each line:

- Lines with `*` are curl telling you what it is doing: DNS, connect, TLS.
- Lines with `>` are the request curl sent. Find `> GET / HTTP/2` and
  `> Host: example.com`.
- Lines with `<` are the response. Find `< HTTP/2 200` and
  `< content-type: text/html`.

You will probably see `HTTP/2` here. curl and the server agreed to use it
during the TLS setup. Header names show up in lowercase in HTTP/2. Same
headers, different spelling.

> [!TIP]
> I read every `curl -v` output the same way: find the first `<` line and read
> the status code. That one line tells you where to look next.

In the networking lab, you will use this to tell "I cannot reach the server"
apart from "the server answered with an error." Those are very different
problems.

Look back at your `curl -v` trace and point to the request line, a
request header, the status line, and a response header; keep in mind why
retrying a `POST` is riskier than retrying a `GET`. Next, learn what
each HTTP status code tells you to check first.

Prefer video? [HTTP Crash Course & Exploration](https://www.youtube.com/watch?v=iYM2zFP3Zn0) covers the same ideas.
