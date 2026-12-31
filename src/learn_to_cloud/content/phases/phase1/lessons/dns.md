Every time you type a name into a browser, a quick chain of questions runs
before a single byte of the page moves. That chain is DNS. When it breaks, the
app looks down even when the server is fine, so it is one of the first things
you check in any cloud outage.

## Why names exist

Computers connect to IP addresses. People remember names. DNS, the Domain Name
System, maps one to the other.

Names also buy you freedom. In the cloud, the address behind a name changes
all the time. You rebuild a VM, move to a new load balancer, or fail over to
another region. Update one record, and every client follows. Nobody has to
learn a new number.

DNS is not one big database. It is a tree, split across many servers. Each
server is responsible for one part of the tree and points to the next part.

## The resolution path

Here is what happens when your laptop looks up `www.example.com` and nothing
is cached yet:

| Step | Who | What it does |
| --- | --- | --- |
| 1 | Stub resolver | The small client in your OS. It asks one server and waits. |
| 2 | Recursive resolver | Your ISP, your cloud, or a public one like `1.1.1.1`. It does the legwork. |
| 3 | Root server | Knows nothing about `example.com`. Knows who runs `.com`. |
| 4 | TLD server | Runs `.com`. Knows which servers hold `example.com`. |
| 5 | Authoritative server | Holds the real records for `example.com`. Gives the answer. |

The stub resolver asks once. The recursive resolver does all the walking,
then hands the final answer back. A trace of that conversation looks like
this:

```text
laptop  -> resolver : A record for www.example.com?
resolver -> root    : www.example.com?
root    -> resolver : I don't know. Ask the .com servers.
resolver -> .com    : www.example.com?
.com    -> resolver : I don't know. Ask ns1.example-dns.net.
resolver -> ns1     : www.example.com?
ns1     -> resolver : www.example.com A 203.0.113.10, TTL 300
resolver -> laptop  : 203.0.113.10
```

Notice that the root and TLD servers never give the final address. They only
send the resolver one level down the tree. That is called a referral.


## Caching and TTL

If every lookup walked the whole tree, DNS would be slow and the root servers
would melt. So every answer comes with a TTL, a time to live, in seconds. The
resolver keeps the answer for that long, then throws it away and asks again.

In that trace, the TTL is `300`. For the next five minutes, anyone using the
same resolver gets `203.0.113.10` straight from cache. Your OS and your
browser can cache too.

This has a real cost when you make changes. If you point a name at a new
server, clients may keep using the old address until the old TTL runs out.
That is not DNS being broken. That is DNS doing exactly what you told it.

```pipeline
caption: Looking up www.example.com, then looking it up again
nodes:
  - id: laptop
    label: Laptop
    col: 1
    row: 2
  - id: resolver
    label: Resolver
    col: 2
    row: 2
  - id: root
    label: Root server
    col: 3
    row: 1
  - id: com
    label: .com server
    col: 3
    row: 2
  - id: ns1
    label: ns1 server
    col: 3
    row: 3
blocks:
  - label: The laptop asks its resolver for www.example.com
    hops: [[laptop, resolver]]
    columns: [who, message, file]
    lines:
      - ["Laptop", "A record for www.example.com?", ""]
      - ["Cache", "(empty)", ""]
  - label: The resolver asks the root, which points it to .com
    hops: [[resolver, root], [root, resolver]]
    columns: [who, message, file]
    lines:
      - ["Resolver", "www.example.com?", ""]
      - ["Root", "I don't know. Ask the .com servers.", ""]
      - ["Cache", "", ".com → the .com servers"]
  - label: The resolver asks .com, which points it to ns1
    hops: [[resolver, com], [com, resolver]]
    columns: [who, message, file]
    lines:
      - ["Resolver", "www.example.com?", ""]
      - [".com", "I don't know. Ask ns1.example-dns.net.", ""]
      - ["Cache", "", ".com → the .com servers\nexample.com → ns1.example-dns.net"]
  - label: The resolver asks ns1, which has the answer
    hops: [[resolver, ns1], [ns1, resolver]]
    columns: [who, message, file]
    lines:
      - ["Resolver", "www.example.com?", ""]
      - ["ns1", "www.example.com A 203.0.113.10, TTL 300", ""]
      - ["Cache", "", ".com → the .com servers\nexample.com → ns1.example-dns.net\nwww.example.com → 203.0.113.10"]
  - label: The resolver hands the address back to the laptop
    hops: [[resolver, laptop]]
    columns: [who, message, file]
    lines:
      - ["Resolver", "203.0.113.10", ""]
      - ["Cache", "", ".com → the .com servers\nexample.com → ns1.example-dns.net\nwww.example.com → 203.0.113.10"]
  - label: Asked again within 300 seconds, the resolver answers from its cache
    hops: [[laptop, resolver], [resolver, laptop]]
    columns: [who, message, file]
    lines:
      - ["Laptop", "A record for www.example.com?", ""]
      - ["Resolver", "203.0.113.10", ""]
      - ["Cache", "", ".com → the .com servers\nexample.com → ns1.example-dns.net\nwww.example.com → 203.0.113.10"]
    kind: accent
```

> [!TIP]
> Before a planned migration, I lower the TTL on the record a day ahead, for
> example to `60`. The cutover then spreads in a minute, not hours.

## Record types

A name can hold several kinds of records. These are the ones you will meet
first:

| Type | What it holds | Example use |
| --- | --- | --- |
| `A` | An IPv4 address. | `app.example.com` to `203.0.113.10`. |
| `AAAA` | An IPv6 address. | The same name over IPv6. |
| `CNAME` | Another name to look up instead. | `www` points to a load balancer's name. |
| `MX` | Mail servers, with a priority number. | Where email for the domain goes. |
| `TXT` | Free text. | Domain ownership checks, email policies. |
| `NS` | The authoritative servers for a zone. | What the TLD hands out in a referral. |
| `SOA` | Zone details: main server, serial, timers. | One per zone. Mostly for tooling. |

`CNAME` is everywhere in the cloud. Providers give your load balancer or
storage account a long generated name. You create a `CNAME` from your nice
name to theirs. When their addresses change, you never notice.

## /etc/hosts comes first

Before the stub resolver asks DNS, a Linux machine normally checks
`/etc/hosts`. A line there wins over anything DNS says. That is handy for
testing, and confusing when someone forgets they added a line. If one machine
resolves a name differently from everyone else, look there first.

Next, you will watch this walk live with `dig`.

Prefer video? [DNS Explained](https://www.youtube.com/watch?v=27r4Bzuj5NQ) covers the same ideas.
