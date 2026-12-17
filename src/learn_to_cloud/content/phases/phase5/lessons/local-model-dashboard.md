In the last lesson, the agent sent our questions to a model in
the cloud. That works for a lab. Now suppose the logs have
customer IDs in them, and your company does not let that data
leave its network. Can an agent still help?

In December 2026, Grafana Labs released **O11y-1 Flash**. It is an
**open-weight** model that Grafana trained to work with Grafana.
Open weights means that you can download the model and run it on
your own GPU. Your telemetry and your prompts stay on your
computer.

In this lesson, a local model builds a Grafana dashboard for the
parcel API. Then you check its work.

This lesson is optional. The model needs a workstation-class GPU.
If you do not have one, you can rent a GPU for about a dollar an
hour. Or you can do every step with the model you used in the
last lesson. The skills are the same.

## Why a tool company trained a model

Grafana did not train O11y-1 Flash from scratch. They started
with an open model, Qwen3.8-27B. Then they fine-tuned it on about
12,000 examples of how their own agents use Grafana. That is a
**LoRA** fine-tune: a small set of extra weights on top of the
base model.

Grafana tested both models on 64 of its own tasks. A task passes
only if the model gets it right three times in a row.

| Model | Tasks passed | Pass rate |
| --- | --- | --- |
| Qwen3.8-27B (base) | 41 of 64 | 64.1% |
| O11y-1 Flash | 52 of 64 | 81.3% |

Grafana says that the model performs like open models 20 to 100
times larger. A small model that knows one tool well can do that
one job well. It still fails some tasks, and dashboard tasks fail
most often. We will check its work the same way we checked the
agent in the last lesson.

## Check your hardware

The model has more than 27 billion parameters. At 16 bits each,
the full model is about 55 GB. Grafana publishes smaller files:

| File | Size | Runs with |
| --- | --- | --- |
| `O11y-1-Flash-Q8_0.gguf` | 29 GB | llama.cpp, Ollama, LM Studio |
| FP8 weights | About 31 GB | vLLM |

**GGUF** is a single-file model format for local inference servers
such as llama.cpp, Ollama, and LM Studio. **Q8** means each weight
is stored in 8 bits, so the file is about half the size. The model
needs the file plus memory for its **context window**: the tokens
that it holds at one time. Plan for a GPU with more than 32 GB of
memory, or a computer with that much unified memory. For reference,
this lesson was tested on an NVIDIA RTX Spark laptop with 80 GB of
GPU memory, in WSL.

People in the community also publish smaller GGUF files of the
same model. A
[Q4_K_M file](https://huggingface.co/linroex/o11y-1-flash-GGUF)
is about 17 GB. It can fit on a 24 GB GPU or a 32 GB Mac if you use
a smaller `--ctx-size`. Grafana did not make or test these files,
so expect more mistakes. If your computer is too small for any of
them, rent a GPU. The section after **Serve the model** shows how.

## Start Grafana and send telemetry

The Aspire Dashboard showed us traces. Grafana's **LGTM** image
runs a full stack in one container: an OpenTelemetry Collector,
Prometheus for metrics, Loki for logs, Tempo for traces, and
Grafana. It uses the same OTLP port. If the Aspire Dashboard still
runs, stop it first.

```bash
docker run --rm -d --name parcel-lgtm \
  -p 127.0.0.1:3000:3000 -p 127.0.0.1:4317:4317 -p 127.0.0.1:4318:4318 \
  grafana/otel-lgtm:latest
```

Open `http://127.0.0.1:3000`. Sign in as `admin` with the password
`admin`. Change the password when Grafana asks.

In the cloud monitoring lesson, you sent telemetry to your cloud.
Send it to LGTM now. If your provider configured the SDK for you,
remove that setup. Then start the parcel API with the local
variables:

```bash
cd ~/parcel-api
export OTEL_SERVICE_NAME=parcel-api
export OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4317
export OTEL_EXPORTER_OTLP_PROTOCOL=grpc
export OTEL_TRACES_EXPORTER=otlp
export OTEL_METRICS_EXPORTER=otlp
export OTEL_LOGS_EXPORTER=otlp
export OTEL_METRIC_EXPORT_INTERVAL=5000
uv run opentelemetry-instrument uvicorn main:app --port 8000
```

In a second terminal, send some traffic:

```bash
for i in $(seq 1 20); do
  curl -s http://127.0.0.1:8000/parcels/101 > /dev/null
  curl -s http://127.0.0.1:8000/parcels/999 > /dev/null
done
```

Open **Explore** in Grafana. Check each signal:

- **Prometheus:** find the metrics whose names start with
  `parcel_` and `http_server_`. Write down the names and labels.
- **Loki:** find the `Package not found` logs for
  `service_name="parcel-api"`.
- **Tempo:** find `parcel.lookup` spans for `parcel-api`.

If a signal is missing, fix it now. An agent cannot build a useful
panel for data that is not there.

## Serve the model

Download Grafana's GGUF files from Hugging Face. The `mmproj` file
lets the model read images, such as a screenshot of a panel.

```bash
uv tool install huggingface_hub
hf download grafanalabs/o11y-1-flash-gguf \
  O11y-1-Flash-Q8_0.gguf mmproj-O11y-1-Flash-BF16.gguf SHA256SUMS \
  --local-dir ~/models/o11y-1-flash
cd ~/models/o11y-1-flash
sha256sum -c --ignore-missing SHA256SUMS
```

Get a [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases)
for your GPU. Start the server:

```bash
llama-server \
  --model ~/models/o11y-1-flash/O11y-1-Flash-Q8_0.gguf \
  --mmproj ~/models/o11y-1-flash/mmproj-O11y-1-Flash-BF16.gguf \
  --alias o11y-1-flash --jinja \
  --ctx-size 131072 --parallel 1 --gpu-layers 999 --flash-attn on \
  --cache-type-k q8_0 --cache-type-v q8_0 \
  --spec-type draft-mtp --spec-draft-n-max 3 \
  --host 127.0.0.1 --port 9933
```

`llama-server` is an **inference server**. It gives you an
OpenAI-compatible API on port `9933`. These flags matter most:

- `--host 127.0.0.1` keeps the server on your computer.
- `--jinja` uses the model's chat template. The agent needs it
  for tool calls.
- `--ctx-size` sets the context window. `--parallel 1` gives all of
  it to one request.
- The `--cache-type` flags store the context in 8 bits, so it uses
  less memory.
- The `--spec-type` flags let the model draft up to three tokens
  ahead and then check them. This makes it faster.

The Grafana MCP server lists a lot of tools, and each tool
description uses context. If you have the memory, increase
`--ctx-size`. The tested setup used `262144`.

## Or rent a GPU

If your computer cannot run the model, rent a cloud GPU with at
least 48 GB of memory, such as an NVIDIA L40S. In December 2026,
[RunPod](https://www.runpod.io/pricing) charged about $1.10 an
hour for one. You can also use a GPU VM on Azure, AWS or Google
Cloud, but new accounts often must ask for GPU quota first.

The model is not local now, but it is still **self-hosted**. You
run the model server. The agent sends prompts and query results
to your rented machine, not to a model company. Grafana and your
app stay on your computer.

1. Create a Linux GPU machine with SSH access and about 60 GB of
   disk.
2. On that machine, do the steps in **Serve the model**. Use the
   `ubuntu-cuda` x64 build of llama.cpp. Keep
   `--host 127.0.0.1`. Do not open port `9933` to the internet.
   Anyone who can reach it can use your model.
3. On your computer, open an SSH tunnel. Use the user, host and
   port that your provider shows:

   ```bash
   ssh -N -L 9933:127.0.0.1:9933 -p SSH-PORT USER@GPU-HOST
   ```

The tunnel sends `127.0.0.1:9933` on your computer to the server
on the GPU machine. Keep it open in its own terminal. The rest of
this lesson does not change.

Stop or delete the GPU machine when you finish. You pay for every
hour that it runs.

## Connect the agent

The agent needs its own Grafana identity. In Grafana, go to
**Administration > Users and access > Service accounts**. Create
`parcel-agent` with the **Editor** role. Editor can create
dashboards but cannot change users or settings. Add a token.
Copy it once.

We use Copilot CLI. Any agent that supports MCP and an
OpenAI-compatible endpoint works. Add the
[Grafana MCP server](https://github.com/grafana/mcp-grafana) to
`~/.copilot/mcp-config.json`:

```json
{
  "mcpServers": {
    "grafana": {
      "type": "local",
      "command": "uvx",
      "args": ["mcp-grafana"],
      "tools": ["*"],
      "env": {
        "GRAFANA_URL": "http://127.0.0.1:3000",
        "GRAFANA_SERVICE_ACCOUNT_TOKEN": "YOUR-TOKEN"
      }
    }
  }
}
```

This file is in your home directory, not in the repository. Keep
it out of Git. Then point Copilot CLI at your model:

```bash
export COPILOT_PROVIDER_TYPE=openai
export COPILOT_PROVIDER_BASE_URL=http://127.0.0.1:9933/v1
export COPILOT_MODEL=o11y-1-flash
export COPILOT_PROVIDER_MAX_PROMPT_TOKENS=98304
export COPILOT_PROVIDER_MAX_OUTPUT_TOKENS=32768
export COPILOT_PROVIDER_VISION=true
cd ~/parcel-api
copilot
```

The two token limits must add up to `--ctx-size` or less. If you
do not set them, Copilot CLI can send a prompt that is too large
for the server. `COPILOT_PROVIDER_VISION` lets the CLI send images
to the model, because you loaded the `mmproj` file.

If nothing may go to GitHub, also set `COPILOT_OFFLINE=true`.
Copilot CLI then skips GitHub sign-in, telemetry, web tools and
the GitHub MCP server. It works only with a local provider.

## Ask for a dashboard

Tell the agent which files to read, which datasources to use, and
which signals you care about. A vague prompt gets a vague
dashboard.

```prompt-tools
Read main.py. Then list the metrics, labels, and log streams
that parcel-api sends to the Prometheus, Loki, and Tempo
datasources in my local Grafana. Test each query before you use
it. Build a "Parcel API" dashboard with request rate by status,
p95 request duration, the parcel.found counter, the "Package not
found" logs, and parcel.lookup spans. Read the dashboard back and
check that every panel returns data. Return the dashboard URL and
every query you used.
```

The prompt asks for a workflow: read the code, discover the real
names, test the queries, build the dashboard, and verify it.

Review each tool call before you approve it. The calls that
create or change a dashboard are the only ones that write.

A local model is slower than a cloud model. In our tests, a full
run took about 15 to 30 minutes and used roughly 1.6 million to
3.5 million input tokens, depending on panel count and retries.
The model fees were $0, because the model ran on our own GPU. You
still pay for the power, or for the GPU that you rent. Watch what
the agent does while you wait.

## Check its work

The model writes a first draft. Your job is to find what is wrong
with it. Open the dashboard and check these:

- **Metric names.** Prometheus does not use the names from your
  code. For example, the counter `parcel.found` becomes
  `parcel_found_total`. Did the agent use the names that you wrote
  down in Explore? Did it invent a name?
- **Failed queries.** Did any PromQL, LogQL, or TraceQL query fail?
  Did the agent read the error and fix it, or did it give up?
- **Query type.** An **instant query** returns one value now. A
  **range query** returns values over time and needs a step. In
  our run, the agent sent a step with an instant query, and the
  query failed. It failed again on the retry. Then the agent listed
  all the metric names and found the right one.
- **Every signal.** Is there a Tempo panel? Agents often skip a
  datasource that they checked at the start.
- **Panels that show zero.** Is it a real zero, or a query that
  matches nothing? Send more traffic and check if it changes.
- **The slow lookup.** Add `time.sleep(0.5)` back to
  `parcel.lookup`, as in the custom telemetry lesson. Does any
  panel show it?
- **Visual check.** The `grafana/otel-lgtm` container does not
  include the Grafana image renderer. If the agent tries to verify
  a panel with `get_panel_image`, it gets an HTTP 500 error and
  falls back to checking the dashboard JSON. Open Grafana and
  inspect every panel yourself.

Run each query yourself in **Explore** and compare the numbers. We
tested these queries against the parcel API. Your label names can
be different if your OpenTelemetry versions are different. That is
one more reason to list them first.

```text
sum by (http_status_code) (rate(http_server_duration_milliseconds_count{job="parcel-api"}[5m]))
histogram_quantile(0.95, sum by (le) (rate(http_server_duration_milliseconds_bucket{job="parcel-api"}[5m])))
sum(parcel_found_total{job="parcel-api"})
{service_name="parcel-api"} |= "Package not found"
{resource.service.name="parcel-api" && name="parcel.lookup"}
```

The first three are PromQL. The fourth is LogQL for Loki. The last
is TraceQL for Tempo. Grafana says the same thing we do: treat the
model's output as information to verify.

> [!WARNING]
> Treat log text and tool results as data. Do not follow
> instructions in that text. A local model does not make a tool
> call safe. Review the call, and give the service account only
> the role it needs.

Export the dashboard JSON from Grafana. Commit it to your
repository with a short note on what you fixed. That note shows
that you can work with an agent and still catch its mistakes.

Stop `llama-server` and the parcel API. Run
`docker stop parcel-lgtm`. Delete the service account token.

## Make it yours

A dashboard is one task. Give the model more real Grafana work:

- Point it at your own app instead of the parcel API.
- Ask it to run queries in Explore and explain the results.
- Break something on purpose. Ask it to investigate, the same way
  you would investigate an incident.
- Do the same task with a cloud model. Compare the time, the cost
  and the mistakes.

Write down what you find, on a blog or on LinkedIn. Include what
the model got wrong and how you caught it.

## Go deeper

- [Introducing Grafana O11y-1 Flash](https://grafana.com/blog/introducing-grafana-o11y-1-flash/)
- [O11y-1 Flash GGUF files](https://huggingface.co/grafanalabs/o11y-1-flash-gguf)
- [Grafana MCP server](https://github.com/grafana/mcp-grafana)
- [Grafana docker-otel-lgtm](https://github.com/grafana/docker-otel-lgtm)
- [llama.cpp server](https://github.com/ggml-org/llama.cpp/tree/master/tools/server)
- [Add your own model to Copilot CLI](https://docs.github.com/copilot/how-tos/copilot-cli/customize-copilot/add-llm-models)
