A Linux server sitting by itself cannot serve users or reach a database.
**Computer networking** is how machines find each other and exchange
data.

## Follow a request

Suppose you open a website in your browser. Your laptop connects to a
local network, such as your home Wi-Fi. A **router** forwards traffic
between that local network and the wider internet. More routers pass
the request along until it reaches the server, and the server sends a
response back.

The data travels in small chunks called **packets**. Each packet carries
source and destination addresses so routers know where to send it. The
receiving machine puts the packets back together into the original
message.

## Find the service

An **IP address** identifies an endpoint on a network, such as a server
or laptop. For example, `192.0.2.10` is an IPv4 address. A service can
have a private address inside a local network, or a public address that
the internet can reach when network rules allow it.

People type names instead of numbers. The **Domain Name System (DNS)**
looks up a name like `example.com` and returns records that can include
an IP address. Your browser then connects to that address. DNS only
finds the destination; it does not prove that the server is running or
reachable.

A **port** identifies a specific service on a machine. One server can
run a web server on port `443` and accept SSH logins on port `22` at
the same time. Network rules can allow or block traffic by IP address
and port.

## Use this when something breaks

Suppose a cloud website fails to load in your browser. Instead of
guessing, check one layer at a time:

1. Does the domain name resolve to the expected IP address?
2. Is the application running and listening on the expected port?
3. Do the firewall or network rules allow traffic to that address and
   port?

Each question rules out a different layer. If DNS returns the right IP
address but the page still times out, stop looking at DNS and check the
server and network rules next.

In Phase 2, you will inspect every step of this path with command-line
tools. Before that, you need a way to automate work instead of typing
every check by hand.

## Go deeper

This resource is optional:

- [What is DNS?](https://www.cloudflare.com/learning/dns/what-is-dns/)
