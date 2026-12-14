In Phase 5, you sent traces, metrics, and application logs to your
cloud monitoring tool. Now imagine someone opens port `22` on your
firewall or creates a new IAM access key at 3 AM.

Your FastAPI logs will not say a word about it. Those changes
happen at the **control plane** (the cloud provider's own API),
not inside your application.

## Track who changed what with audit logs

Cloud **audit logs** record control-plane actions: who signed in,
which resource they created or modified, what parameters they
passed, and from which IP address.

| Provider | Audit log service | Default retention and export |
| --- | --- | --- |
| AWS | AWS CloudTrail | 90 days in Event History; create a Trail to S3 or CloudWatch Logs for long-term retention |
| Azure | Azure Activity Log | 90 days in Activity Log; add Diagnostic Settings to send to Log Analytics or Storage |
| Google Cloud | Cloud Audit Logs | Admin Activity logs kept 400 days by default; Data Access logs are opt-in |

Wait: what about reading a secret or querying a database? Those
are **data-plane** events. Most cloud providers do not log every
data-plane read by default because the volume can be huge. Turn on
data-plane audit logging selectively for sensitive resources like
your secrets vault.

Verify two things for your production account:

1. **Test an event.** Perform a safe action (such as restarting a
   VM or updating a tag) and confirm the event appears in the audit
   log with your identity and timestamp.
2. **Check retention.** Keep audit logs for at least 90 days so
   you can investigate an incident that started weeks earlier.

## Let managed detection read the logs

Reading raw audit logs by hand does not scale. Cloud **threat
detection** services analyze audit logs, DNS queries, and flow logs
to flag unusual logins, cryptomining, or credentials used from an
unexpected country.

| Provider | Threat detection / SIEM service |
| --- | --- |
| AWS | Amazon GuardDuty |
| Azure | Microsoft Sentinel (and Microsoft Defender for Cloud) |
| Google Cloud | Security Command Center |

> [!NOTE]
> These services often include a free tier or 30-day trial, then
> bill by log volume or resource count. Check pricing before you
> turn them on in a personal lab account, and disable paid tiers
> during cleanup.

## Build one alert that catches real changes

Audit logs do not help if nobody reads them until a month later.
You need an alert for high-risk changes that stays quiet during
normal traffic. If an alert fires fifty times a day, people mute
the channel.

### Pick a high-signal event

Start with one event where a single occurrence justifies checking
your account right away:

- A firewall or security group rule changed (especially opening a
  port to `0.0.0.0/0`)
- A root or subscription-owner sign-in
- Repeated failed SSH or console login attempts
- A secret read by an identity other than your API's workload
  identity

### Test alert logic locally first

Before you configure a cloud rule, practice separating signal from
noise on a small audit log. Save this as
`~/secure-lab/audit_events.jsonl`:

```json
{"timestamp": "2026-12-13T02:10:01Z", "actor": "api-workload", "action": "secrets.read", "target": "journal-db-url", "cidr": null}
{"timestamp": "2026-12-13T02:14:22Z", "actor": "admin@example.com", "action": "vm.list", "target": "prod-rg", "cidr": null}
{"timestamp": "2026-12-13T02:19:45Z", "actor": "temp-contractor", "action": "firewall.update", "target": "db-sg", "cidr": "0.0.0.0/0"}
{"timestamp": "2026-12-13T02:21:03Z", "actor": "unknown-user", "action": "secrets.read", "target": "journal-db-url", "cidr": null}
```

Save this filter as `~/secure-lab/alert_check.py`:

```python
import json
from pathlib import Path

ALLOWED_SECRET_READERS = {"api-workload"}

for line in Path("audit_events.jsonl").read_text(encoding="utf-8").splitlines():
    event = json.loads(line)
    if event["action"] == "firewall.update" and event["cidr"] == "0.0.0.0/0":
        print(
            f"ALERT [high]: public firewall rule by {event['actor']} on {event['target']} at {event['timestamp']}"
        )
    elif (
        event["action"] == "secrets.read"
        and event["actor"] not in ALLOWED_SECRET_READERS
    ):
        print(
            f"ALERT [high]: unexpected secret read by {event['actor']} on {event['target']} at {event['timestamp']}"
        )
```

Run it from `~/secure-lab`:

```bash
cd ~/secure-lab
uv run python alert_check.py
```

```output
ALERT [high]: public firewall rule by temp-contractor on db-sg at 2026-12-13T02:19:45Z
ALERT [high]: unexpected secret read by unknown-user on journal-db-url at 2026-12-13T02:21:03Z
```

The routine `secrets.read` from `api-workload` and the read-only
`vm.list` stayed quiet. Both risky events triggered an alert with
who acted, what changed, and when it happened.

### Create and test one alert in the cloud

Now build one real security alert in your cloud monitoring tool:

| Provider | Alerting service | Example trigger |
| --- | --- | --- |
| AWS | CloudWatch Alarms (with a CloudTrail metric filter) | `AuthorizeSecurityGroupIngress` or root login |
| Azure | Azure Monitor Activity Log Alert | `Microsoft.Network/networkSecurityGroups/securityRules/write` |
| Google Cloud | Cloud Monitoring Log-Based Alert | `SetIamPolicy` or firewall rule update in Cloud Audit Logs |

1. Create the alert rule targeting one security-relevant audit
   event.
2. Attach a notification channel you actually read (email, Slack,
   or webhook).
3. Trigger a safe test event (or use your provider's test
   notification feature) and confirm the alert arrives.

If the alert never arrives, check two things first: confirm the
notification channel subscription was verified (AWS SNS and Azure
Action Groups often require clicking a confirmation link), and
confirm the audit log is actually reaching the log destination your
alert queries.

An alert tells you something went wrong. What do you do in the
first ten minutes after it fires? That is what an incident response
runbook is for.

## Go deeper

- Audit logging: [Getting Started with AWS CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-tutorial.html), [Azure Activity Log](https://learn.microsoft.com/azure/azure-monitor/platform/activity-log), [Cloud Audit Logs Overview](https://docs.cloud.google.com/logging/docs/audit)
- Threat detection: [AWS GuardDuty](https://docs.aws.amazon.com/guardduty/latest/ug/what-is-guardduty.html), [Microsoft Sentinel](https://learn.microsoft.com/azure/sentinel/overview), [Security Command Center](https://docs.cloud.google.com/security-command-center/docs/security-command-center-overview)
- Alerting: [Getting Started with CloudWatch Alarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/example_cloudwatch_Scenario_GettingStarted_section.html), [Azure Monitor Alerts Overview](https://learn.microsoft.com/azure/azure-monitor/alerts/alerts-overview), [Cloud Monitoring Alerting Overview](https://docs.cloud.google.com/monitoring/alerts)
