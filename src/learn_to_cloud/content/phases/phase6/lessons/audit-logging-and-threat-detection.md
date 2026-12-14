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

When you configure audit logging for a production app, verify two
things:

1. **Test an event.** Perform a safe action (such as restarting a
   VM or updating a tag) and confirm the event appears in the audit
   log with your identity and timestamp.
2. **Check retention.** Keep audit logs for at least 90 days so
   you can investigate an incident that started weeks earlier.

## Add managed threat detection

Reading raw audit logs by hand does not scale. Cloud **threat
detection** services analyze audit logs, DNS queries, and network
flow logs automatically to flag suspicious behavior such as
unusual logins, cryptomining activity, or credentials used from an
unexpected country.

| Provider | Threat detection / SIEM service |
| --- | --- |
| AWS | Amazon GuardDuty |
| Azure | Microsoft Sentinel (and Microsoft Defender for Cloud) |
| Google Cloud | Security Command Center |

> [!NOTE]
> Managed threat detection services often include a free tier or
> 30-day trial, then bill by log volume or resource count. Check
> pricing before turning them on in a personal lab account, and
> disable paid tiers during cleanup.

Audit logs tell you what happened after the fact. Next, we will
wire a security alert so you find out when a risky change happens
right away.

## Go deeper

- Audit logging: [Getting Started with AWS CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-tutorial.html), [Azure Activity Log](https://learn.microsoft.com/azure/azure-monitor/platform/activity-log), [Cloud Audit Logs Overview](https://docs.cloud.google.com/logging/docs/audit)
- Threat detection: [AWS GuardDuty](https://docs.aws.amazon.com/guardduty/latest/ug/what-is-guardduty.html), [Microsoft Sentinel](https://learn.microsoft.com/azure/sentinel/overview), [Security Command Center](https://docs.cloud.google.com/security-command-center/docs/security-command-center-overview)
