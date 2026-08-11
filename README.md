# AI Voice Appointment Assistant

An outbound AI voice assistant for generic appointment reminders. It can confirm, cancel, capture a rescheduling request, or arrange a human callback while keeping appointment state changes inside a typed FastAPI backend.

This repository is an independent personal educational project created to demonstrate voice AI, backend architecture, API integration, observability, and software-engineering concepts using publicly available technologies. Its use case, architecture, data models, prompts, workflows, and implementation are designed specifically for this repository and are not derived from proprietary employer or client systems.

## Problem Statement

Service teams spend substantial time making repetitive appointment-reminder calls and manually recording confirmations, cancellations, callback requests, and rescheduling intent. Missed calls and inconsistent updates can leave appointment records unreliable, while an unconstrained voice model may make unauthorized promises or change data incorrectly. This project addresses that problem with a guarded voice workflow in which conversation handling is separated from typed, validated appointment state changes.


## Overview

The application is a local-first modular monolith. Vapi orchestrates voice conversations and telephony integration can be supplied through Twilio. FastAPI owns appointment rules, durable local records, voice-tool endpoints, provider callbacks, and observability boundaries.

## Architecture

```text
User <-> Twilio <-> Vapi Voice Agent <-> Groq
                          |
                          v
                    FastAPI Backend <-> SQLite
                          |
                          v
                       Langfuse
```

The full editable and rendered diagrams are in [docs/architecture](docs/architecture) and [docs/images](docs/images).

## Features

- Outbound appointment-reminder call initiation through a dedicated Vapi adapter
- Appointment confirmation, cancellation, rescheduling-request, and human-callback transitions
- Typed REST APIs with Swagger UI and ReDoc
- SQLite persistence through SQLAlchemy's async interface
- Vapi webhook validation, provider-event mapping, and duplicate-event protection
- Vapi, Groq, and Langfuse integration boundaries
- Structured application logging and request IDs
- System prompt and tool endpoints that keep database writes out of the LLM
- Unit and integration tests for key domain and API paths

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python 3.12+ / FastAPI | Typed async backend and OpenAPI API surface |
| SQLAlchemy / SQLite | Local persistence |
| Vapi | Voice-agent and outbound-call orchestration |
| Twilio | Telephony number integration when configured in Vapi |
| Groq | Isolated app-owned LLM access |
| Langfuse | Best-effort LLM and call observability |
| Docker Compose | Minimal local runtime |

## Repository Structure

```text
app/
  api/routes/       HTTP routes and voice-tool endpoints
  core/             settings, logging, exceptions
  db/               SQLAlchemy models and session lifecycle
  domain/           appointment and call state definitions
  integrations/     Vapi, Groq, Langfuse adapters
  repositories/     persistence operations
  services/         business orchestration
tests/              unit and integration tests
docs/               technical design, editable Draw.io files, PNG diagrams
```

## How It Works

1. An API client creates an appointment using synthetic customer data.
2. `POST /api/v1/calls` creates a local call record and asks Vapi to place an outbound call.
3. Vapi receives appointment variables and conducts the configured conversation.
4. Vapi tools invoke FastAPI-owned endpoints to read or update the appointment.
5. The appointment service validates its state transition before SQLite is changed.
6. Vapi callbacks update the local call lifecycle, and Langfuse receives non-sensitive operational trace metadata when configured.

## Voice Call Flow

The configured assistant identifies itself as automated and asks whether the appointment should be confirmed. It may only:

- Remind a customer about a configured appointment
- Confirm or cancel it
- Capture a rescheduling request without inventing open times
- Request a human callback
- Answer configured appointment details

It must not collect payment details, give medical advice, enter financial conversations, or claim to be human.

## Prerequisites

- Docker Desktop with Docker Compose, or Python 3.12+
- A Vapi account and outbound-capable phone-number configuration
- Twilio credentials only when they are required by the selected Vapi telephony configuration
- Optional Groq and Langfuse accounts for their respective integrations

## Local Setup

```bash
cp .env.example .env
```

Populate `.env` with your own credentials. Never commit this file.

For a Python workflow:

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -e .
.venv\Scripts\uvicorn app.main:app --reload
```

## Environment Variables

| Variable | Description |
| --- | --- |
| `DATABASE_URL` | Async SQLite URL; defaults to a local `data/` database |
| `VAPI_API_KEY` | Vapi API key for outbound call creation |
| `VAPI_ASSISTANT_ID` | Vapi assistant configured with the supplied guardrails and tools |
| `VAPI_PHONE_NUMBER_ID` | Vapi outbound phone-number identifier |
| `VAPI_WEBHOOK_SECRET` | Shared secret used to validate callbacks when configured |
| `TWILIO_*` | Credentials and number for Vapi's selected Twilio telephony integration |
| `GROQ_API_KEY`, `GROQ_MODEL` | Groq adapter configuration |
| `LANGFUSE_*` | Optional Langfuse tracing configuration |

## Docker Setup

```bash
docker compose up --build
```

The Compose profile runs only the API container and a named SQLite volume. Vapi, Twilio, Groq, and Langfuse remain external services. No Kubernetes, queues, caches, or additional database servers are required.

## Running the Application

After startup, open:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health: `http://localhost:8000/health`

## API Usage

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

Initiate a call with the returned appointment ID:

```bash
curl -X POST http://localhost:8000/api/v1/calls \
  -H "Content-Type: application/json" \
  -d '{"appointment_id": "<appointment-uuid>"}'
```

Success responses have `data` and `meta.request_id`. Errors use a stable code and a safe message.

## Configuring Vapi

1. Create an assistant in Vapi and use `app/prompts.py` as the system-prompt source.
2. Configure outbound telephony and set its assistant and phone-number IDs in `.env`.
3. Define server tools for appointment lookup and the following FastAPI endpoints: confirm, cancel, reschedule, and callback under `/api/v1/tools/appointments/{appointment_id}`.
4. Configure the Vapi webhook URL as `https://<public-tunnel>/api/v1/webhooks/vapi`.
5. If a webhook secret is configured, send the HMAC SHA-256 hexadecimal signature in `X-Vapi-Signature`.

## Configuring Twilio

Use Twilio only for the Vapi telephony configuration that supplies your outbound calling number. The backend does not make duplicate direct-Twilio call requests. Store any required Twilio values in `.env`.

## Configuring Groq

Set `GROQ_API_KEY` and a supported `GROQ_MODEL`. The Groq adapter isolates the Chat Completions HTTP integration, model selection, timeouts, and provider errors. Vapi may also use a model configured in its own console; do not expose Groq credentials in prompts or client-side code.

## Configuring Langfuse

Set `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_HOST`. Verify traces in the Langfuse project after a call request. Application functionality continues if telemetry is unavailable. Traces should use operational IDs and avoid secrets or unnecessary personal data.

## Testing

```bash
.venv\Scripts\python -m pytest -q
.venv\Scripts\ruff check app tests
```

Manual test guide:

1. Start the API with Docker Compose and verify `/health`.
2. Create an appointment using synthetic data.
3. Initiate a call after configuring Vapi and its telephony number.
4. Use a secure development tunnel for the webhook URL because Vapi and Twilio cannot call `localhost` directly.
5. Review API logs, the Vapi and Twilio dashboards, and Langfuse traces.

## Architecture Documentation

- [Technical design document](docs/Voice_AI_Appointment_Assistant_Technical_Design.docx)
- [Editable Draw.io architecture diagrams](docs/architecture)
- [PNG diagram exports](docs/images)

## Security Considerations

- Keep `.env` local and rotate provider keys if exposure is suspected.
- Validate and deduplicate webhook input before domain processing.
- Do not log raw credentials, tokens, or unnecessary appointment details.
- Treat voice-tool endpoints as an integration boundary; production deployments should add provider-specific request authentication and network controls.

## Cost Considerations

SQLite and Docker Compose keep local costs low. Vapi, Twilio, Groq, and Langfuse offer their own trial or free-tier terms, which may change. Phone calls and provider usage can incur costs beyond available allowances; consult each provider's current pricing before testing.

## Limitations

- The project uses a simple rescheduling-request workflow rather than an availability engine.
- A secure tunnel is required for public webhook testing from a local machine.
- The local SQLite profile is intended for low-concurrency personal development.
- End-to-end phone-call validation depends on credentials and provider configuration supplied by the operator.

## Disclaimer

This is an independent personal educational project built with publicly available technologies and generic domain requirements. It does not represent an employer, client, or proprietary system.

## License

MIT. See [LICENSE](LICENSE).
