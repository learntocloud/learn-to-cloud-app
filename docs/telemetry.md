# Telemetry

Use OpenTelemetry/Application Insights for request/dependency timing,
correlation, and unexpected exception diagnostics. Add application events for
meaningful actions and saved outcomes, not copies of SDK signals.
Completion events must describe committed outcomes, not attempted writes.

## Data boundaries

Telemetry explains what happened; the database holds submissions and feedback.
Use operation and attempt IDs for authorized investigation, not metric dimensions.
Do not deliberately attach credentials, cookies, submitted bodies, fetched
source, profile values, or model prompts/results to logs or spans.

Keep SQL parameter hiding and credential-query URL filters. Native exception
diagnostics remain useful and can contain public profile values or arbitrary
error text; do not promise universal redaction or add custom profile-exception
rewriting. Tokens, cookies, and credentials must remain protected.
Expected provider failures use bounded categories; do not suppress unrelated
programming errors or convert them into learner failures.

## Avoid duplicate instrumentation

Azure Monitor owns production FastAPI instrumentation; local OTLP configures
it explicitly. Both HTTP and background verification use the same API role and
pipeline. Do not replace the SDK setup merely to remove default ASGI spans.
See the shared
[`observability configuration`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/src/learn_to_cloud/core/observability.py).

Browser telemetry disables cookies and browser storage. HTMX hooks record page
views because SDK history tracking counts its replace/push navigation twice;
do not enable both mechanisms. Keep browser payload filtering in
[`frontend-telemetry.js`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/src/learn_to_cloud/static/js/frontend-telemetry.js).

## Page-view history

The workspace keeps most tables for 30 days and Application Insights tables
for 90 days. `AppPageViews` keeps raw page views for 730 days, so new
breakdowns can be computed later. The API also copies daily page-view counts
from frontend Application Insights into the `daily_page_views` table, which
keeps the history after Azure deletes the raw telemetry and backs the public
`/analytics` page. Each day has one total
row and the top values by page title, country, and referring site.

The copy runs every hour in one replica at a time. It re-reads the most recent
complete days and fills in any missing day from the last 89 days. It
never stores the current day. Set
`SITE_TRAFFIC__APPLICATION_INSIGHTS_RESOURCE_ID` to turn it on. The API
identity needs Monitoring Reader on the frontend resource. A failed copy writes
nothing and logs `site_traffic.copy_failed`; the next run tries again. See the
[`service`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/src/learn_to_cloud/services/site_traffic_service.py)
for the query.

## Reading time

The browser sends a `page.read` event with the page title, active seconds, and
the deepest 25% step of `<main>` that was visible. Time counts only while the
tab is visible and the reader has interacted in the last 60 seconds, up to
30 minutes. A read is sent when the tab is hidden, the page is left, or HTMX
navigates. One read can arrive in parts; the parts share a random `readId`
that belongs to that page view only. Do not add account, session, or
cross-page identifiers to this event.

The same copy job sums the parts of each read and writes the `daily_page_reads`
table: reads, reads that reached 100%, total active seconds, and the median per
read. Each day has one total row (empty `page`) and the top pages by reads.

## Changing signals

Preserve event names and fields consumed by alerts. Review changes together with
[`monitoring.tf`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/infra/monitoring.tf),
the [alert runbook](runbooks/alerts.md), and
[`telemetry contract tests`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/tests/test_telemetry_contracts.py).
Keep those executable contracts authoritative instead of maintaining a separate
field registry.
