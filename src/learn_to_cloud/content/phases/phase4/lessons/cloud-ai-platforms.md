In Phase 3 you wired the Journal API to a live AI endpoint (such as OpenAI or
an OpenAI-compatible provider) using an API key in `.env`. In a cloud job,
teams rarely pass personal API keys around. They run AI models through their
cloud provider's AI platform so billing, IAM, quotas, logging, and safety
filters live in the same account as the rest of the infrastructure.

## What each cloud's AI platform gives you

| Provider | Platform | Auth options | Guardrails / safety | Official docs |
| --- | --- | --- | --- | --- |
| Azure | **Microsoft Foundry** (Azure AI Foundry / Azure OpenAI) | Entra ID / Managed Identity, or API key | Foundry Guardrails (content filters for hate, violence, self-harm, prompt shields) | [Microsoft Foundry](https://learn.microsoft.com/azure/foundry/what-is-foundry) · [Models](https://learn.microsoft.com/azure/foundry/concepts/foundry-models-overview) · [Guardrails](https://learn.microsoft.com/azure/foundry/guardrails/guardrails-overview) |
| AWS | **Amazon Bedrock** | IAM Role (SigV4), or Bedrock API keys | Bedrock Guardrails (denied topics, PII redaction, content filters) | [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html) · [Supported models](https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html) · [Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html) |
| Google Cloud | **Vertex AI** | Service Account (ADC / OAuth2) | Vertex AI Safety Filters & Model Armor | [Vertex AI](https://docs.cloud.google.com/vertex-ai/docs/start/introduction-unified-platform) · [Models](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models) · [Safety](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/safety-overview) |

## Five things to check before picking a production model

For the Journal API, `POST /entries/{id}/analyze` must return valid JSON
(`sentiment`, `summary`, `topics`) within **30 seconds**. Check these five
dimensions before you commit to a model:

1. **Structured output support:** Does the model reliably return JSON matching
   your schema, or do you get markdown fences and missing fields?
2. **Latency:** A fast, smaller model (like `gpt-4.1-mini`, `claude-3-5-haiku`,
   or `gemini-2.5-flash`) usually responds in 1–3 seconds and easily beats the
   30-second verifier timeout. A reasoning model may be slower and pricier than
   sentiment analysis needs.
3. **Token pricing:** Models bill separately per million input tokens and per
   million output tokens. Output tokens usually cost 3x–4x more than input.
4. **Quotas and rate limits:** Cloud AI endpoints enforce Requests Per Minute
   (RPM) and Tokens Per Minute (TPM). New accounts sometimes start with low
   quotas, so test before capstone submission.
5. **Consumption vs. provisioned billing:** Always use **pay-as-you-go
   (on-demand / consumption)** for learning. Provisioned throughput reserves
   capacity by the hour and costs hundreds or thousands of dollars a month.

> [!NOTE]
> For the Phase 4 capstone, you can **keep using your live Phase 3 AI
> endpoint** if you prefer, or migrate to Microsoft Foundry, Bedrock, or Vertex
> AI. Either satisfies the capstone as long as your deployed API calls a real
> live model and keeps credentials out of Git and logs.

## How safety controls affect your app code

When a cloud guardrail blocks a prompt or response, the API does not return
your `sentiment` JSON. It returns either an HTTP `400` / content-filter error
or a finish reason like `content_filter` / `SAFETY` with an empty body.

If your code blindly parses the response as JSON, a blocked request turns into
an ugly `500 Internal Server Error`. Knowing what a blocked response looks like
lets you return a clean error message and log the event safely.

## Check your understanding

Why is a smaller, fast model usually a better fit for `POST /entries/{id}/analyze`
than the largest reasoning model? What is the billing difference between
pay-as-you-go and provisioned throughput? What happens to your API if a
guardrail blocks a request and your code does not handle it?

You are done when you can name your cloud provider's AI platform and guardrail
feature, and list the five checks for choosing a production model.
