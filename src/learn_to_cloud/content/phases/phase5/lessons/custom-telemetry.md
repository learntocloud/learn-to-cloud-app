Our package lookup is a single line of Python. On your computer,
it probably takes longer to read that line than to run it.

That makes for a pretty boring trace. So we are going to make
the lookup slow on purpose. Before we fix it, I want you to be
able to point to the half second we added.

## Add a span around the lookup

Open `~/parcel-api/main.py`. Add these imports at the top:

```python
import logging
import time

from opentelemetry import metrics, trace
```

Add these lines after the `parcels` dictionary:

```python
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
tracer = trace.get_tracer(__name__)
meter = metrics.get_meter(__name__)
found = meter.create_counter("parcel.found")
```

Replace the `track` route, including its decorator:

```python
@app.get("/parcels/{number}")
def track(number: int):
    with tracer.start_as_current_span("parcel.lookup"):
        time.sleep(0.5)
        status = parcels.get(number)
        if status is None:
            logger.info("Package not found")
            raise HTTPException(status_code=404, detail="Parcel not found")
        found.add(1)
        logger.info("Package found")
        return {"status": status}
```

`time.sleep(0.5)` makes the lookup take half a second. You will
remove it shortly. The `with` block starts a span inside the HTTP
request span. The block ends the span even if the lookup fails.

Notice where we put `found.add(1)`. Move it above the `if` statement
and we count every lookup. Leave it where it is and we only count
the times we found a package. One line changes what that number
means.

## Predict the result

In the terminal that still has the OpenTelemetry settings, run:

```bash
uv run opentelemetry-instrument uvicorn main:app --port 8000
```

We are about to ask for the same package twice and a package that
does not exist once. Before you run the commands, write down how
many lookup spans you expect. What should the counter say?

In a second terminal, send three requests:

```bash
curl -i http://127.0.0.1:8000/parcels/101
curl -i http://127.0.0.1:8000/parcels/999
curl -i http://127.0.0.1:8000/parcels/101
```

1. Open **Traces**. Find `parcel.lookup` inside one of the requests.
   Compare the duration of the lookup with the whole request.
2. Open **Structured Logs**. Find `Package not found`. Follow its
   trace ID back to the request. Check the response status.
3. Wait for the next metric export. Open **Metrics**. Find
   `parcel.found`. It should increase by two.

Keep package numbers out of metric labels. Each distinct value
creates a new time series. For the Journal API, keep journal text,
credentials, and AI prompts out of all three signals.

## Check the fix

Stop Uvicorn. Remove `time.sleep(0.5)` and the `time` import.
Start the app again. Request package `101`. Compare the duration
of the new span with the first one.

Record the two durations. Stop Uvicorn. Run `docker stop parcel-dashboard`.
Run `uv run pytest -q` again.

When we tested this, both tests passed with the delay. They also
passed after we removed it. Go back to `test_main.py` and look
at what we actually asked `pytest` to check. Would either test
have caught a five second delay?
