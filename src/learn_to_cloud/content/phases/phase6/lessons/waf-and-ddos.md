Your database is private, and your API requires HTTPS. Now someone
sends a valid HTTPS request to `https://yourdomain/entries` with a
SQL injection payload in the query string, or sends ten thousand
requests per second from a botnet.

Firewalls that only inspect IP addresses and ports cannot stop
either attack. Both arrive on TCP port `443` with valid TLS. That
is why cloud platforms put two more layers in front of public HTTP
services: a **Web Application Firewall (WAF)** and **DDoS
protection**.

## What a WAF inspects

A WAF sits at the edge (in front of your load balancer, CDN, or
API gateway) and inspects HTTP headers, paths, query strings, and
request bodies before they reach your app.

| Provider | Managed WAF service |
| --- | --- |
| AWS | AWS WAF |
| Azure | Azure Web Application Firewall |
| Google Cloud | Cloud Armor |

Managed WAF rulesets block common **OWASP Top 10** patterns such
as SQL injection, cross-site scripting (XSS), path traversal, and
known bad bots. You can also add **rate-limiting rules** to block
a single IP that floods your login or AI endpoints.

Start a new WAF policy in **detection (log-only) mode** before
switching to **prevention (block) mode**. Overly broad rules can
block legitimate requests, such as a journal entry that happens to
contain a SQL keyword like `SELECT` or `DROP`.

## What a WAF does not replace

A WAF is a seatbelt, not a substitute for safe code. It cannot
replace:

- **Parameterized SQL queries** in your Python code
- **Input validation** (such as Pydantic models in FastAPI)
- **Authentication and authorization** on routes that read or
  modify user data

Treat a WAF as defense in depth. If a bug slips into your app, the
WAF buys you time while you ship a real fix.

## Baseline vs advanced DDoS protection

A **Distributed Denial of Service (DDoS)** attack tries to exhaust
your bandwidth, connections, or CPU so legitimate users cannot
reach your API.

Every major cloud provider includes automatic, free network-layer
DDoS mitigation by default:

| Provider | Included automatically | Paid advanced tier |
| --- | --- | --- |
| AWS | AWS Shield Standard | AWS Shield Advanced |
| Azure | Azure DDoS Infrastructure Protection | Azure DDoS IP Protection / Network Protection |
| Google Cloud | Cloud Armor Standard DDoS | Cloud Armor Managed Protection Plus (Adaptive Protection) |

> [!WARNING]
> Do not enable paid enterprise DDoS tiers in a personal lab
> account. Services such as AWS Shield Advanced and Azure DDoS
> Network Protection carry high monthly fees (often thousands of
> dollars per month) and long commitment periods.

For a small production API, combine your provider's free baseline
DDoS protection with WAF rate limiting and sensible autoscaling
limits so a traffic spike does not turn into a runaway cloud bill.

Before you add rules at the edge, how do you know which traffic is
actually hitting your network and whether your firewall rules are
dropping what you expect? We will look at network flow logs next.

## Go deeper

- WAF: [AWS WAF Overview](https://docs.aws.amazon.com/waf/latest/developerguide/what-is-aws-waf.html), [Azure Web Application Firewall](https://learn.microsoft.com/azure/web-application-firewall/overview), [Cloud Armor WAF Overview](https://docs.cloud.google.com/armor/docs/cloud-armor-overview)
- DDoS: [AWS Shield](https://docs.aws.amazon.com/waf/latest/developerguide/shield-chapter.html), [Azure DDoS Protection](https://learn.microsoft.com/azure/ddos-protection/ddos-protection-overview), [Cloud Armor DDoS Mitigation](https://docs.cloud.google.com/armor/docs/adaptive-protection-overview)
- Walkthroughs: [DDoS Protection on AWS with Shield and WAF](https://www.youtube.com/watch?v=-9YzrRCzaKM), [Multi-Layered Security with Azure DDoS Protection and WAF](https://www.youtube.com/watch?v=qPz5ldEBrk0), [Google Cloud Armor - Deep Dive](https://www.youtube.com/watch?v=RsXbmOb3L2E)
