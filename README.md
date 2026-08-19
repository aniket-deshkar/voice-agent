# Platform-Neutral AI Voice Appointment Assistant

A local-first FastAPI backend for outbound appointment-reminder voice agents. It keeps appointment state changes behind typed APIs, supports multiple voice platforms through adapters and normalized contracts, and uses OpenAI GPT-5.6 Luna (`gpt-5.6-luna`) as the default application LLM.

This is an independent personal educational project built with public technologies and generic requirements. It is not derived from an employer, client, or proprietary system.

## Problem Statement

Service teams spend time making repetitive reminder calls and manually recording confirmations, cancellations, callback requests, and rescheduling intent. Provider-specific code also makes a voice workflow expensive to migrate. This project separates four concerns:

- Voice transport and outbound-call initiation
- LLM inference
- Validated appointment operations
- Provider event ingestion and observability

The same domain and API contracts remain in place when the voice platform or LLM provider changes.

## Architecture

```mermaid
flowchart TD
    P["Voice platform"] -->|"normalized call contract"| API["FastAPI backend"]
    P -->|"agent messages"| AG["Agent endpoint"]
    P -->|"tool calls"| TOOLS["Appointment tools"]
    P -->|"normalized events"| WH["Webhook boundary"]
    API --> DB[("SQLite")]
    AG --> LLM["LLM adapter"]
    LLM --> OAI["GPT-5.6 Luna"]
    LLM -.-> ALT["Groq or local mock"]
    TOOLS --> DB
    WH --> DB
```

The backend includes three outbound voice adapters:

| Adapter | Purpose |
| --- | --- |
| `mock` | Credential-free local development and deterministic tests |
| `vapi` | Backward-compatible direct Vapi outbound calls |
| `http` | Normalized HTTP contract for another vendor API or a thin vendor gateway |

The HTTP adapter keeps vendor mapping and authentication outside the application domain. Adding a native adapter only requires implementing `VoiceProvider` and registering it in `build_voice_provider`; appointment services do not change.

## Key Features

- OpenAI Responses API adapter with `gpt-5.6-luna` as the default model
- Platform-neutral `POST /api/v1/agent/respond` endpoint
- `VoiceProvider` and `LLMProvider` contracts with configuration-based selection
- Credential-free mock voice and LLM providers
- Direct Vapi adapter retained for existing setups
- Generic HTTP outbound-call adapter for vendor gateways
- Normalized, idempotent webhook endpoint for any voice platform
- Existing Vapi webhook endpoint retained for backward compatibility
- Typed confirm, cancel, reschedule-request, and callback tools
- Async SQLAlchemy/SQLite persistence
- Optional Langfuse telemetry
- Unit and integration tests that make no paid API calls

## Repository Structure

```text
app/
  api/routes/       Agent, call, webhook, appointment, and tool endpoints
  core/             Settings, logging, and exceptions
  db/               SQLAlchemy models and session lifecycle
  domain/           Appointment and call state definitions
  integrations/     Voice-platform, OpenAI, Groq, Vapi, and telemetry adapters
  repositories/     Persistence operations
  schemas/          Public request and response contracts
  services/         Provider-independent business orchestration
tests/              Unit and integration tests
docs/               Technical design and editable Draw.io assets
```

## Default Model

The application LLM defaults to:

```dotenv
LLM_PROVIDER=openai
OPENAI_MODEL=gpt-5.6-luna
OPENAI_REASONING_EFFORT=low
```

`gpt-5.6-luna` is invoked through the OpenAI Responses API. The API key is read only from `OPENAI_API_KEY`; no secret is hard-coded.

The backend can build, start, and run its test suite without paid credentials. For a fully offline agent-response demo, set `LLM_PROVIDER=mock`. Selecting OpenAI without a key only raises a safe provider error when `/api/v1/agent/respond` is called.

## Quick Start

### Docker

```bash
cp .env.example .env
docker compose up --build
```

### Python

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\python -m pip install -e .
.venv\Scripts\uvicorn app.main:app --reload
```

Linux/macOS:

```bash
.venv/bin/python -m pip install -e .
.venv/bin/uvicorn app.main:app --reload
```

Open:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health: `http://localhost:8000/health`

## Configuration

### Core and voice platform

| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | Local SQLite | Async database URL |
| `VOICE_PROVIDER` | `mock` | `mock`, `vapi`, or `http` |
| `VOICE_PLATFORM_CALL_URL` | Empty | Normalized outbound endpoint used by the HTTP adapter |
| `VOICE_PLATFORM_API_KEY` | Empty | Optional bearer token for the HTTP adapter |
| `VOICE_WEBHOOK_SECRET` | Empty | Optional HMAC SHA-256 secret for normalized callbacks |
| `VAPI_API_KEY` | Empty | Direct Vapi adapter credential |
| `VAPI_ASSISTANT_ID` | Empty | Vapi assistant ID |
| `VAPI_PHONE_NUMBER_ID` | Empty | Vapi outbound number ID |
| `VAPI_WEBHOOK_SECRET` | Empty | Optional Vapi callback HMAC secret |

### LLM and observability

| Variable | Default | Description |
| --- | --- | --- |
| `LLM_PROVIDER` | `openai` | `openai`, `groq`, or `mock` |
| `OPENAI_API_KEY` | Empty | OpenAI API credential |
| `OPENAI_MODEL` | `gpt-5.6-luna` | OpenAI model ID |
| `OPENAI_REASONING_EFFORT` | `low` | Reasoning effort for latency-sensitive voice turns |
| `GROQ_API_KEY` | Empty | Optional Groq credential |
| `GROQ_MODEL` | `llama-3.1-8b-instant` | Optional Groq model |
| `LANGFUSE_*` | Empty | Optional Langfuse tracing configuration |

## Platform-Neutral Contracts

### Agent response

Voice platforms that can call a custom backend send the conversation to:

```http
POST /api/v1/agent/respond
Content-Type: application/json
```

```json
{
  "messages": [
    {"role": "system", "content": "You are an appointment reminder assistant."},
    {"role": "user", "content": "Please confirm my appointment."}
  ]
}
```

The response identifies the effective provider and model:

```json
{
  "data": {
    "content": "Your appointment is confirmed.",
    "provider": "openai",
    "model": "gpt-5.6-luna"
  },
  "meta": {"request_id": "00000000-0000-0000-0000-000000000000"}
}
```

### Outbound call

`POST /api/v1/calls` remains stable regardless of `VOICE_PROVIDER`. With `VOICE_PROVIDER=http`, the application sends this body to `VOICE_PLATFORM_CALL_URL`:

```json
{
  "customer_phone": "+15551234567",
  "customer_name": "Alex",
  "appointment_id": "<uuid>",
  "appointment_reference": "APT-DEMO-001",
  "appointment_type": "Vehicle Service",
  "scheduled_for": "2026-09-15T11:00:00+05:30"
}
```

The configured endpoint returns:

```json
{"call_id": "vendor-call-id"}
```

### Normalized webhook

Map a provider callback to:

```http
POST /api/v1/webhooks/platform/{provider}
Content-Type: application/json
X-Voice-Signature: <optional HMAC-SHA256 hex digest>
```

```json
{
  "event_id": "evt-123",
  "event_type": "call.status",
  "call_id": "vendor-call-id",
  "status": "in_progress"
}
```

Allowed statuses are `queued`, `initiated`, `in_progress`, `ended`, and `failed`. Event identity is scoped to the provider and stored idempotently.

## Connecting a Voice Platform

1. Configure the platform to use `POST /api/v1/agent/respond` for app-owned LLM turns when it supports a custom LLM/backend URL.
2. Register the appointment tool endpoints under `/api/v1/tools/appointments/{appointment_id}`.
3. Choose an outbound integration:
   - `VOICE_PROVIDER=vapi` for the included direct Vapi adapter.
   - `VOICE_PROVIDER=http` for a platform API or thin mapping gateway.
   - Implement `VoiceProvider` for a native adapter when the vendor needs a custom SDK or protocol.
4. Map provider status callbacks to `/api/v1/webhooks/platform/{provider}`.
5. Set `VOICE_WEBHOOK_SECRET` and sign the exact request body when the platform or gateway supports shared-secret HMAC validation.

This approach works with hosted voice platforms, SIP/telephony gateways, and self-hosted voice pipelines without placing vendor payloads inside appointment services.

## Vapi Backward Compatibility

Set:

```dotenv
VOICE_PROVIDER=vapi
VAPI_API_KEY=...
VAPI_ASSISTANT_ID=...
VAPI_PHONE_NUMBER_ID=...
```

Existing callbacks continue to use `POST /api/v1/webhooks/vapi`. Appointment tools and `app/prompts.py` are unchanged.

## API Example

Create a synthetic appointment:

```bash
curl -X POST http://localhost:8000/api/v1/appointments \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Alex",
    "customer_phone": "+15551234567",
    "appointment_type": "Vehicle Service",
    "scheduled_for": "2026-09-15T11:00:00+05:30",
    "reference": "APT-DEMO-001"
  }'
```

Start the outbound call with the returned appointment ID:

```bash
curl -X POST http://localhost:8000/api/v1/calls \
  -H "Content-Type: application/json" \
  -d '{"appointment_id": "<appointment-uuid>"}'
```

## Testing

The automated suite uses `httpx.MockTransport`, the local mock provider, and dependency overrides. It never contacts OpenAI, Vapi, Groq, Twilio, or another paid service.

```bash
python -m pytest -q
ruff check app tests
```

## Security

- Keep `.env` local and rotate any exposed key.
- Terminate public webhook traffic behind TLS.
- Configure HMAC verification for normalized and Vapi callbacks.
- Authenticate tool and agent endpoints before exposing them beyond a development environment.
- Do not log provider tokens, raw call audio, or unnecessary personal data.
- Keep database mutations in typed tools rather than free-form model output.

## Documentation

- [Technical design document](docs/Voice_AI_Appointment_Assistant_Technical_Design.docx)
- [Editable Draw.io diagrams](docs/architecture)
- [Rendered diagrams](docs/images)

The detailed design assets show the included Vapi reference integration. The contracts documented above are the current platform-neutral extension points.

## Cost and Local-First Operation

The default voice provider is the local mock, and all tests are credential-free. SQLite and Docker Compose require no cloud deployment. Real phone calls, hosted voice platforms, OpenAI, Groq, Twilio, Vapi, or managed Langfuse may incur usage charges under their current provider terms.

## License

MIT. See [LICENSE](LICENSE).
