Every network service is a program that listens on a port. When a service
"is running but I can't reach it," the first question is simple: is it
actually listening, and on which address? You will use `ss` to answer that on
almost every server you debug, including in the networking lab.

These commands are for Linux. Use Ubuntu, native or WSL. On macOS, use
`lsof`, shown later.

## List what is listening

```bash
ss -lntup
```

Each flag does one job:

| Flag | Meaning |
| --- | --- |
| `-l` | Show only listening sockets. |
| `-n` | Show numbers, not names. You see `22`, not `ssh`. It is also faster. |
| `-t` | Include TCP. |
| `-u` | Include UDP. |
| `-p` | Show the process that owns each socket. |

I remember it as "lint up." You will type it a lot.

A line looks like this:

```output
Netid State  Recv-Q Send-Q Local Address:Port  Peer Address:Port Process
tcp   LISTEN 0      4096   0.0.0.0:22          0.0.0.0:*         users:(("sshd",pid=812,fd=3))
```

`Netid` is the protocol. `State` is `LISTEN` for TCP services waiting for
connections. UDP has no connections, so it shows `UNCONN`. `Process` shows
the program name and its process ID (`pid`).

The `Process` column is often empty. That is not a bug. Without `sudo`, `ss`
only shows process details for your own programs. Services such as `sshd` run
as other users. To see them, run:

```bash
sudo ss -lntup
```

## Read the local address

The `Local Address` column is the most important one. It tells you who can
reach the service.

| Local address | Who can connect |
| --- | --- |
| `0.0.0.0:22` | Anyone who can reach any IPv4 address on this machine. |
| `[::]:22` | The same, for IPv6. On Linux, often IPv4 too. |
| `127.0.0.1:8000` | Only programs on this same machine. |
| `10.0.1.5:5432` | Only traffic sent to that one address. |

`127.0.0.1` is the loopback address. Traffic to it never leaves the machine.
A service bound there is invisible to the rest of the network, no matter what
your firewall or security group says.

This is a classic lab bug. You start an app on a cloud VM. It works with
`curl localhost` on the VM. From your laptop, it times out or the connection
is refused. You open the security group, and it still fails. Then you run
`ss -lntup` and see `127.0.0.1:8000`. The app was never listening on the
network. The fix is in the app's config: bind to `0.0.0.0` or to the VM's
private IP.

## Try it

Open a second terminal and start a small web server bound to loopback:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Leave it running. In your first terminal, find it:

```bash
ss -lntup | grep 8000
ss -lnt 'sport = :8000'
```

The first command filters with `grep`. The second uses a filter built into
`ss`: `sport` means source port, which for a listener is its own port. You
see `LISTEN` on `127.0.0.1:8000`, and the process is `python3`. Now talk to
it:

```bash
curl -I http://127.0.0.1:8000
```

You get `HTTP/1.0 200 OK`, and the server terminal logs the request.

## See established connections

Drop `-l` to see connections that are open right now:

```bash
ss -tn
```

The `State` is now `ESTAB` for established. `Peer Address:Port` is the other
end. If you are connected over SSH, you will see your own laptop's IP and port
`22` on the local side. You might also see `SYN-SENT`, which means a
connection is still trying to open. Many of those to one address usually
means a firewall is dropping the traffic.

## lsof and netstat

`lsof` starts from the process side. It lists open files, and on Linux a
socket counts as a file:

```bash
lsof -i :8000
```

It shows the command, PID, user, and `TCP localhost:8000 (LISTEN)`. Add
`sudo` to see other users' processes. This also works on macOS, where `ss`
does not exist.

You will also see `netstat -lntup` in older guides. It gives similar output,
but it is a legacy tool. Many newer systems do not install it by default. Use
`ss` unless `netstat` is all you have.

Go back to the server terminal and press `Ctrl+C` to stop it. Run
`ss -lnt 'sport = :8000'` again. Only the header line is left.

Keep that `127.0.0.1` vs `0.0.0.0` bind check in mind whenever a service
works on the VM itself and refuses traffic from outside. With packets
and sockets verified, the next lessons move up to HTTP, status codes,
headers, and TLS.
