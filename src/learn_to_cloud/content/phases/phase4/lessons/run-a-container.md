There is a line in our Dockerfile that is easy to misread:
`EXPOSE 8000`. You might expect to start the container and open
`http://localhost:8000` in your browser.

Try to do that with two copies of the app. Which one should answer?

## Publish a port

Start the image you just built:

```bash
docker run -d --name north -e DEPOT=north \
  -p 127.0.0.1:8080:8000 parcel-api:v1
docker ps --filter name=north
docker logs north
```

`-d` runs the container in the background. `-e` sets an environment
variable for this container. Look for `Application startup complete`
in the logs.

Read the port mapping from left to right:

```text
127.0.0.1:8080     ->     8000
your computer             Uvicorn inside the container
```

Uvicorn listens on `0.0.0.0` inside the container so it can receive
traffic from Docker. Docker publishes the port on `127.0.0.1` so only
your computer can reach it.

```bash
curl -sS http://127.0.0.1:8080/health
```

```output
{"depot":"north"}
```

## Start a second copy

```bash
docker run -d --name south -e DEPOT=south \
  -p 127.0.0.1:8081:8000 parcel-api:v1
```

Wait for startup. Request `/health` on port `8081`. You should see
`south`. Both copies use port `8000` inside their own containers.
Only the ports on your computer have to differ.

## Find the problem

```bash
curl -i http://127.0.0.1:8080/parcels/999
docker logs north
docker stop north
curl -i http://127.0.0.1:8080/parcels/101
```

If you told me both requests failed, I would ask what you saw in
the terminal. That detail changes where I start looking.

The first request returns `404`. Find the matching request in the logs.
FastAPI got the request just fine. We asked for a package that does
not exist. The second request never made it to FastAPI.

| What you see | What to check first |
| --- | --- |
| Docker says the port is already in use. | Check the host port in `docker ps`. |
| The container disappears from `docker ps`. | Use `docker ps -a`. Read `docker logs north` for the startup error. |
| The API returns `404`. | Check the route and the package number. |

Remove the two practice containers. Keep the image.

```bash
docker rm north
docker stop south
docker rm south
```

We got two different answers from `/health` without changing a line of
Python. Keep that in mind when you decide where to put the database
address for your Journal API. Should changing databases require a build?

## Go deeper

- [Troubleshoot the Docker daemon](https://docs.docker.com/engine/daemon/troubleshoot/)
