A customer tells you the tracking page takes five seconds to load.
You check the logs. Every request returned `200`. You try it
yourself. The page loads almost immediately.

I would be careful about closing that ticket. So far we know
the requests succeeded and the page was fast for one person. We
still have no idea how long the customer waited.

## Start with a measurement

A **metric** records a measurement over time. For an API, start
with three questions:

| Question | Metric |
| --- | --- |
| How much traffic did we get? | Request count |
| How often did the server fail? | Percentage of requests with a `5xx` response |
| How long did people wait? | Request duration |

Suppose 90 requests took 100 milliseconds each. The other 10 took
5 seconds each. The average was 590 milliseconds.

An average of less than a second sounds pretty good. Now imagine
trying to explain that to one of the ten people who waited five
seconds.

The **95th percentile**, or **p95**, tells you the duration at or
below which 95% of requests finished. In this example, p95 is five
seconds.

## Follow one request

A **trace** follows one request through your app. Each **span**
records the start and end of one operation. A span can contain
other spans.

```text
GET /parcels/{number}                     5,000 ms
  Read the package record                    12 ms
  Ask the shipping company for an update  4,950 ms
```

Where would you look first? A faster database query could save
at most 12 milliseconds on this request.

## Find the event

In Phase 3, you used a **log** to record an event. A trace ID lets
you find the events for one request among thousands of others.
Look for a message from the shipping client with the same trace ID.
Did it have to retry?

Metrics, traces, and logs are **telemetry**. Monitoring tells you
when a measurement crosses a threshold you set. Observability lets
you ask new questions about what happened after you get the alert.

## Back to the ticket

What would you tell the customer now? You know how often the
slowdown happened. You can even point to the operation that took
almost five seconds on one request. What you still need to find
out is why that call took so long.

That is a much smaller problem to investigate than "the page is slow."

## Go deeper

- [Monitoring and observability](https://www.ibm.com/think/topics/observability-vs-monitoring)
- [What is OpenTelemetry?](https://opentelemetry.io/docs/what-is-opentelemetry/)
- [OpenTelemetry signals](https://opentelemetry.io/docs/concepts/signals/)
