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

You will look at real answers with `dig` in the next step. In the networking
lab, a wrong or missing record is a very real way for things to break.

You are done when you can describe, in order, who answers each step of a
lookup for `www.example.com`, explain why a changed record can take time to
reach clients, and say which record type you would use for an IPv4 address, an
alias, and mail.

Prefer video? [DNS Explained](https://www.youtube.com/watch?v=27r4Bzuj5NQ) covers the same ideas.
