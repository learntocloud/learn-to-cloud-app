Remember the Pod you deleted a few lessons ago? Imagine someone
opens a ticket this morning about a request that Pod handled
last night. Where would you look for the logs?

`kubectl logs` was useful while the Pod was around. If we want
to investigate that request today, we need a copy of the data
somewhere that outlives the Pod.

## Choose a destination

An OpenTelemetry **collector** receives data from your app. It can
send each signal to a different destination. Some providers also
let you export directly from the Python SDK.

| Provider | Traces | Metrics | Logs |
| --- | --- | --- | --- |
| Azure | Application Insights | Azure Monitor Metrics | Application Insights Logs |
| AWS | X-Ray | CloudWatch Metrics | CloudWatch Logs |
| Google Cloud | Cloud Trace | Cloud Monitoring | Cloud Logging |

Use the setup guide for your provider below. Connect the parcel
API to the cloud from your lab environment. You do not need to
create another Kubernetes cluster. Check ingestion costs first.

1. Choose an exporter or collector for each signal. Give it permission
   to write telemetry to your lab account.
2. Replace the local Aspire destination. Keep `parcel-api` as the
   service name. If your provider configures the SDK for you, remove
   the previous automatic setup before you start the app.
3. Start the app. Repeat the requests for packages `101` and `999`.
   Record the time in UTC.
4. Find a trace in the console. Check the `parcel.found` metric.
   Find the related log by trace ID.

I like to follow one request all the way through before I spend
time on a dashboard. If the trace shows up but the log never
does, start with the log exporter. You can have a working trace
exporter without ever sending a log to the cloud.

## Investigate the last hour

Open the query tool for your cloud. Set the time range to the last
hour. Filter by service name. Count requests by route and status.
For example, in Application Insights **Logs**, use KQL:

```kusto
requests
| where timestamp > ago(1h)
| where cloud_RoleName == "parcel-api"
| summarize hits=count(), p95_ms=percentile(duration, 95) by name, resultCode
```

On AWS, use CloudWatch Logs Insights for events and X-Ray for
request durations. On Google Cloud, filter events in Logs Explorer.
Use Metrics Explorer to graph request duration.

Find the failed lookup. Check for exceptions in the same time
window. Would a `404` for a package that does not exist justify
waking someone up?

## Make an alert useful

Create a dashboard with request count, server error rate, p95
duration, and recent exceptions. Choose a time window with traffic.
Compare the chart with the durations you recorded locally.

Create one alert for repeated server failures. For example, notify
yourself after five `5xx` responses in five minutes. Add a link
to the dashboard. Test the notification with your provider's test
feature. You do not need to break a live app.

## Would this alert have helped?

Think about the delay we added to `parcel.lookup`. Our successful
requests still returned `200`. We could have made the lookup take
ten seconds and our alert for `5xx` responses would have stayed quiet.

Write a short incident note about the slow lookup. Include the
symptom, the span that explained it, and the duration before and
after the fix. Describe an alert that would catch that particular
problem next time.

Stop the app and any lab collector. Keep the time range for the
next lesson. Remove practice alerts and paid resources when you
finish the cloud exercise.

## Go deeper

- [Azure Monitor](https://learn.microsoft.com/azure/azure-monitor/fundamentals/overview) and [Azure Monitor OpenTelemetry](https://learn.microsoft.com/azure/azure-monitor/app/opentelemetry-enable?tabs=python)
- [Amazon CloudWatch](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html) and [AWS Distro for OpenTelemetry](https://aws-otel.github.io/docs/getting-started/x-ray)
- [Cloud Monitoring](https://docs.cloud.google.com/monitoring/docs/monitoring-overview) and [Google Cloud OpenTelemetry](https://cloud.google.com/trace/docs/setup/python-ot)
