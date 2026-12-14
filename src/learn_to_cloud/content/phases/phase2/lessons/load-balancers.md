A load balancer sits in front of a group of servers and spreads requests
across them. Almost every real web app in the cloud has one. You need to know
what it does, because when an app "works on one server but not through the
load balancer," the answer is usually in this lesson.

## Why you put one in front

One server is a single point of failure. If it crashes, or you reboot it to
patch it, your app is down. One server also has a ceiling. At some point it
cannot take more traffic.

A load balancer fixes both problems:

- **Availability.** You run two or more servers. If one dies, the load
  balancer stops sending it traffic. Users do not notice.
- **Scale.** When traffic grows, you add servers behind the load balancer.
  You do not change anything on the client side.

The client only ever sees one address: the load balancer's DNS name or IP.
The servers behind it, the backend pool or target group, can come and go.
Autoscaling depends on this.

```text
                      +--> server A  10.0.1.10:8080
client --> LB:443 ----+--> server B  10.0.1.11:8080
  (one address)       +--> server C  10.0.1.12:8080
```

## Health checks

The load balancer cannot read your mind. It finds out a server is broken by
asking it, over and over. A health check is a small request, such as
`GET /health` every few seconds. If a server fails a set number of checks in
a row, the load balancer marks it unhealthy and stops sending it traffic.
When it passes again, it goes back into rotation.

This is where I see people get stuck. The app is running, but the health
check path returns `404`, or the firewall blocks the load balancer's checks.
Every server is marked unhealthy, and users get a `502` or `503`. The servers
are fine. The load balancer just does not believe it.

> [!TIP]
> When a load balancer returns `502` or `503`, check backend health first.
> Your provider's console shows the health status of each server.

## How it picks a server

The rule the load balancer uses to choose a server is its algorithm. You
will see these three most often:

| Algorithm | How it picks | Good for |
| --- | --- | --- |
| Round robin | Next server in the list, in turn. | Servers that are alike and requests that are short. |
| Least connections | The server with the fewest open connections. | Requests that take very different amounts of time. |
| Hashing | A hash of something in the request, such as the client IP or a cookie, always maps to the same server. | Keeping a user on one server. |

Keeping a user on one server is called session affinity, or sticky
sessions. It helps when an app stores login state in memory on one server.
It also hurts: load spreads less evenly, and users lose their session when
that server goes away. The better fix is to keep state out of the server, in
a database or cache. Then any server can answer any request.

## Layer 4 and Layer 7

Load balancers work at one of two layers, and this decides what they can see.

A **Layer 4** load balancer works with TCP and UDP. It sees IP addresses and
ports, and forwards connections. It does not read the request. It is fast and
works for any protocol.

A **Layer 7** load balancer understands HTTP. It reads the path, the host
name, and the headers. It can send `/api` to one group of servers and
`/images` to another. It can also host many sites on one address.

The big providers each have both kinds:

| Provider | Layer 4 | Layer 7 |
| --- | --- | --- |
| AWS | Network Load Balancer (NLB) | Application Load Balancer (ALB) |
| Azure | Azure Load Balancer | Application Gateway |
| Google Cloud | Cloud Load Balancing (network load balancers) | Cloud Load Balancing (application load balancers) |

The names change. The idea does not.

## TLS termination

HTTPS traffic is encrypted. A Layer 7 load balancer must decrypt it to read
the path and headers. So you put the TLS certificate on the load balancer.
This is TLS termination. The load balancer decrypts the request, picks a
server, and forwards it.
The upside: you manage certificates in one place, not on every server. The
thing to remember: your app sees the load balancer as the client. The real
client IP usually arrives in a header such as `X-Forwarded-For`. If your logs
show the same private IP for every request, that is why.

Sketch a client, a load balancer, and three backend servers: trace what
happens when one backend fails its health check, and check why a path
rule like `/api` requires Layer 7 instead of Layer 4. Next, look at the
cloud firewall rules that control which traffic can reach those load
balancers and servers.

Prefer video? [How Load Balancers Work](https://www.youtube.com/watch?v=sCR3SAVdyCc) covers the same ideas.
