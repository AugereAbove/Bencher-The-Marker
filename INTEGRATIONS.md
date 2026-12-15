# Integration status

## Ollama metadata discovery

Implemented: read-only discovery of a responding Ollama-compatible service's version,
model names, model digests and sizes. This does not discover an installed executable,
authenticate the service, negotiate model capabilities or run inference.

```text
python -m bencher discover ollama --report ollama-discovery.json
python -m bencher discover ollama --endpoint http://127.0.0.1:11434 --report ollama-discovery.json
```

The default endpoint is `http://127.0.0.1:11434`. Custom endpoints must use HTTP,
an explicit nonzero port, and exactly `127.0.0.1` or `[::1]` as the host. A trailing
slash is accepted. DNS hostnames including `localhost`, remote IPs, credentials,
path prefixes, queries and fragments are rejected before making a request.

Discovery sends exactly `GET /api/version` and `GET /api/tags` on a successful run.
It bypasses environment proxies, follows no redirects and sends no authorization
header. `OLLAMA_HOST` and credential variables do not select a different connection.
It does not load, pull, generate with, modify or delete models. Datasets, prompts,
responses and answer keys are never sent by this command.

Each response is capped at 2 MiB. There are at most 10,000 model entries. Socket
operations use a two-second timeout; this is not a total wall-clock deadline against
a service delivering data slowly. Invalid metadata, duplicate model names, HTTP
errors and socket failures invalidate discovery; no partial report is published.
An empty model list is valid. Known fields are validated, extra provider fields
are ignored and omitted from the report. Names are limited to 256 ASCII characters
from letters, digits, `.`, `_`, `/`, `:` and `-`; digests must have 64 hexadecimal
characters, and sizes must be nonnegative integers. No retries or compatibility
fallbacks are implemented.

The discovery report is a separate schema-1 document with `operation: discovery`,
`adapter: ollama`, endpoint/version/models under `metadata`, and a loopback transport
label. Its inference location is `unknown`; billing verification and execution
authorization are both `false`. Model names are not evidence of local execution.
A loopback service can itself proxy remote services. The report contains potentially
private model names and digests: review before sharing.

The destination must be a new path in an existing writable directory. Publication
uses the same exclusive report writer as evaluation. Exit codes are 0 on success
and 2 on discovery/filesystem failure. CLI errors omit raw provider responses and
the supplied endpoint. Tests use a local HTTP fixture, not an installed Ollama server.
Live-server compatibility has not been independently measured.

## Ollama model inspection

Implemented: targeted metadata inspection using `POST /api/show` with only the
requested model name. This is a metadata operation, not a generation request.

```text
python -m bencher inspect ollama --model namespace/custom:latest --report ollama-inspection.json
```

The optional `--endpoint` and transport restrictions are identical to discovery:
explicit HTTP loopback literals, no proxies, redirects, authorization headers,
retries or inference. Only one request is sent on a successful inspection. A
response must fit within 2 MiB; the two-second socket timeout is not a total deadline.

The separate schema-1 report has `operation: inspection` and records `endpoint`,
`requested_model`, `advertised_capabilities` and `remote_routing_reported` under
`metadata`. Missing capabilities become `null`; an explicitly empty list becomes
`[]`. Capabilities are sorted, unique ASCII identifiers of at most 64 characters
using letters, digits, `.`, `_` and `-`, with at most 128 entries. Unknown capability
identifiers are retained; they are provider claims, not negotiated or tested support.
Requested model names follow discovery's name restrictions and are not authenticated.

Nonempty `remote_host` or `remote_model` strings set `remote_routing_reported` to
`true`. Each optional routing field must be a string of at most 4096 characters.
The report omits their values, along with templates, system prompts, parameters and
all other provider fields. A `false` routing indicator does not establish local
execution. Inference location remains `unknown`; `capabilities_verified`,
`model_identity_verified`, `billing_verified` and `execution_authorized` are all
`false`. Model names and capabilities may still be sensitive: review before sharing.
Malformed metadata invalidates the whole operation. Exclusive publication and
sanitized CLI errors follow discovery's rules. Tests use an HTTP fixture; live
Ollama compatibility and capability correctness have not been independently measured.

## Documentation basis

Official documentation reviewed on 2026-12-14:

- [List models](https://docs.ollama.com/api/tags): model metadata fields.
- [Ollama API reference, version endpoint](https://github.com/ollama/ollama/blob/main/docs/api.md#version): `GET /api/version` and the version response.
- [API introduction](https://docs.ollama.com/api/introduction): local/cloud base URLs and cloud access through a local server.
- [Cloud](https://docs.ollama.com/cloud): cloud model execution through the app, CLI and local API.

Ollama's API is not strictly versioned. Recheck official documentation before extending
the integration. Discovery does not establish a billing model or authorize execution.
Future inference requires explicit billing provenance, capability negotiation,
timeouts/resource controls, automatic attempt capture and checkpointing.

Inspection was checked against the official
[show endpoint documentation](https://github.com/ollama/ollama/blob/main/docs/api.md#show-model-information)
and [API request/response definitions](https://github.com/ollama/ollama/blob/main/api/types.go)
on 2026-12-15, including `capabilities`, `remote_host` and `remote_model`.

## Other integrations

The CLI, local-inference, proprietary-API, OpenAI-compatible and custom-harness
integrations listed in ROADMAP.md remain planned. No other discovery adapters or
live execution adapters are implemented.
