from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ARCH = DOCS / "architecture"
IMAGES = DOCS / "images"
BLUE = "2E74B5"
NAVY = "1F4D78"
LIGHT = "E8EEF5"


def font(size: int, bold: bool = False):
    candidates = ["arialbd.ttf", "Arial Bold.ttf"] if bold else ["arial.ttf", "Arial.ttf"]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_diagram(name: str, title: str, nodes: list[tuple[str, tuple[int, int]]], edges: list[tuple[int, int]]) -> None:
    canvas = Image.new("RGB", (1800, 1040), "white")
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((30, 24, 1770, 1010), radius=20, outline="#C9D7E8", width=3)
    draw.text((70, 60), title, fill=f"#{NAVY}", font=font(42, True))
    box_w, box_h = 270, 112
    for start, end in edges:
        x1, y1 = nodes[start][1]
        x2, y2 = nodes[end][1]
        sx, sy = x1 + box_w // 2, y1 + box_h // 2
        ex, ey = x2 + box_w // 2, y2 + box_h // 2
        draw.line((sx, sy, ex, ey), fill=f"#{NAVY}", width=5)
        angle = 0 if ex >= sx else 180
        draw.polygon([(ex, ey), (ex - 20, ey - 12), (ex - 20, ey + 12)], fill=f"#{NAVY}")
    for index, (label, (x, y)) in enumerate(nodes):
        fill = "#F4F6F9" if index % 2 else "#E8EEF5"
        draw.rounded_rectangle((x, y, x + box_w, y + box_h), radius=16, fill=fill, outline=f"#{BLUE}", width=3)
        lines = wrap(label, width=20)
        line_height = 25
        text_y = y + (box_h - len(lines) * line_height) // 2
        for line in lines:
            text_w = draw.textbbox((0, 0), line, font=font(19, True))[2]
            draw.text((x + (box_w - text_w) // 2, text_y), line, fill="#17365D", font=font(19, True))
            text_y += line_height
    canvas.save(IMAGES / f"{name}.png")


def write_drawio(name: str, title: str, nodes: list[tuple[str, tuple[int, int]]], edges: list[tuple[int, int]]) -> None:
    cells = ['<mxCell id="0"/><mxCell id="1" parent="0"/>']
    for i, (label, (x, y)) in enumerate(nodes, start=2):
        cells.append(
            f'<mxCell id="{i}" value="{label}" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#{LIGHT};strokeColor=#{BLUE};fontStyle=1;" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="180" height="70" as="geometry"/></mxCell>'
        )
    for j, (source, target) in enumerate(edges, start=100):
        cells.append(
            f'<mxCell id="{j}" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=block;" edge="1" parent="1" source="{source + 2}" target="{target + 2}"><mxGeometry relative="1" as="geometry"/></mxCell>'
        )
    xml = f'<mxfile host="app.diagrams.net"><diagram id="{name}" name="{title}"><mxGraphModel dx="1200" dy="800" grid="1" gridSize="10"><root>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>'
    (ARCH / f"{name}.drawio").write_text(xml, encoding="utf-8")


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def set_cell_width(cell, width: int) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(width))
    tc_w.set(qn("w:type"), "dxa")


def add_table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[int]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = False
    for cell, text, width in zip(table.rows[0].cells, headers, widths):
        cell.text = text
        set_cell_shading(cell, LIGHT)
        set_cell_width(cell, width)
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for row in rows:
        cells = table.add_row().cells
        for cell, text, width in zip(cells, row, widths):
            cell.text = text
            set_cell_width(cell, width)
    doc.add_paragraph()


def add_bullets(doc: Document, values: list[str]) -> None:
    for value in values:
        doc.add_paragraph(value, style="List Bullet")


def configure_document(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = section.bottom_margin = Inches(1)
    section.left_margin = section.right_margin = Inches(1)
    section.header_distance = section.footer_distance = Inches(0.49)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.1
    for name, size, color in [("Heading 1", 16, BLUE), ("Heading 2", 13, BLUE), ("Heading 3", 12, NAVY)]:
        style = styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
        style.paragraph_format.space_after = Pt(6)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("AI Voice Appointment Assistant | Technical Design")
    footer.runs[0].font.size = Pt(8)
    footer.runs[0].font.color.rgb = RGBColor(100, 100, 100)


def add_heading(doc: Document, title: str, level: int = 1) -> None:
    doc.add_heading(title, level=level)


def add_text(doc: Document, text: str) -> None:
    doc.add_paragraph(text)


def build_docx() -> None:
    doc = Document()
    configure_document(doc)
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("Voice AI Appointment Assistant")
    run.bold = True
    run.font.size = Pt(28)
    run.font.color.rgb = RGBColor.from_string(NAVY)
    subtitle = doc.add_paragraph("Technical Design Specification")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.runs[0].font.size = Pt(15)
    subtitle.runs[0].font.color.rgb = RGBColor.from_string(BLUE)
    doc.add_paragraph()
    add_table(doc, ["Document attribute", "Value"], [["Audience", "Backend engineers, AI engineers, and reviewers"], ["Deployment profile", "Local Docker Compose with SQLite"], ["Domain", "Generic appointment reminders and rescheduling"], ["Classification", "Independent personal educational project"]], [2700, 6660])
    add_text(doc, "This specification describes an independent personal educational project using publicly available technologies and generic appointment requirements. It contains no employer, client, proprietary workflow, or confidential-system material.")
    doc.add_page_break()
    add_heading(doc, "Table of Contents")
    for item in ["1. Document Overview", "2. Problem Statement", "3. Goals and Non-Goals", "4. Functional and Non-Functional Requirements", "5. Technology Stack", "6. High-Level Design", "7. Low-Level Design", "8. Request and Voice Call Flows", "9. API Design", "10. Data and State Model", "11. Provider Integration and Prompt Design", "12. Error Handling, Observability, Security", "13. Docker Deployment and Testing", "14. Design Decisions, Trade-offs, and Extensibility"]:
        doc.add_paragraph(item, style="List Number")
    add_heading(doc, "1. Document Overview")
    add_text(doc, "The system places outbound appointment reminders and manages confirmation, cancellation, rescheduling requests, and human callback requests. FastAPI provides an application-owned API and Vapi coordinates the live voice interaction.")
    add_heading(doc, "2. Problem Statement")
    add_text(doc, "Appointment-based businesses need a lightweight way to remind customers while preserving clear escalation paths. The design keeps the domain generic and records only the information required to manage an appointment interaction.")
    add_heading(doc, "3. Goals and Non-Goals")
    add_bullets(doc, ["Support automated reminders and validated appointment outcomes.", "Keep provider code separate from appointment rules.", "Provide traces, structured logs, request correlation, and testable local persistence.", "Operate with minimal local infrastructure and free-tier-aware external integrations."])
    add_text(doc, "Non-goals include a full scheduling marketplace, payment collection, financial workflows, medical advice, contact-center replacement, and distributed microservice infrastructure.")
    add_heading(doc, "4. Functional and Non-Functional Requirements")
    add_table(doc, ["Area", "Design requirement"], [["Functional", "Create and read appointments; initiate calls; process provider callbacks; apply confirmation, cancellation, reschedule, and callback outcomes."], ["Reliability", "Validate payloads, reject invalid state transitions, and deduplicate provider events."], ["Privacy", "Use synthetic data in examples; minimize PII in logs and telemetry."], ["Maintainability", "Use typed schemas, application services, repositories, and provider adapters."], ["Latency", "Apply bounded external HTTP timeouts and avoid unbounded retries."]], [2000, 7360])
    add_heading(doc, "5. Technology Stack")
    add_table(doc, ["Technology", "Role and rationale"], [["Python / FastAPI", "Typed async APIs with OpenAPI documentation."], ["SQLAlchemy + SQLite", "Portable local persistence with a replaceable repository boundary."], ["Vapi + Twilio", "Voice-agent orchestration and telephony-number integration."], ["Groq", "Low-latency model access for app-owned LLM tasks."], ["Langfuse", "Best-effort traces for LLM and call orchestration metadata."], ["Docker Compose", "Single-command local runtime without unnecessary services."]], [2400, 6960])
    add_heading(doc, "6. High-Level Design")
    doc.add_picture(str(IMAGES / "HLD.png"), width=Inches(6.35))
    add_text(doc, "Twilio supplies telephony connectivity to Vapi. Vapi conducts the voice session, invokes the configured model, and calls FastAPI-owned tools. FastAPI orchestrates application rules, persistence, webhooks, and observability.")
    add_heading(doc, "7. Low-Level Design")
    doc.add_picture(str(IMAGES / "LLD.png"), width=Inches(6.35))
    add_table(doc, ["Layer", "Responsibility"], [["Routes and schemas", "HTTP validation, response contracts, and OpenAPI metadata."], ["Services", "Appointment transitions, call orchestration, and provider-event mapping."], ["Repositories", "SQLite reads and writes without business-policy decisions."], ["Adapters", "Vapi, Groq, and Langfuse-specific transport and error mapping."], ["Core", "Settings, logging, shared exceptions, and lifecycle concerns."]], [2400, 6960])
    add_heading(doc, "8. Request and Voice Call Flows")
    doc.add_picture(str(IMAGES / "API_Flow.png"), width=Inches(6.35))
    add_text(doc, "A call request validates the appointment, creates a local call record, invokes the Vapi adapter, then stores the provider call identifier. Failed provider requests map to a specific application error.")
    doc.add_picture(str(IMAGES / "Voice_Call_Sequence.png"), width=Inches(6.35))
    add_text(doc, "The voice agent receives appointment variables at call initiation. Tool calls reach FastAPI endpoints, which validate the operation through the appointment service before persistence changes occur.")
    add_heading(doc, "9. API Design")
    add_table(doc, ["Method and path", "Purpose", "Principal outcomes"], [["GET /health", "Liveness check", "200"], ["POST /api/v1/appointments", "Create an appointment", "201, 422"], ["GET /api/v1/appointments/{id}", "Read appointment details", "200, 404"], ["PATCH /api/v1/appointments/{id}", "Apply a validated update", "200, 404, 409"], ["POST /api/v1/calls", "Initiate an outbound Vapi call", "201, 404, 502"], ["POST /api/v1/webhooks/vapi", "Validate and deduplicate Vapi callback", "200, 401, 422"]], [3300, 3960, 2100])
    add_text(doc, "Success responses use a data and meta envelope. Error responses expose a stable code, a safe human-readable message, and a request identifier. Interactive API documentation is available through /docs and /redoc.")
    add_heading(doc, "10. Data and State Model")
    add_table(doc, ["Entity", "Selected fields"], [["Appointment", "Customer name, phone, appointment type, date-time, reference, status, reschedule note."], ["Call", "Appointment id, provider call id, lifecycle status, timestamps."], ["Webhook event", "Provider, provider event id, event type, received timestamp."]], [1800, 7560])
    add_text(doc, "An appointment starts as SCHEDULED. Valid transitions are CONFIRMED, RESCHEDULE_REQUESTED, CANCELLED, or CALLBACK_REQUESTED. A cancelled appointment is terminal. The transition table is enforced in the application service rather than API routes.")
    add_heading(doc, "11. Provider Integration and Prompt Design")
    add_heading(doc, "Vapi and Twilio", level=2)
    add_text(doc, "The Vapi adapter sends the documented outbound-call payload with assistant, phone-number, customer, and dynamic appointment variables. Twilio remains scoped to Vapi telephony configuration rather than duplicating Vapi call orchestration.")
    add_heading(doc, "Groq and Langfuse", level=2)
    add_text(doc, "The Groq adapter isolates Chat Completions transport, model selection, timeout handling, and error mapping. Langfuse spans are best-effort and carry only operational identifiers such as call id or appointment id; an observability failure does not block a primary appointment operation.")
    add_heading(doc, "Prompt and tool guardrails", level=2)
    add_bullets(doc, ["Identify as an automated assistant and keep speech concise.", "Use tools for read or write operations; the LLM has no database access.", "Never collect payment data, give medical advice, invent availability, or claim to be human.", "Escalate out-of-scope requests to a human callback."])
    add_heading(doc, "12. Error Handling, Observability, and Security")
    add_table(doc, ["Concern", "Control"], [["Input validation", "Pydantic schemas and FastAPI validation responses."], ["State integrity", "Explicit transition map and typed domain exceptions."], ["Webhook replay", "Unique provider event identifier persisted before processing."], ["Provider faults", "Timeouts and mapped ProviderError responses; no unlimited retry loop."], ["Secrets", "Environment configuration with checked-in .env.example only."], ["Logging", "Structured request-aware logs with safe identifiers."], ["Telemetry", "Langfuse metadata excludes secrets and unnecessary personal information."]], [2500, 6860])
    add_heading(doc, "13. Docker Deployment and Testing")
    doc.add_picture(str(IMAGES / "Deployment_Architecture.png"), width=Inches(6.35))
    add_text(doc, "Docker Compose runs one FastAPI container and mounts a named volume for SQLite. Vapi, Twilio, Groq, and Langfuse remain external services. This profile avoids Kubernetes, queues, caches, and databases that do not serve the local learning objective.")
    add_bullets(doc, ["Run docker compose up --build after copying .env.example to .env and adding credentials.", "Use curl http://localhost:8000/health to verify the API.", "Use the appointment and call endpoints from /docs for synthetic test data.", "Expose localhost through a secure development tunnel before configuring external webhooks.", "Inspect provider dashboards, local logs, and Langfuse traces during manual call validation."])
    add_heading(doc, "14. Design Decisions, Trade-offs, and Extensibility")
    add_table(doc, ["Decision", "Rationale and trade-off"], [["Modular monolith", "Clear boundaries without distributed-system operational cost."], ["SQLite", "Minimal local setup; PostgreSQL could be introduced behind repositories for concurrent or larger deployments."], ["Provider adapters", "Prevents Vapi, Groq, and Langfuse specifics from leaking into business rules."], ["FastAPI", "Strong request models, async I/O, and OpenAPI documentation."], ["Vapi plus Twilio", "Separates agent orchestration from telephony number connectivity."], ["No queue", "The local profile avoids extra services; a future implementation may add durable asynchronous processing when a concrete workload requires it."]], [2500, 6860])
    add_text(doc, "Potential future extensions include alternate telephony providers, a scheduling-provider adapter, PostgreSQL, authenticated tool endpoints, and queue-based processing. Each represents a deliberate trade-off rather than an assumed component of the local design.")
    doc.save(DOCS / "Voice_AI_Appointment_Assistant_Technical_Design.docx")


def main() -> None:
    ARCH.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(parents=True, exist_ok=True)
    specs = {
        "HLD": ("High-Level Architecture", [("User", (70, 440)), ("Twilio", (360, 440)), ("Vapi Voice Agent", (650, 440)), ("Groq LLM", (970, 210)), ("FastAPI Backend", (970, 650)), ("SQLite", (1290, 650)), ("Langfuse", (1290, 210))], [(0, 1), (1, 2), (2, 3), (2, 4), (4, 5), (4, 6)]),
        "LLD": ("FastAPI Low-Level Design", [("API Routes and Schemas", (70, 170)), ("Application Services", (390, 170)), ("Domain State Rules", (710, 170)), ("Repositories", (710, 510)), ("Provider Adapters", (1030, 510)), ("SQLite", (1350, 760)), ("Vapi / Groq / Langfuse", (1350, 270))], [(0, 1), (1, 2), (1, 3), (1, 4), (3, 5), (4, 6)]),
        "API_Flow": ("Outbound Call API Flow", [("POST /calls", (70, 440)), ("Pydantic Validation", (380, 440)), ("Call Service", (690, 440)), ("Appointment Repository", (1000, 230)), ("Vapi Provider", (1000, 650)), ("Call Record", (1320, 440))], [(0, 1), (1, 2), (2, 3), (2, 4), (3, 5), (4, 5)]),
        "Voice_Call_Sequence": ("Voice Call Interaction Sequence", [("Client", (70, 440)), ("FastAPI", (350, 440)), ("Vapi", (630, 440)), ("Twilio", (910, 440)), ("User", (1190, 440)), ("Groq", (630, 210)), ("Langfuse", (630, 700))], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 2), (2, 5), (2, 1), (1, 6)]),
        "Deployment_Architecture": ("Local Deployment Architecture", [("Developer Machine", (70, 440)), ("Docker Compose", (390, 440)), ("FastAPI Container", (710, 440)), ("SQLite Volume", (1030, 680)), ("Vapi", (1030, 160)), ("Twilio", (1350, 160)), ("Groq / Langfuse", (1350, 680))], [(0, 1), (1, 2), (2, 3), (2, 4), (4, 5), (2, 6)]),
    }
    for name, (title, nodes, edges) in specs.items():
        draw_diagram(name, title, nodes, edges)
        write_drawio(name, title, nodes, edges)
    build_docx()


if __name__ == "__main__":
    main()
