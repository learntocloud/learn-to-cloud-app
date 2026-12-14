TLS is what puts the "S" in HTTPS. It protects traffic between a client and a
server so nobody in the middle can read or change it. In the cloud, you will
set up certificates, renew them, and debug them when they break. It helps to
know what is actually going on.

## What TLS guarantees

TLS gives you three things. Each one blocks a different attack.

| Guarantee | What it means | What it stops |
| --- | --- | --- |
| Encryption | Only the two ends can read the data. | Someone on the Wi-Fi reading your password. |
| Integrity | Any change to the data in transit is detected. | A proxy quietly injecting content. |
| Authentication | The client checks that the server is who it claims to be. | A fake server pretending to be your bank. |

People focus on encryption. Authentication matters just as much. Encrypting
your traffic to an attacker's server does not help you.

SSL is the old name. SSL 2.0 and 3.0 are broken and retired. Everything today
is TLS 1.2 or TLS 1.3, but people still say "SSL certificate." Same thing.

## Certificates and chains

A certificate is a public document that says "this public key belongs to
`example.com`." It lists the domain names it covers, who issued it, and the
dates it is valid.

A certificate authority (CA) is an organization that signs certificates after
it checks that you control the domain. Your operating system and browser ship
with a trust store: a list of root CA certificates they trust. On Ubuntu it
lives under `/etc/ssl/certs/`.

Roots rarely sign server certificates directly. They sign an intermediate,
and the intermediate signs your certificate. That is the chain:

```text
Root CA            (in your trust store)
  └── Intermediate CA   (sent by the server)
        └── example.com   (sent by the server)
```

The client walks the chain up to a root it already trusts. If a link is
missing, or a name or date does not match, the connection fails. A server that
forgets to send the intermediate is one of the most common TLS bugs.

## The handshake

Before any HTTP is sent, the client and server agree on keys. Here is TLS 1.3,
simplified:

```text
Client                                        Server
  │ ClientHello: TLS versions, ciphers,          │
  │   key share, SNI = example.com  ───────────> │
  │                                              │
  │ <─────────── ServerHello: chosen cipher,     │
  │              key share                       │
  │ <─────────── (encrypted from here)           │
  │              certificate chain,              │
  │              proof it holds the private key, │
  │              Finished                        │
  │                                              │
  │ Client checks chain, name, and dates         │
  │ Finished ──────────────────────────────────> │
  │                                              │
  │ <══════════ encrypted HTTP ════════════════> │
```

Both sides use the key shares to compute the same secret without ever sending
it. TLS 1.3 does all this in one round trip.

SNI (Server Name Indication) is the domain name the client puts in the
`ClientHello`. One IP address often hosts many sites. SNI tells the server
which certificate to send. If SNI is missing or wrong, you get the wrong
certificate and a name mismatch error.

## Expiry and managed certificates

Certificates expire on purpose. Public ones last months, not years. Expired
certificates have taken down real production sites, so automate renewal.

Let's Encrypt is a free CA that issues short-lived certificates to tools that
renew them automatically. Cloud providers offer managed certificates for their
load balancers, CDNs, and app services. They issue and renew for you. Use them
when you can. Fewer certificates to babysit means fewer 2 a.m. pages.

## Inspect TLS yourself

Look at a real certificate:

```bash
openssl s_client -connect example.com:443 -servername example.com </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```

`s_client` opens a TLS connection. `-servername` sends SNI. `</dev/null` closes
the connection right away. `openssl x509` prints the subject (who the cert is
for), the issuer (which CA signed it), and `notBefore` and `notAfter` dates.

Now watch curl do the handshake:

```bash
curl -vI https://example.com 2>&1 | grep -E '^\* (SSL|TLS|ALPN|Server certificate| +(subject|issuer|expire))'
```

Find the `TLSv1.3` handshake lines, `SSL connection using TLSv1.3`, and the
certificate's subject, issuer, and expire date.

Now see a failure:

```bash
curl https://expired.badssl.com
```

curl refuses with error `(60)` and says the certificate has expired. That is
TLS doing its job.

> [!WARNING]
> You will see advice to "fix" this with `curl -k`. That flag turns off
> certificate checks. You keep encryption but lose authentication, so you
> could be talking to anyone. Fix the certificate instead. Never put `-k` in a
> script.

Notice what `openssl s_client` and `curl -vI` just proved: you can
verify a certificate's subject, issuer, expiry date, and SNI routing
directly from the terminal. Next, pull the rest of `curl`'s flags
together so you can send JSON, follow redirects, and time each phase of
a slow request.

Prefer video? [SSL, TLS, HTTPS Explained](https://www.youtube.com/watch?v=j9QmMEWmcfo) covers the same ideas.
