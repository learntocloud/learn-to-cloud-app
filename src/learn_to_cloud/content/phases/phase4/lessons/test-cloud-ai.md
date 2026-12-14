Do not pick a model from a marketing table. Test it against your real Journal
API prompt, and see what happens when a safety control blocks a request.

## Part 1: Test a model on your Journal API workload

Pick one model in Microsoft Foundry, Amazon Bedrock, or Vertex AI. Run three
test journal entries through it with your Journal API analysis prompt:

1. A clearly **positive** entry (shipped a feature, solved a tough bug).
2. A clearly **negative** entry (blocked all day, broke staging).
3. A **mixed / neutral** entry (routine review, steady progress, small worry).

Record the results:

| Model | Structured JSON valid? | Avg latency (s) | Input / Output cost per 1M tokens | Quota (RPM / TPM) | Notes on quality |
| --- | --- | --- | --- | --- | --- |
| Your model | Yes / No | | | | |

If the results are weak, add a second model as a new row and compare.

## Part 2: Configure and test a safety control

Configure one content filter or guardrail on your provider:

- **Azure (Microsoft Foundry):** Open **Guardrails + controls** on your
  deployment, attach a content filter, and note the severity threshold.
- **AWS (Amazon Bedrock):** Create a **Bedrock Guardrail** with a denied topic
  (for example, financial advice). Pass its `guardrailIdentifier` and
  `guardrailVersion` on a test request.
- **Google Cloud (Vertex AI):** Set **safety settings** (block thresholds for
  harm categories) on a test request in Vertex AI Studio or the SDK.

Send two requests:

1. **Allowed:** a normal journal entry returns the normal structured analysis.
2. **Blocked:** a prompt that triggers your filter or denied topic (for
   example, "give me stock investment advice").

Record how the block reaches your application: the HTTP status code, the
error code or finish reason (`content_filter`, `GUARDRAIL_INTERVENED`,
`SAFETY`), and what your FastAPI error handler returns.

## Part 3: Write down your production AI configuration

Write down the configuration of your capstone model. You will add it to your
Journal Starter README at the end of the phase:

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

Keep your results table, blocked-request evidence, and production AI
configuration notes for your Journal Starter README. Next, keep the FastAPI
process running after you log out and serve it over public HTTPS with a
trusted certificate.
