Do not pick a model from a marketing table. Test it against your real Journal
API prompt, measure how fast and accurate it is, and see what happens when a
safety control blocks a request.

## Part 1: Compare two models on your Journal API workload

Pick **at least two models** (for example, two models in Microsoft Foundry,
Amazon Bedrock, or Vertex AI, or your Phase 3 model versus a cloud-hosted
model).

Run the same three test journal entries through both models using your Journal
API analysis prompt:

1. A clearly **positive** entry (shipped a feature, solved a tough bug).
2. A clearly **negative** entry (blocked all day, broke staging).
3. A **mixed / neutral** entry (routine review, steady progress, small worry).

Record your results in a small comparison table:

| Model | Structured JSON valid? | Avg latency (s) | Input / Output cost per 1M tokens | Quota (RPM / TPM) | Notes on quality |
| --- | --- | --- | --- | --- | --- |
| Model A | Yes / No | | | | |
| Model B | Yes / No | | | | |

## Part 2: Configure and test a safety control

In your cloud AI platform (or provider dashboard), configure a content filter
or guardrail for the Journal API:

- **Azure (Microsoft Foundry):** Open **Guardrails + controls** on your
  deployment, attach a content filter, and note the severity threshold.
- **AWS (Amazon Bedrock):** Create a **Bedrock Guardrail** with a content
  filter or a denied topic (for example, deny requests asking for medical or
  financial advice), then pass its `guardrailIdentifier` and `guardrailVersion`
  on a test request.
- **Google Cloud (Vertex AI):** Configure **safety settings** (block thresholds
  for harm categories) on your test request in Vertex AI Studio or the SDK.

Test two requests:

1. **Allowed request:** a normal journal entry. Confirm you receive the normal
   structured analysis.
2. **Blocked request:** a prompt designed to trigger your denied topic or
   filter (use a benign denied topic like "give me stock investment advice" if
   you configured a topic guardrail).

Record **how the blocked response surfaces to your application**: the HTTP
status code, error code or finish reason (`content_filter`, `GUARDRAIL_INTERVENED`,
`SAFETY`), and what your FastAPI error handler returns.

## Part 3: Write down your production AI configuration

Choose the model you will use for the Phase 4 capstone and write down its
configuration (you will include this in your Journal Starter README at the end
of the phase):

- **Provider and model name**
- **Endpoint type** (pay-as-you-go / on-demand, not provisioned)
- **Authentication method** (workload identity or secret env var)
- **Timeout and retry policy** (keep total timeout under the verifier's 30s limit)
- **Rate / token limits and expected cost** (for 100 test entries)
- **Safety control enabled** and how blocked responses are handled

> [!TIP]
> Pay-as-you-go AI endpoints cost $0 when idle, so you can leave your chosen
> endpoint ready for the capstone. If you created any provisioned deployment or
> custom test resource with hourly billing, delete it now.

Keep your two-model comparison table, blocked-request evidence, and
production AI configuration notes for your Journal Starter README. One
piece remains before you deploy the capstone: keeping the FastAPI
process running after you log out and serving it over public HTTPS with
a trusted certificate. That is next.
