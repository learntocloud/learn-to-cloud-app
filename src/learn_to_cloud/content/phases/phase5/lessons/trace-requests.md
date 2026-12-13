We could put a timer at the top of the tracking route and log
the elapsed time before we return a result. What happens when
we raise an exception halfway through? What about the time FastAPI
spends on the request before it calls our function?

I would rather let FastAPI instrumentation handle the parts that
every route has in common. We can add our own measurements where
we need them.

**OpenTelemetry** gives us a common way to collect those measurements.
The **instrumentation** records them. An **exporter** sends them
somewhere we can look at them. For now, that is the Aspire Dashboard
on your computer.

## Start the dashboard

```bash
docker run --rm -d --name parcel-dashboard \
  -p 127.0.0.1:18888:18888 -p 127.0.0.1:4317:18889 \
  mcr.microsoft.com/dotnet/aspire-dashboard:latest
docker logs parcel-dashboard
```

Open the login link from the startup logs. Keep that link private.
Your browser uses port `18888`. Your app sends data to port `4317`
with the OpenTelemetry Protocol (OTLP).

## Instrument FastAPI

Run the API on your computer for this exercise. You do not need
the Kubernetes cluster.

```bash
cd ~/parcel-api
uv add opentelemetry-api opentelemetry-sdk opentelemetry-distro \
  opentelemetry-exporter-otlp-proto-grpc \
  opentelemetry-instrumentation-fastapi opentelemetry-instrumentation-logging
```

Set these variables in the terminal where you start the app:

```bash
export OTEL_SERVICE_NAME=parcel-api
export OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4317
export OTEL_EXPORTER_OTLP_PROTOCOL=grpc
export OTEL_TRACES_EXPORTER=otlp
export OTEL_METRICS_EXPORTER=otlp
export OTEL_LOGS_EXPORTER=otlp
export OTEL_METRIC_EXPORT_INTERVAL=5000
uv run opentelemetry-instrument uvicorn main:app --port 8000
```

`opentelemetry-instrument` sets up the Python SDK before Uvicorn
loads your app. It creates a `TracerProvider` for traces and a
`MeterProvider` for metrics. It uses `parcel-api` as the service
name. The metric export interval is 5,000 milliseconds.

You can also configure the SDK in Python. In that case, use
`FastAPIInstrumentor.instrument_app(app)` to instrument your routes.
Choose one method. Do not instrument the same app twice.

## Compare two requests

In another terminal, run:

```bash
curl -i http://127.0.0.1:8000/parcels/101
curl -i http://127.0.0.1:8000/parcels/999
```

Open **Traces** in the dashboard. Select `parcel-api`. Find both
requests. Open each trace. Check `http.route`, the response status,
and the duration. Both requests used the same route. Only one
found a package.

If you can open the dashboard but cannot find a single request,
check the port in `OTEL_EXPORTER_OTLP_ENDPOINT`. Opening the page
tells you port `18888` works. Your app sends data to `4317`.

Open the trace for package `101` again. How much of that time
did we spend looking up the package? We haven't given OpenTelemetry
a way to answer that yet.

Stop Uvicorn with `Ctrl+C`. Keep the terminal open. Keep the
dashboard running for the next exercise.

## Go deeper

- [OpenTelemetry Python SDK](https://opentelemetry.io/docs/languages/python/)
- [FastAPI instrumentation](https://opentelemetry-python-contrib.readthedocs.io/en/latest/instrumentation/fastapi/fastapi.html)
- [Aspire Dashboard](https://learn.microsoft.com/dotnet/aspire/fundamentals/dashboard/overview)
