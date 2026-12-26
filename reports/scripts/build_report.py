# ruff: noqa: E501
from __future__ import annotations

import json
import math
import shutil
import textwrap
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports"
FIG = OUT / "figures"
DIAG = OUT / "diagrams"
SRC = DIAG / "sources"
SHOT = OUT / "production_evidence" / "screenshots"
SNAPSHOT_DATE = "26 December 2026"
COMMIT = "314917f3b2eb7059c742b46f4d859e6552d9b7ca"
NAVY = "15324B"
BLUE = "2674A8"
TEAL = "168C86"
GOLD = "D89019"
RED = "B94A48"
INK = "243342"
MUTED = "566B7D"
PALE = "EAF2F7"
WHITE = "FFFFFF"
FONT_PATHS = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Helvetica Neue.ttf",
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    paths = FONT_PATHS
    if bold:
        paths = [p.replace("Arial.ttf", "Arial Bold.ttf") for p in FONT_PATHS] + FONT_PATHS
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def pil_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: str,
    anchor: str = "mm",
) -> None:
    lines = []
    for raw in text.split("\n"):
        lines.extend(textwrap.wrap(raw, width=25) or [""])
    draw.multiline_text(
        xy, "\n".join(lines), font=fnt, fill=f"#{fill}", anchor=anchor, align="center", spacing=6
    )


def rounded_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    label: str,
    fill: str = PALE,
    outline: str = BLUE,
    radius: int = 18,
    fnt: ImageFont.FreeTypeFont | None = None,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=f"#{fill}", outline=f"#{outline}", width=4)
    pil_text(draw, ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), label, fnt or font(25), INK)


def arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    label: str = "",
    color: str = BLUE,
    dashed: bool = False,
) -> None:
    x1, y1 = start
    x2, y2 = end
    if dashed:
        steps = max(abs(x2 - x1), abs(y2 - y1)) // 18
        steps = max(1, steps)
        for n in range(0, steps, 2):
            a, b = n / steps, min((n + 1) / steps, 1)
            draw.line(
                (x1 + (x2 - x1) * a, y1 + (y2 - y1) * a, x1 + (x2 - x1) * b, y1 + (y2 - y1) * b),
                fill=f"#{color}",
                width=3,
            )
    else:
        draw.line((x1, y1, x2, y2), fill=f"#{color}", width=4)
    angle = math.atan2(y2 - y1, x2 - x1)
    wing = 20
    p1 = (x2 - wing * math.cos(angle - math.pi / 6), y2 - wing * math.sin(angle - math.pi / 6))
    p2 = (x2 - wing * math.cos(angle + math.pi / 6), y2 - wing * math.sin(angle + math.pi / 6))
    draw.polygon([end, p1, p2], fill=f"#{color}")
    if label:
        mx, my = (x1 + x2) // 2, (y1 + y2) // 2 - 18
        draw.rounded_rectangle((mx - 130, my - 18, mx + 130, my + 18), radius=8, fill="#FFFFFF")
        pil_text(draw, (mx, my), label, font(18), MUTED)


def new_canvas(title: str, subtitle: str = "") -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (1600, 900), "white")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1600, 100), fill=f"#{NAVY}")
    d.text((50, 25), title, font=font(34, True), fill="white", anchor="la")
    if subtitle:
        d.text((52, 68), subtitle, font=font(18), fill="#D6E3EC", anchor="la")
    return im, d


def save_diagram(name: str, image: Image.Image, source: str) -> Path:
    path = DIAG / f"{name}.png"
    image.save(path, dpi=(220, 220), optimize=True)
    (SRC / f"{name}.mmd").write_text(source.strip() + "\n", encoding="utf-8")
    return path


def draw_flow(
    name: str,
    title: str,
    labels: list[str],
    source: str,
    subtitle: str = "Verified application behavior",
) -> Path:
    im, d = new_canvas(title, subtitle)
    n = len(labels)
    gap = 30
    margin = 65
    bw = (1600 - 2 * margin - (n - 1) * gap) // n
    y1, y2 = 355, 555
    for i, label in enumerate(labels):
        x1 = margin + i * (bw + gap)
        rounded_box(
            d,
            (x1, y1, x1 + bw, y2),
            label,
            fill=PALE if i % 2 == 0 else "F2F7FA",
            outline=BLUE,
            fnt=font(23),
        )
        if i < n - 1:
            arrow(d, (x1 + bw + 3, (y1 + y2) // 2), (x1 + bw + gap - 4, (y1 + y2) // 2))
    return save_diagram(name, im, source)


def draw_activity(
    name: str, title: str, labels: list[str], decision: int, source: str, branch: str = "No"
) -> Path:
    im, d = new_canvas(title, "UML activity notation")
    x, y = 800, 140
    d.ellipse((x - 17, y - 17, x + 17, y + 17), fill=f"#{NAVY}")
    prev = (x, y + 18)
    node_h = 72
    step = 105
    for i, label in enumerate(labels):
        yy = y + 65 + i * step
        if i == decision:
            arrow(d, prev, (x, yy - 45))
            pts = [(x, yy - 45), (x + 125, yy), (x, yy + 45), (x - 125, yy)]
            d.polygon(pts, fill="#FFF3D9", outline=f"#{GOLD}")
            pil_text(d, (x, yy), label, font(20), INK)
            arrow(d, (x, yy + 46), (x, yy + 73), "Yes")
            rounded_box(
                d,
                (x + 220, yy - 35, x + 560, yy + 35),
                "Reject / show safe error",
                "FBECEC",
                RED,
                fnt=font(21),
            )
            arrow(d, (x + 125, yy), (x + 215, yy), branch, RED)
            prev = (x, yy + 73)
        else:
            rounded_box(
                d,
                (x - 245, yy - node_h // 2, x + 245, yy + node_h // 2),
                label,
                "EAF2F7",
                BLUE,
                fnt=font(23),
            )
            arrow(d, prev, (x, yy - node_h // 2))
            prev = (x, yy + node_h // 2)
    ey = y + 65 + len(labels) * step
    arrow(d, prev, (x, ey - 18))
    d.ellipse((x - 18, ey - 18, x + 18, ey + 18), fill="white", outline=f"#{NAVY}", width=5)
    return save_diagram(name, im, source)


def draw_sequence(
    name: str,
    title: str,
    participants: list[str],
    messages: list[tuple[int, int, str, bool]],
    source: str,
) -> Path:
    im, d = new_canvas(title, "UML sequence notation")
    n = len(participants)
    xs = [100 + i * (1400 // max(n - 1, 1)) for i in range(n)]
    top = 180
    step = min(80, max(40, int(620 / max(1, len(messages) - 1))))
    line_end = 870
    for x, p in zip(xs, participants, strict=True):
        rounded_box(d, (x - 100, top - 34, x + 100, top + 34), p, "EAF2F7", BLUE, fnt=font(19))
        d.line((x, top + 35, x, line_end), fill=f"#{MUTED}", width=3)
        for yy in range(top + 40, line_end, 24):
            d.line((x, yy, x, yy + 12), fill="white", width=4)
    for i, (a, b, label, ret) in enumerate(messages):
        yy = 230 + i * step
        if ret:
            arrow(d, (xs[a], yy), (xs[b], yy), label, TEAL, dashed=True)
        else:
            arrow(d, (xs[a], yy), (xs[b], yy), label, BLUE)
    return save_diagram(name, im, source)


def draw_usecase() -> Path:
    name = "02_use_case"
    im, d = new_canvas("Use case model", "UML use case notation; implementation scope")
    d.rounded_rectangle(
        (390, 150, 1210, 820), radius=14, fill="#FBFCFD", outline=f"#{NAVY}", width=4
    )
    d.text((800, 165), "AI News Chatbot", font=font(26, True), fill=f"#{NAVY}", anchor="ma")
    actors = [
        (160, 320, "Reader"),
        (160, 675, "Administrator"),
        (1430, 310, "Publisher RSS"),
        (1430, 675, "LLM provider\n(optional)"),
    ]
    for x, y, label in actors:
        d.ellipse((x - 25, y - 65, x + 25, y - 15), outline=f"#{NAVY}", width=4)
        d.line((x, y - 15, x, y + 65), fill=f"#{NAVY}", width=4)
        d.line((x - 40, y + 18, x + 40, y + 18), fill=f"#{NAVY}", width=4)
        d.line((x, y + 65, x - 35, y + 110), fill=f"#{NAVY}", width=4)
        d.line((x, y + 65, x + 35, y + 110), fill=f"#{NAVY}", width=4)
        pil_text(d, (x, y + 145), label, font(20, True), INK)
    case_rows = [
        (800, 245, "Browse and filter news"),
        (800, 330, "Read source excerpt"),
        (800, 415, "Register / sign in"),
        (800, 500, "Ask grounded question"),
        (800, 585, "Manage account and history"),
        (800, 670, "Review ingestion runs"),
        (800, 755, "Correct category / soft delete"),
        (800, 840, "Trigger bounded ingestion"),
    ]
    left_edge, right_edge = 535, 1065
    for x, y, label in case_rows:
        d.ellipse(
            (left_edge, y - 32, right_edge, y + 32), fill="#EFF6FA", outline=f"#{BLUE}", width=3
        )
        pil_text(d, (x, y), label, font(19), INK)
    # Association buses stay outside the use-case ovals, so labels remain clear.
    d.line((330, 245, 330, 585), fill=f"#{MUTED}", width=3)
    d.line((200, 360, 330, 360), fill=f"#{MUTED}", width=3)
    for yy in (245, 330, 415, 500, 585):
        d.line((330, yy, left_edge, yy), fill=f"#{MUTED}", width=2)
    d.line((330, 670, 330, 840), fill=f"#{MUTED}", width=3)
    d.line((200, 715, 330, 715), fill=f"#{MUTED}", width=3)
    for yy in (670, 755, 840):
        d.line((330, yy, left_edge, yy), fill=f"#{MUTED}", width=2)
    d.line((1260, 500, right_edge, 500), fill=f"#{MUTED}", width=2)
    d.line((1260, 840, right_edge, 840), fill=f"#{MUTED}", width=2)
    d.line((1400, 360, 1260, 840), fill=f"#{MUTED}", width=2)
    d.line((1400, 715, 1260, 500), fill=f"#{MUTED}", width=2)
    return save_diagram(
        name,
        im,
        """flowchart LR\nReader --> A[Browse and filter news]\nReader --> B[Read source excerpt]\nReader --> C[Register or sign in]\nReader --> D[Ask grounded question]\nReader --> E[Manage account and conversation history]\nAdministrator --> F[Correct category or soft-delete article]\nAdministrator --> G[Review ingestion runs]\nAdministrator --> H[Trigger bounded ingestion]\nPublisher_RSS --> H\nLLM_provider_optional --> D""",
    )


def draw_dfd(name: str, title: str, level1: bool = False) -> Path:
    im, d = new_canvas(title, "Data flow diagram; flows shown at the system boundary")
    if not level1:
        boxes = [
            (100, 340, 360, 510, "Reader"),
            (1240, 320, 1510, 490, "Admin"),
            (1240, 620, 1510, 780, "Punch RSS"),
            (100, 650, 360, 810, "OpenAI\noptional"),
        ]
        for x1, y1, x2, y2, lab in boxes:
            rounded_box(d, (x1, y1, x2, y2), lab, "F4F7F9", NAVY, fnt=font(22))
        d.ellipse((600, 315, 1000, 705), fill="#EAF2F7", outline=f"#{BLUE}", width=5)
        pil_text(d, (800, 510), "0\nAI News Chatbot", font(29, True), NAVY)
        d.rectangle((610, 760, 980, 835), fill="#F5FAF8", outline=f"#{TEAL}", width=4)
        d.line((620, 780, 970, 780), fill=f"#{TEAL}", width=3)
        pil_text(d, (795, 810), "D1 PostgreSQL", font(20), INK)
        arrow(d, (360, 400), (605, 420), "queries / answers")
        arrow(d, (605, 570), (360, 700), "news / citations", TEAL)
        arrow(d, (1240, 390), (1005, 410), "admin actions")
        arrow(d, (1000, 630), (1240, 700), "scheduled feed read", TEAL)
        arrow(d, (800, 710), (800, 755), "persist / query", TEAL)
    else:
        rounded_box(d, (60, 350, 270, 500), "Reader", "F4F7F9", NAVY, fnt=font(21))
        rounded_box(d, (1330, 350, 1540, 500), "Admin", "F4F7F9", NAVY, fnt=font(21))
        proc = [
            (365, 180, 640, 285, "1.0 Identity"),
            (700, 180, 975, 285, "2.0 News API"),
            (365, 405, 640, 510, "3.0 Ingestion"),
            (700, 405, 975, 510, "4.0 Classifier"),
            (1035, 405, 1310, 510, "5.0 Retrieval / chat"),
            (700, 650, 975, 755, "6.0 Admin / audit"),
        ]
        for x1, y1, x2, y2, lab in proc:
            d.ellipse((x1, y1, x2, y2), fill="#EAF2F7", outline=f"#{BLUE}", width=4)
            pil_text(d, ((x1 + x2) // 2, (y1 + y2) // 2), lab, font(18), INK)
        for y, lab in [
            (165, "D1 Users / sessions"),
            (310, "D2 Articles / sources"),
            (555, "D3 Predictions / retrieval index"),
            (755, "D4 Chats / audit / ingestion"),
        ]:
            d.rectangle((1070, y, 1510, y + 65), fill="#F5FAF8", outline=f"#{TEAL}", width=3)
            d.line((1080, y + 18, 1500, y + 18), fill=f"#{TEAL}", width=2)
            pil_text(d, (1290, y + 42), lab, font(17), INK)
        for a, b, lab in [
            ((270, 400), (365, 230), "credentials"),
            ((270, 435), (700, 230), "filters"),
            ((270, 465), (1035, 455), "question"),
            ((1330, 400), (975, 700), "admin request"),
            ((640, 250), (1070, 200), "session"),
            ((500, 285), (500, 405), "session"),
            ((640, 455), (700, 455), "article text"),
            ((975, 455), (1070, 340), "index"),
            ((1310, 455), (1330, 435), "answer / citations"),
            ((975, 700), (1070, 790), "audit"),
        ]:
            arrow(d, a, b, lab)
    return save_diagram(
        name,
        im,
        """flowchart LR\nReader --> P1[Identity and session]\nReader --> P2[News API]\nReader --> P5[Retrieval and chat]\nAdmin --> P6[Administration and audit]\nP3[Ingestion] --> D2[(Articles and sources)]\nP4[Classifier] --> D3[(Predictions and retrieval metadata)]\nP5 --> D4[(Chats)]\nP6 --> D4\nP1 --> D1[(Users and sessions)]""",
    )


def draw_erd() -> Path:
    name = "13_database_erd"
    im, d = new_canvas(
        "Database ERD", "Core PostgreSQL tables; omitted columns are documented in Appendix D"
    )
    entities = {
        "users": (80, 155, ["id PK", "email UQ", "password_hash", "is_active"]),
        "roles": (430, 155, ["id PK", "name UQ"]),
        "user_roles": (780, 155, ["user_id PK/FK", "role_id PK/FK"]),
        "auth_sessions": (1130, 155, ["id PK", "user_id FK", "token_hash UQ", "csrf_token"]),
        "data_sources": (80, 515, ["id PK", "slug UQ", "feed_url", "is_active"]),
        "news_articles": (430, 515, ["id PK", "source_id FK", "category_id FK", "original_url UQ"]),
        "classification_predictions": (
            780,
            515,
            ["id PK", "article_id FK", "model_id", "corrected_category"],
        ),
        "chat_conversations": (1130, 515, ["id PK", "user_id FK", "owner_subject"]),
        "chat_messages": (1130, 700, ["id PK", "conversation_id FK", "citations JSON"]),
    }
    centers = {}
    for name0, (x, y, fields) in entities.items():
        w, h = 300, 150
        d.rectangle((x, y, x + w, y + h), fill="white", outline=f"#{BLUE}", width=3)
        d.rectangle((x, y, x + w, y + 40), fill=f"#{NAVY}")
        d.text((x + 15, y + 7), name0, font=font(20, True), fill="white", anchor="la")
        for j, field in enumerate(fields):
            d.text((x + 16, y + 52 + j * 25), field, font=font(17), fill=f"#{INK}", anchor="la")
        centers[name0] = (x + w // 2, y + h // 2)
    relations = [
        ("users", "user_roles", "1..*"),
        ("roles", "user_roles", "1..*"),
        ("users", "auth_sessions", "1..*"),
        ("data_sources", "news_articles", "1..*"),
        ("news_articles", "classification_predictions", "1..*"),
        ("users", "chat_conversations", "1..*"),
        ("chat_conversations", "chat_messages", "1..*"),
    ]
    for a, b, card in relations:
        x1, y1 = centers[a]
        x2, y2 = centers[b]
        if abs(x2 - x1) < 20:
            x1 += 150
            x2 += 150
        arrow(d, (x1, y1), (x2, y2), card, MUTED)
    return save_diagram(
        name,
        im,
        """erDiagram\nusers ||--o{ user_roles : assigns\nroles ||--o{ user_roles : includes\nusers ||--o{ auth_sessions : owns\ndata_sources ||--o{ news_articles : publishes\nnews_articles ||--o{ classification_predictions : classified_as\nusers ||--o{ chat_conversations : owns\nchat_conversations ||--o{ chat_messages : contains""",
    )


def make_diagrams() -> dict[str, Path]:
    specs = {}
    specs["01_system_architecture"] = draw_flow(
        "01_system_architecture",
        "System architecture",
        [
            "Browser\nReact + TypeScript",
            "Vercel frontend\nstatic SPA + /api proxy",
            "FastAPI\nPython 3.13 function",
            "Neon PostgreSQL\nmanaged persistence",
        ],
        """flowchart LR\nBrowser[React browser] -->|same-origin /api| Vercel[Vercel frontend and proxy]\nVercel -->|rewrite| API[FastAPI Python function]\nAPI --> DB[(Neon PostgreSQL)]\nAPI --> ML[Packaged TF-IDF LinearSVC]\nAPI --> RSS[Punch RSS on scheduled or admin request]\nAPI -. optional .-> LLM[OpenAI Responses API]""",
    )
    specs["02_use_case"] = draw_usecase()
    specs["03_registration_activity"] = draw_activity(
        "03_registration_activity",
        "Registration activity",
        [
            "Open registration form",
            "Validate input and CSRF / origin",
            "Create user and role",
            "Issue opaque session + CSRF state",
            "Return profile and set secure cookies",
        ],
        1,
        """flowchart TD\nstart((Start)) --> A[Open registration form]\nA --> B[Validate fields and CSRF/origin]\nB --> C{Valid and permitted?}\nC -->|No| R[Reject with safe error]\nC -->|Yes| D[Hash password and create user]\nD --> E[Create session and CSRF state]\nE --> F[Set secure cookie and return profile]\nF --> end((End))""",
    )
    specs["04_news_ingestion_activity"] = draw_activity(
        "04_news_ingestion_activity",
        "News ingestion activity",
        [
            "Cron / admin request",
            "Verify bearer secret or admin role",
            "Fetch bounded RSS feed",
            "Normalize metadata and deduplicate",
            "Classify title + excerpt",
            "Persist article, index, run and audit",
        ],
        1,
        """flowchart TD\nstart((Start)) --> A[Receive cron or administrator request]\nA --> B{Secret or role valid?}\nB -->|No| R[Reject request]\nB -->|Yes| C[Fetch bounded RSS feed]\nC --> D[Normalize and deduplicate metadata]\nD --> E[Classify title and excerpt with SVM]\nE --> F[Persist article, retrieval index and run]\nF --> end((End))""",
    )
    specs["05_chatbot_activity"] = draw_activity(
        "05_chatbot_activity",
        "Chatbot activity",
        [
            "Submit authenticated question",
            "Load bounded conversation history",
            "Filter and rank article metadata",
            "Select evidence and disclose limitations",
            "Call configured provider",
            "Validate citation IDs and persist answer",
        ],
        3,
        """flowchart TD\nstart((Start)) --> A[Submit authenticated question]\nA --> B[Load bounded conversation history]\nB --> C[Retrieve and rank indexed stories]\nC --> D{Evidence available?}\nD -->|No| R[Return insufficient-evidence state]\nD -->|Yes| E[Call configured provider]\nE --> F[Validate citation identifiers]\nF --> G[Persist answer and citations]\nG --> end((End))""",
    )
    specs["06_admin_activity"] = draw_activity(
        "06_admin_activity",
        "Administrator activity",
        [
            "Sign in",
            "Role guard",
            "Inspect overview and source status",
            "Select article or ingestion action",
            "Validate CSRF and request",
            "Persist correction / soft-delete / run",
        ],
        1,
        """flowchart TD\nstart((Start)) --> A[Administrator signs in]\nA --> B{Administrator role?}\nB -->|No| R[Reject / redirect to login]\nB -->|Yes| C[Inspect counts and sources]\nC --> D[Choose correction, soft-delete or bounded ingestion]\nD --> E[Validate CSRF and request]\nE --> F[Persist change and audit entry]\nF --> end((End))""",
    )
    specs["07_registration_sequence"] = draw_sequence(
        "07_registration_sequence",
        "Registration sequence",
        ["Browser", "React client", "Vercel rewrite", "FastAPI auth", "PostgreSQL"],
        [
            (0, 1, "POST /auth/register + CSRF", False),
            (1, 2, "same-origin /api", False),
            (2, 3, "forward request", False),
            (3, 4, "insert user/session", False),
            (4, 3, "created records", True),
            (3, 2, "profile + Set-Cookie", True),
            (2, 1, "proxy response", True),
            (1, 0, "store CSRF in memory", True),
        ],
        """sequenceDiagram\nparticipant B as Browser\nparticipant R as React\nparticipant P as Vercel rewrite\nparticipant A as FastAPI auth\nparticipant D as PostgreSQL\nB->>R: Submit registration and CSRF token\nR->>P: POST same-origin /api/v1/auth/register\nP->>A: Forward request\nA->>D: Create user and session\nD-->>A: Created rows\nA-->>P: Profile, session cookie, CSRF token\nP-->>R: Same-origin response\nR-->>B: Signed-in state""",
    )
    specs["08_ingestion_svm_sequence"] = draw_sequence(
        "08_ingestion_svm_sequence",
        "Ingestion and SVM sequence",
        [
            "Scheduler / admin",
            "Cron route",
            "RSS client",
            "Ingestion service",
            "SVM service",
            "PostgreSQL",
        ],
        [
            (0, 1, "GET /cron/ingest", False),
            (1, 3, "authorize + limit 50", False),
            (3, 2, "fetch configured feed", False),
            (2, 3, "RSS metadata", True),
            (3, 4, "predict(title + excerpt)", False),
            (4, 5, "store prediction + article", False),
            (5, 4, "committed records", True),
            (3, 1, "run counts / failures", True),
        ],
        """sequenceDiagram\nparticipant S as Scheduler or admin\nparticipant C as Cron route\nparticipant I as Ingestion service\nparticipant F as RSS feed\nparticipant M as SVM service\nparticipant D as PostgreSQL\nS->>C: Trigger bounded ingestion\nC->>I: Authorize and cap limit at 50\nI->>F: Fetch publisher RSS\nF-->>I: Titles, URLs and excerpts\nI->>M: Classify title plus excerpt\nM-->>I: Category and decision scores\nI->>D: Insert article, prediction, index and run\nD-->>I: Persisted counts\nI-->>C: Completion and failure summary""",
    )
    specs["09_rag_chat_sequence"] = draw_sequence(
        "09_rag_chat_sequence",
        "RAG chatbot sequence",
        [
            "Browser",
            "FastAPI chat",
            "Retriever",
            "PostgreSQL",
            "LLM provider",
            "Citation validator",
        ],
        [
            (0, 1, "question + conversation ID", False),
            (1, 3, "load session, history, articles", False),
            (3, 1, "authorized context", True),
            (1, 2, "query + filters", False),
            (2, 3, "rank indexed metadata", False),
            (2, 1, "top evidence + limits", True),
            (1, 4, "bounded prompt + evidence", False),
            (4, 5, "structured answer", False),
            (5, 1, "accepted IDs / reject", True),
            (1, 3, "save answer and citations", False),
            (1, 0, "answer + citations + limitations", True),
        ],
        """sequenceDiagram\nparticipant B as Browser\nparticipant A as FastAPI chat\nparticipant R as Retriever\nparticipant D as PostgreSQL\nparticipant L as LLM provider\nparticipant V as Citation validator\nB->>A: Ask question with session\nA->>D: Load conversation and history\nA->>R: Search bounded candidate set\nR->>D: Read indexed metadata\nD-->>R: Candidate stories\nR-->>A: Ranked evidence and limits\nA->>L: Structured prompt with evidence\nL-->>V: Answer and citation IDs\nV-->>A: Valid IDs or rejection\nA->>D: Persist message and citations\nA-->>B: Answer and limitations""",
    )
    specs["10_citation_validation_sequence"] = draw_sequence(
        "10_citation_validation_sequence",
        "Citation validation sequence",
        ["RAG service", "LLM adapter", "Evidence set", "Validator", "Chat store"],
        [
            (0, 1, "send strict JSON schema request", False),
            (1, 0, "parse response / refusal", True),
            (0, 3, "answer + citation IDs", False),
            (2, 3, "allowed evidence IDs", False),
            (3, 0, "all IDs valid?", True),
            (0, 4, "persist only valid output", False),
            (0, 4, "otherwise persist safe failure state", False),
        ],
        """sequenceDiagram\nparticipant R as RAG service\nparticipant L as LLM adapter\nparticipant E as Retrieved evidence\nparticipant V as Citation validator\nparticipant D as Chat store\nR->>L: Send strict schema and evidence\nL-->>R: Structured response or error\nR->>V: Candidate answer and citation IDs\nE->>V: Allowlist of retrieved IDs\nV-->>R: Valid or rejected result\nalt valid\nR->>D: Persist answer with selected citations\nelse invalid\nR->>D: Persist safe failure state without answer\nend""",
    )
    specs["19_conversation_history_sequence"] = draw_sequence(
        "19_conversation_history_sequence",
        "Conversation history retrieval sequence",
        ["Browser", "React client", "Vercel rewrite", "FastAPI chat", "PostgreSQL"],
        [
            (0, 1, "open conversation list", False),
            (1, 2, "GET same-origin /api", False),
            (2, 3, "forward request", False),
            (3, 4, "query by session owner", False),
            (4, 3, "owned conversations", True),
            (3, 2, "serialize list", True),
            (2, 1, "same-origin response", True),
            (1, 0, "render list", True),
            (0, 1, "select a conversation", False),
            (1, 2, "GET /conversations/{id}", False),
            (2, 3, "forward request", False),
            (3, 4, "owner-scoped messages", False),
            (4, 3, "ordered turns + citations", True),
            (3, 1, "conversation detail", True),
            (1, 0, "render history", True),
        ],
        """sequenceDiagram
participant B as Browser
participant R as React client
participant P as Vercel rewrite
participant A as FastAPI chat
participant D as PostgreSQL
B->>R: Open conversation history
R->>P: GET same-origin conversations
P->>A: Forward request with session cookie
A->>D: Query conversations for owner
D-->>A: Owned conversation list
A-->>R: List response
R-->>B: Render list
B->>R: Select a conversation
R->>P: GET conversation ID
P->>A: Forward request with session cookie
A->>D: Query owner-scoped turns and citations
D-->>A: Ordered conversation messages
A-->>R: Conversation detail
R-->>B: Render history""",
    )
    specs["11_dfd_level0"] = draw_dfd("11_dfd_level0", "Data flow diagram — Level 0")
    specs["12_dfd_level1"] = draw_dfd("12_dfd_level1", "Data flow diagram — Level 1", True)
    specs["13_database_erd"] = draw_erd()
    specs["14_component_diagram"] = draw_flow(
        "14_component_diagram",
        "Application component diagram",
        [
            "React pages + reusable UI",
            "API client + auth context",
            "FastAPI routers + dependencies",
            "Service layer\nML / ingestion / RAG",
            "SQLAlchemy models + PostgreSQL",
        ],
        """flowchart LR\nUI[React pages and components] --> Client[API client and auth context]\nClient --> Routers[FastAPI routes and dependencies]\nRouters --> Services[ML, news, ingestion, auth, RAG services]\nServices --> Models[SQLAlchemy models]\nModels --> DB[(PostgreSQL)]\nServices --> Model[Serialized TF-IDF SVM]\nServices -. optional .-> Provider[OpenAI Responses adapter]""",
    )
    specs["15_cloud_deployment"] = draw_flow(
        "15_cloud_deployment",
        "Cloud deployment topology",
        [
            "Browser\nwww custom domain",
            "Vercel frontend\nReact static files",
            "Vercel rewrite\n/api/*",
            "Vercel Python 3.13\nIAD1 / 53.4 MB / ≤300 s",
            "Neon PostgreSQL\nmanaged DB",
        ],
        """flowchart LR\nB[Browser] -->|HTTPS| F[Vercel frontend production project]\nF -->|same-origin /api rewrite| A[Vercel Python FastAPI function]\nA --> D[(Neon PostgreSQL)]\nC[Vercel daily schedule 05:00 UTC] --> A\nA --> S[Punch RSS]\nA -. optional .-> O[OpenAI Responses API]""",
        "Read-only production state observed 26 Dec 2026",
    )
    specs["16_ml_pipeline"] = draw_flow(
        "16_ml_pipeline",
        "Machine learning training and inference pipeline",
        [
            "BBC topic articles\n2,225",
            "Deduplicate + stratified split\n2,090",
            "TF-IDF\nword uni/bigrams",
            "LinearSVC + RF\nvalidation selection",
            "Held-out test\n314 items",
            "Ship selected SVM\nmodel + metadata",
        ],
        """flowchart LR\nA[SetFit BBC news 2225] --> B[Clean duplicates 2090]\nB --> C[Stratified 70/15/15 seed 42]\nC --> D[TF-IDF vectorizer]\nD --> E1[LinearSVC]\nD --> E2[Random Forest]\nE1 --> F[Select by validation macro F1]\nE2 --> F\nF --> G[Final held-out test]\nF --> H[Serialized selected SVM]""",
    )
    specs["17_rag_pipeline"] = draw_flow(
        "17_rag_pipeline",
        "Retrieval-augmented answer pipeline",
        [
            "Question + filters",
            "Normalize terms",
            "Query up to 500\nindexed articles",
            "BM25-style score\n+ freshness / diversity",
            "Select at most 6\nevidence records",
            "LLM JSON answer\noptional provider",
            "Validate citation IDs\nelse suppress answer",
        ],
        """flowchart LR\nQ[Question and filters] --> N[Normalize terms]\nN --> C[Retrieve up to 500 active indexed stories]\nC --> R[BM25-style score, title bonus, freshness, diversity]\nR --> E[Select up to six evidence items]\nE --> L[Optional OpenAI Responses API]\nL --> V[Validate citation IDs]\nV -->|valid| A[Answer with links and limits]\nV -->|invalid| X[Suppress unsupported answer]""",
    )
    specs["18_end_to_end_flow"] = draw_flow(
        "18_end_to_end_flow",
        "End-to-end reader journey",
        [
            "Visit custom domain",
            "Browse / search\npublic stories",
            "Open article\nsource attribution",
            "Sign in\nfor chat",
            "Ask a question\nretrieve evidence",
            "Read answer\ninspect citations",
        ],
        """flowchart LR\nA[Visit custom domain] --> B[Browse or search public news]\nB --> C[Open article and publisher source]\nC --> D[Sign in for persistent chat]\nD --> E[Ask question and retrieve evidence]\nE --> F[Read answer, citations and limitations]""",
    )
    return dict(sorted(specs.items(), key=lambda item: int(item[0].split("_")[0])))


def chart_pair(
    name: str,
    title: str,
    left: float,
    right: float,
    unit: str,
    ymax: float,
    labels: tuple[str, str] = ("Linear SVM", "Random Forest"),
) -> Path:
    w, h = 1400, 850
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 95), fill=f"#{NAVY}")
    d.text((w // 2, 48), title, font=font(34, True), fill="white", anchor="mm")
    x0, x1, top, bottom = 150, 1250, 175, 700
    d.line((x0, bottom, x1, bottom), fill=f"#{INK}", width=3)
    d.line((x0, top, x0, bottom), fill=f"#{INK}", width=3)
    for step in range(6):
        val = ymax * step / 5
        y = bottom - int((bottom - top) * val / ymax)
        d.line((x0, y, x1, y), fill="#DDE6EC", width=2)
        d.text(
            (x0 - 18, y),
            f"{val:.2f}" if ymax <= 1 else f"{val:.1f}",
            font=font(18),
            fill=f"#{MUTED}",
            anchor="rm",
        )
    bw = 230
    for i, (value, label, color) in enumerate([(left, labels[0], BLUE), (right, labels[1], GOLD)]):
        cx = 440 + i * 430
        bh = max(1, int((bottom - top) * value / ymax))
        d.rounded_rectangle(
            (cx - bw // 2, bottom - bh, cx + bw // 2, bottom), radius=12, fill=f"#{color}"
        )
        fmt = (
            f"{value:.4f}"
            if unit == "score"
            else (f"{value:.3f} ms" if unit == "ms" else f"{value:.2f} MB")
        )
        d.text((cx, bottom - bh - 38), fmt, font=font(23, True), fill=f"#{INK}", anchor="mm")
        d.text((cx, bottom + 48), label, font=font(22), fill=f"#{INK}", anchor="mm")
    d.text((w // 2, 805), unit, font=font(19), fill=f"#{MUTED}", anchor="mm")
    path = FIG / f"{name}.png"
    im.save(path, dpi=(220, 220), optimize=True)
    return path


def dataset_overview_chart(data: dict, length_summary: dict) -> Path:
    """Draw aggregated dataset distributions without copying article text."""
    im, d = new_canvas(
        "Dataset overview",
        "2,090 cleaned records · category counts and whitespace-token article lengths",
    )
    colors = [BLUE, TEAL, GOLD, RED, "7186A0"]
    panels = [
        (70, 205, 755, 690, "Articles by category", list(data["class_distribution"].items())),
        (
            835,
            205,
            1530,
            690,
            "Article length distribution",
            [(x["label"], x["count"]) for x in length_summary["histogram_bins"]],
        ),
    ]
    for px0, py0, px1, py1, title, values in panels:
        d.text(((px0 + px1) // 2, 155), title, font=font(27, True), fill=f"#{INK}", anchor="mm")
        plot_left, plot_right = px0 + 55, px1 - 12
        plot_top, plot_bottom = py0, py1 - 55
        max_value = 600
        for tick in range(0, max_value + 1, 150):
            y = plot_bottom - int((plot_bottom - plot_top) * tick / max_value)
            d.line((plot_left, y, plot_right, y), fill="#DDE6EC", width=2)
            d.text((plot_left - 12, y), str(tick), font=font(15), fill=f"#{MUTED}", anchor="rm")
        d.line((plot_left, plot_top, plot_left, plot_bottom), fill=f"#{INK}", width=2)
        d.line((plot_left, plot_bottom, plot_right, plot_bottom), fill=f"#{INK}", width=2)
        slot = (plot_right - plot_left) / len(values)
        bar_width = min(74, int(slot * 0.62))
        length_labels = [
            "≤150",
            "151-\n250",
            "251-\n350",
            "351-\n500",
            "501-\n750",
            "751-\n1000",
            "1001-\n1500",
            "1501-\n3000",
            ">3000",
        ]
        for index, (label, value) in enumerate(values):
            center = int(plot_left + slot * (index + 0.5))
            bar_height = int((plot_bottom - plot_top) * value / max_value)
            d.rounded_rectangle(
                (
                    center - bar_width // 2,
                    plot_bottom - bar_height,
                    center + bar_width // 2,
                    plot_bottom,
                ),
                radius=7,
                fill=f"#{colors[index % len(colors)]}",
            )
            d.text(
                (center, plot_bottom - bar_height - 17),
                str(value),
                font=font(15, True),
                fill=f"#{INK}",
                anchor="ms",
            )
            display_label = length_labels[index] if len(values) == 9 else label
            d.multiline_text(
                (center, plot_bottom + 18),
                display_label,
                font=font(14),
                fill=f"#{INK}",
                anchor="ma",
                align="center",
                spacing=3,
            )
    stats = length_summary["summary"]
    footer = (
        f"Article words  ·  min {stats['min']}  ·  median {stats['median']:.1f}  ·  "
        f"mean {stats['mean']:.1f}  ·  p95 {stats['p95']:.1f}  ·  max {stats['max']}"
    )
    d.text((800, 858), footer, font=font(19, True), fill=f"#{INK}", anchor="mm")
    path = FIG / "dataset_overview.png"
    im.save(path, dpi=(220, 220), optimize=True)
    return path


def add_field(run, field: str) -> None:
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = field
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, separate, text, end):
        run._r.append(node)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    tr_pr.append(el)


def set_cell_margins(cell, top=70, start=90, bottom=70, end=90) -> None:
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcMar.find(qn("w:" + m))
        if node is None:
            node = OxmlElement("w:" + m)
            tcMar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def setup_doc(title: str, subtitle: str) -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Inches(8.27)
    sec.page_height = Inches(11.69)
    sec.top_margin = Inches(0.62)
    sec.bottom_margin = Inches(0.60)
    sec.left_margin = Inches(0.55)
    sec.right_margin = Inches(0.55)
    styles = doc.styles
    styles["Normal"].font.name = "Arial"
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    styles["Normal"].font.size = Pt(10.2)
    styles["Normal"].font.color.rgb = RGBColor(36, 51, 66)
    styles["Normal"].paragraph_format.space_after = Pt(5)
    styles["Normal"].paragraph_format.line_spacing = 1.08
    for name, size, color in (
        ("Title", 28, NAVY),
        ("Subtitle", 15, MUTED),
        ("Heading 1", 20, NAVY),
        ("Heading 2", 14, BLUE),
        ("Heading 3", 11, TEAL),
    ):
        st = styles[name]
        st.font.name = "Arial"
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
        st.font.size = Pt(size)
        st.font.bold = name != "Subtitle"
        st.font.color.rgb = RGBColor.from_string(color)
        st.paragraph_format.keep_with_next = True
        if name.startswith("Heading"):
            st.paragraph_format.space_before = Pt(11 if name == "Heading 1" else 7)
            st.paragraph_format.space_after = Pt(4)
    header = sec.header.paragraphs[0]
    header.text = "AI NEWS CHATBOT  |  TECHNICAL PROJECT REPORT"
    header.style = styles["Caption"]
    header.runs[0].font.color.rgb = RGBColor.from_string(MUTED)
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Evidence snapshot 26 Dec 2026   •   Page ")
    add_field(footer.add_run(), "PAGE")
    doc.core_properties.title = title
    doc.core_properties.subject = subtitle
    doc.core_properties.author = "AI News Chatbot project team"
    return doc


def normalize_document_text(doc: Document) -> None:
    """Keep generated prose punctuation consistent across paragraphs and tables."""
    paragraphs = list(doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                paragraphs.extend(cell.paragraphs)
    for section in doc.sections:
        paragraphs.extend(section.header.paragraphs)
        paragraphs.extend(section.footer.paragraphs)
    for paragraph in paragraphs:
        for run in paragraph.runs:
            if ";" in run.text:
                run.text = run.text.replace(";", ",")


def p(doc: Document, text: str, style: str | None = None, bold_lead: str | None = None):
    para = doc.add_paragraph(style=style)
    if bold_lead and text.startswith(bold_lead):
        para.add_run(bold_lead).bold = True
        para.add_run(text[len(bold_lead) :])
    else:
        para.add_run(text)
    return para


def bullet(doc: Document, text: str, level: int = 0):
    return p(doc, text, "List Bullet" if level == 0 else "List Bullet 2")


def numbered(doc: Document, text: str, number: int):
    para = p(doc, f"{number}. {text}")
    para.paragraph_format.left_indent = Inches(0.24)
    para.paragraph_format.first_line_indent = Inches(-0.24)
    return para


def h(doc: Document, text: str, level: int = 1):
    return doc.add_heading(text, level=level)


TABLE_COUNTERS: dict[int, int] = {}


def table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    widths: list[float] | None = None,
    font_size: float = 8.5,
    caption: str | None = None,
):
    key = id(doc)
    number = TABLE_COUNTERS.get(key, 0) + 1
    TABLE_COUNTERS[key] = number
    cap = doc.add_paragraph()
    cap.style = doc.styles["Caption"]
    cap.paragraph_format.space_before = Pt(4)
    cap.paragraph_format.space_after = Pt(2)
    cap.paragraph_format.keep_with_next = True
    run = cap.add_run(f"Table {number}. {caption or 'Summary table'}")
    run.bold = True
    run.font.size = Pt(8.2)
    run.font.color.rgb = RGBColor.from_string(MUTED)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.autofit = False
    for j, value in enumerate(headers):
        c = t.rows[0].cells[j]
        c.text = value
        set_cell_shading(c, NAVY)
        set_cell_margins(c)
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for run in c.paragraphs[0].runs:
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
            run.font.size = Pt(font_size)
    set_repeat_table_header(t.rows[0])
    for ri, values in enumerate(rows):
        cells = t.add_row().cells
        for j, value in enumerate(values):
            cells[j].text = str(value)
            set_cell_margins(cells[j])
            cells[j].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            if ri % 2 == 1:
                set_cell_shading(cells[j], "F3F7FA")
            for para in cells[j].paragraphs:
                para.paragraph_format.space_after = Pt(1)
                para.paragraph_format.line_spacing = 1.0
                for run in para.runs:
                    run.font.size = Pt(font_size)
    if widths:
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    return t


def fig(doc: Document, path: Path, caption: str, width: float = 6.55):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.add_run().add_picture(str(path), width=Inches(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.keep_with_next = True
    r = cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(8.7)
    r.font.color.rgb = RGBColor.from_string(MUTED)


def page(doc: Document):
    doc.add_page_break()


def load_json(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def main_content(
    doc: Document,
    diagrams: dict[str, Path],
    metrics: dict,
    rf: dict,
    data: dict,
    rag: dict,
    report_only: bool = False,
) -> None:
    doc.add_paragraph("AI Prompt-Based Online News Chatbot", "Title")
    doc.add_paragraph("Complete Technical and Machine Learning Project Report", "Subtitle")
    doc.add_paragraph("Evidence snapshot • 26 December 2026", "Subtitle")
    p(doc, "Repository  bechosen-spec/ai-news-chatbot", bold_lead="Repository  ")
    p(doc, f"Verified source revision  {COMMIT}", bold_lead="Verified source revision  ")
    p(doc, "Frontend name  Naija Newsroom AI", bold_lead="Frontend name  ")
    p(doc, "Report version  1.0", bold_lead="Report version  ")
    p(doc, "Prepared by  [Author name not supplied]", bold_lead="Prepared by  ")
    p(doc, "Prepared for  [Client name not supplied]", bold_lead="Prepared for  ")
    p(
        doc,
        "Status  deployed application, production checks, research results, limitations, and reproducibility",
        bold_lead="Status  ",
    )
    p(
        doc,
        "Prepared from repository artifacts, a clean production browser session, read-only Vercel project views, and test executions. This report does not alter production data or services.",
    )
    page(doc)
    h(doc, "Evidence and interpretation guide")
    table(
        doc,
        ["Label", "Meaning"],
        [
            [
                "Repository verified",
                "Read from the pinned Git revision and tracked source or experiment artifact.",
            ],
            [
                "Test verified",
                "Passed during this report build on 26 Dec 2026. The exact command and scope are listed in Appendix G.",
            ],
            [
                "Production observed",
                "Seen from a clean Chrome session or Vercel dashboard on 26 Dec 2026. This is a time-bounded observation.",
            ],
            [
                "Historical record",
                "Reported in docs/deployment_plan.md from a prior execution. It was not independently re-queried in this report.",
            ],
            [
                "Not verified",
                "The report avoids inferring successful live behavior from source code or a READY state alone.",
            ],
        ],
        [1.5, 5.25],
        9,
        caption="Evidence interpretation guide",
    )
    p(
        doc,
        "The evidence manifest in reports/evidence_manifest.json maps the main conclusions to exact files, commands, and production observations. The report contains no credentials, private database URI, or user identity.",
    )
    h(doc, "Contents")
    for item in [
        "Executive summary",
        "1 Introduction",
        "2 Project context and requirements",
        "3 System design and research background",
        "4 Dataset and machine-learning methodology",
        "5 Machine-learning experiments and results",
        "6 News ingestion, retrieval, and chatbot",
        "7 Software implementation and data model",
        "8 Testing, deployment, and production verification",
        "9 Discussion and contributions",
        "10 Conclusion and recommendations",
        "References",
        "Appendix A — Complete ML evaluation metrics",
        "Appendix B — Confusion matrices and classification reports",
        "Appendix C — Selected model configuration and metadata",
        "Appendix D — Database schema dictionary",
        "Appendix E — API endpoint summary",
        "Appendix F — System diagram collection",
        "Appendix G — Actual software testing results",
        "Appendix H — Deployment evidence",
        "Appendix I — Selected UI screenshots",
        "Appendix J — Reproducibility instructions",
    ]:
        bullet(doc, item)
    page(doc)
    h(doc, "Figure and table registers", 2)
    index = doc.add_table(rows=1, cols=2)
    index.style = "Table Grid"
    index.autofit = False
    index.columns[0].width = Inches(3.25)
    index.columns[1].width = Inches(3.25)
    left, right = index.rows[0].cells
    left.width = Inches(3.25)
    right.width = Inches(3.25)
    left.paragraphs[0].add_run("Figures").bold = True
    right.paragraphs[0].add_run("Tables").bold = True
    figure_titles = [
        "1 System architecture",
        "2 Use case model",
        "3 Dataset category and length distributions",
        "4 ML pipeline",
        "5 Accuracy comparison",
        "6 Macro precision",
        "7 Macro recall",
        "8 F1 comparison",
        "9 LinearSVC confusion matrix",
        "10 Random Forest confusion matrix",
        "11 Per-class performance",
        "12 Training time",
        "13 Inference time",
        "14 Model size",
        "15 Ingestion activity",
        "16 Ingestion and SVM sequence",
        "17 RAG pipeline",
        "18 Retrieval comparison",
        "19 Chat activity",
        "20 RAG chat sequence",
        "21 Citation validation sequence",
        "22 Conversation history sequence",
        "23 Application components",
        "24 Database ERD",
        "25 Cloud deployment",
        "Appendix F diagrams F-1 through F-19",
        "Appendix I production screenshots I-1 through I-8",
    ]
    table_titles = [
        "1 Evidence interpretation guide",
        "2 Executive decision summary",
        "3 Stakeholder actors and boundaries",
        "4 Functional requirements",
        "5 Nonfunctional requirements",
        "6 Use case specifications",
        "7 Acceptance and evidence matrix",
        "8 Architecture tradeoffs",
        "9 Dataset cleaning and partitions",
        "10 Held-out model comparison",
        "11 Class-level classifier performance",
        "12 API endpoint inventory",
        "13 Database schema dictionary",
        "14 Current test strategy and results",
        "15 Deployment identity and limits",
        "16 Proposal ambitions and implementation",
        "17 Appendix A ML metrics",
        "18 Linear SVM confusion counts",
        "19 Linear SVM classification report",
        "20 Random Forest confusion counts",
        "21 Random Forest classification report",
        "22 Selected model metadata",
        "23 Database schema reference",
        "24 API endpoint summary",
        "25 Actual software test results",
        "26 Deployment evidence and boundaries",
    ]
    for cell, entries in ((left, figure_titles), (right, table_titles)):
        for value in entries:
            para = cell.add_paragraph(value)
            para.paragraph_format.space_after = Pt(1)
            for run in para.runs:
                run.font.size = Pt(7.7)
    p(
        doc,
        "Page numbers are printed in the footer. Headings are structured as Word styles for navigation and editing. The figure and table registers identify numbered items and appendix collections.",
    )
    page(doc)

    h(doc, "Executive summary")
    p(
        doc,
        "The project is a deployed React and FastAPI news application that presents publisher-attributed Nigerian news metadata, a five-topic classifier, persistent account and conversation features, administration tools, and a retrieval-grounded chat workflow. The web interface is titled Naija Newsroom AI. The backend is an ASGI application packaged as a Vercel Python function, with PostgreSQL persistence hosted by Neon according to the deployment record.",
    )
    p(
        doc,
        "The interface and API were tested in a clean Chrome context against the currently assigned custom frontend domain. The apex domain redirects to www, and the www production site returned HTTP 200. Its JavaScript and CSS returned HTTP 200, public news requests returned HTTP 200, and live cards rendered. The signed-out account probe returned 401 as expected. Mobile emulation at 390 pixels showed no horizontal overflow. This verifies public rendering from this Mac’s authorized browser path, while leaving the user’s phone route and device-specific TLS path unproven.",
    )
    p(
        doc,
        "The core supervised-learning experiment used a pinned BBC News dataset revision. After duplicate removal, 2,090 English articles were split into 1,463 training, 313 validation, and 314 test items. A LinearSVC pipeline achieved test accuracy 0.9809 and macro F1 0.9800. A 200-tree Random Forest achieved accuracy 0.9618 and macro F1 0.9608. Model selection used validation macro F1. The selected LinearSVC bundle is 972,734 bytes and its metadata records SHA-256. These are results on the BBC dataset, not on Nigerian news.",
    )
    p(
        doc,
        "The deployed news connector is the Punch Newspapers RSS feed. It stores publisher metadata and bounded excerpts, not full articles. Retrieval uses a lexical BM25-style score with title, freshness, and source-diversity adjustments. In the saved eight-query evaluation, BM25 and keyword retrieval had identical Precision@3, Recall@3, and MRR. The small experiment showed a lower measured mean local latency for BM25, but it did not show a ranking-quality gain. Citation identifiers are checked against retrieved evidence. That check verifies ID provenance, not independent factual truth.",
    )
    p(
        doc,
        "Current production evidence has changed since the repository’s older deployment narrative. Vercel shows the backend production deployment at source commit 314917f, ready in IAD1 with Python 3.13, a 53.4 MB function bundle, and a maximum duration of 300 seconds. Vercel shows the custom frontend apex and www domains as valid, with the apex redirecting to www. The frontend production deployment shown in the dashboard is on commit 1a98cc7. The diff to 314917f changes README and environment/deployment documentation only, leaving the deployed frontend application code unchanged across that interval.",
    )
    p(
        doc,
        "A prior deployment record reports that Neon reached Alembic revision 0004_application_auth and lists schema object counts. Those counts are included as historical deployment evidence, not as a fresh database query. No database operation was performed for this report. The production cron schedule is configured daily at 05:00 UTC and limits ingestion to 50 items, but no live cron run was observed. Current Vercel documentation describes Cron Jobs as a legacy path migrating to Schedules. The existing route remains supported according to Vercel’s published migration notice [8].",
    )
    h(doc, "1.1 Executive decision summary", 2)
    table(
        doc,
        ["Area", "Evidence-based finding", "Boundary"],
        [
            [
                "User experience",
                "Live homepage, news listing, article page, login, and registration routes render on the custom domain.",
                "Production chat and admin screens require authentication. No production admin account was used in this report.",
            ],
            [
                "Classifier",
                "LinearSVC is the selected saved artifact with 0.9800 test macro F1 on BBC News.",
                "Historical English BBC corpus does not validate Nigerian-domain performance or bias.",
            ],
            [
                "Retrieval",
                "BM25-style ranking, metadata citations, bounded evidence, and limitations are implemented.",
                "Eight-query single-publisher test does not establish a quality improvement or factual correctness.",
            ],
            [
                "Hosting",
                "Vercel hosts frontend and FastAPI. Current backend function is below the documented Python bundle cap.",
                "Runtime peak memory, remote cold starts, and full production provider trace were not measured.",
            ],
            [
                "Data",
                "Neon / PostgreSQL is the documented production database and migration target.",
                "Current database schema was not re-queried; documented counts are historical.",
            ],
        ],
        [1.1, 3.15, 2.5],
        8.2,
        caption="Executive decision summary",
    )

    h(doc, "1. Introduction")
    h(doc, "1.1 Project overview and background", 2)
    p(
        doc,
        "AI Prompt-Based Online News Chatbot is the project title for Naija Newsroom AI, a web application that combines Nigerian news discovery with an optional question-answering experience. Online publishers distribute a high volume of stories across websites and feeds. Readers can face information overload, fragmented search, and difficulty locating a small set of relevant articles. Topic classification and information retrieval can organize stories, while natural-language questions can make retrieval easier to express. Generated answers still need evidence links and clear limits because retrieval and generation can produce incomplete or unsupported results [3, 4].",
    )
    p(
        doc,
        "The Nigerian context makes publisher coverage, freshness, source attribution, and language variety important. The current implementation uses a Punch RSS source for ingestion and a British English BBC dataset for its initial topic classifier. These are useful engineering components, while the classifier’s benchmark does not measure Nigerian-news accuracy. The application presents the publisher link and a single-source limitation when its retrieved evidence has narrow coverage.",
    )
    h(doc, "1.2 Problem statement", 2)
    p(
        doc,
        "Readers need a practical way to browse publisher-attributed stories, narrow news by topic, and ask questions whose answers point back to retrieved records. A combined news index and grounded chat interface can improve navigation. The engineering problem includes data freshness, duplicate handling, source provenance, topic classification, account security, and transparent treatment of insufficient evidence. The system addresses discovery and navigation. It does not establish factual truth, misinformation detection, or political-bias measurement.",
    )
    h(doc, "1.3 Aim and objectives", 2)
    p(
        doc,
        "No separate academic proposal document was present in the tracked repository. The aim below is reconstructed from the Phase 1 and Phase 2C implementation summaries and the current application. It is not presented as a verbatim historical proposal.",
    )
    p(
        doc,
        "The reconstructed project aim is to implement and evaluate a web-based Nigerian news discovery application with topic classification and source-grounded conversational retrieval.",
    )
    for number, item in enumerate(
        [
            "Build a responsive browser interface for public news search, filtering, article details, accounts, chat, and administration.",
            "Train and compare TF-IDF LinearSVC and Random Forest topic classifiers, then select a saved model using validation results.",
            "Ingest publisher RSS metadata with bounded requests, deduplication, classification, persistence, and operational run records.",
            "Implement lexical retrieval, optional structured LLM generation, citation-ID validation, and explicit evidence limitations.",
            "Protect sessions and administrative actions with password hashing, authorization, cookies, CSRF checks, and origin validation.",
            "Test the software and document production behavior with evidence boundaries and reproducible experiment artifacts.",
        ],
        start=1,
    ):
        numbered(doc, item, number)
    h(doc, "1.4 Scope, significance, and technology", 2)
    p(
        doc,
        "The delivered scope covers a public news index and article views, five-topic classification, registration and login, persistent conversations, retrieval-grounded chat, browser speech controls, admin workflows, scheduled bounded ingestion, and deployment on Vercel with PostgreSQL documented through Neon. Multi-publisher collection, Nigerian-language classification, fact-checking, political-bias measurement, vector embeddings, and permanent workers remain outside the verified scope. The project is useful as a client demonstration and as a reproducible engineering baseline for later Nigerian-domain research. Its research value depends on keeping benchmark claims separate from local-domain validation.",
    )
    p(
        doc,
        "The stack includes Python, FastAPI, scikit-learn, React, TypeScript, Tailwind CSS, PostgreSQL, Neon, Vercel, an optional OpenAI Responses API adapter, and retrieval-augmented generation. The supported production browser path and backend deployment are documented in Chapter 8. This report is organized into requirements, architecture, machine-learning methodology and results, ingestion and RAG, software implementation, testing and deployment, discussion, conclusions, references, and appendices.",
    )

    h(doc, "2. Project context and requirements")
    h(doc, "2.1 Problem and purpose", 2)
    p(
        doc,
        "The application organizes Nigerian news into browseable topics and offers a question-answering interface that can point users to retrieved publisher records. This is a software system for discovery and source navigation. It does not certify the truth of claims, detect fake news, assign a political-bias score, or independently fact-check reporting.",
    )
    h(doc, "2.2 Stakeholders and actors", 2)
    table(
        doc,
        ["Actor", "Interest / interaction", "Boundary"],
        [
            [
                "Visitor",
                "Browse, search, filter, and read public news metadata.",
                "No account required for public routes.",
            ],
            [
                "Registered reader",
                "Manage account, ask questions, review citations and conversation history.",
                "Session ownership is enforced by the API.",
            ],
            [
                "Administrator",
                "Inspect sources and runs, ingest, correct labels, and soft-delete stories.",
                "Server-side role and CSRF checks protect mutations.",
            ],
            [
                "Publisher RSS",
                "Provides titles, links, dates, and bounded feed text.",
                "External input subject to feed availability and terms.",
            ],
            [
                "Optional AI provider",
                "Receives bounded prompt and retrieved evidence when configured.",
                "Provider calls are disabled by default in checked-in configuration.",
            ],
            [
                "Vercel schedule",
                "Makes a bounded HTTP request to the ingestion route.",
                "No permanent worker is implied.",
            ],
        ],
        [1.15, 3.05, 2.85],
        8.0,
        caption="Stakeholder actors and boundaries",
    )
    h(doc, "2.3 Functional requirements", 2)
    table(
        doc,
        ["ID", "Requirement", "Implementation evidence"],
        [
            ["FR-001", "Browse public stories and topic categories.", "Homepage and news index."],
            ["FR-002", "Search and filter article records.", "News API and filter controls."],
            [
                "FR-003",
                "Open an article detail view with publisher attribution.",
                "Article route, URL and excerpt fields.",
            ],
            [
                "FR-004",
                "Classify submitted or ingested text into five topics.",
                "Saved TF-IDF + LinearSVC service.",
            ],
            [
                "FR-005",
                "Register, sign in, update profile, and sign out.",
                "Auth endpoints and cookie sessions.",
            ],
            [
                "FR-006",
                "Ask an authenticated news question.",
                "Chat route with retrieval orchestration.",
            ],
            [
                "FR-007",
                "Return evidence citations and state retrieval limits.",
                "Citation IDs and response limitations.",
            ],
            [
                "FR-008",
                "List, reopen, and delete owned conversations.",
                "Owner-scoped conversation APIs.",
            ],
            [
                "FR-009",
                "Offer browser speech recognition and synthesis controls.",
                "Browser capability wrappers and fallback UI.",
            ],
            [
                "FR-010",
                "Review source state and ingestion runs.",
                "Administrator overview and run endpoints.",
            ],
            [
                "FR-011",
                "Trigger bounded ingestion and review failures.",
                "Admin route, cron route, run/failure records.",
            ],
            [
                "FR-012",
                "Correct an article category or soft-delete a record.",
                "Role-protected routes and audit history.",
            ],
        ],
        [0.75, 3.2, 3.1],
        7.8,
        caption="Functional requirements and implementation evidence",
    )
    h(doc, "2.4 Nonfunctional requirements", 2)
    table(
        doc,
        ["ID", "Quality attribute", "Implemented evidence and limitation"],
        [
            [
                "NFR-01",
                "Security and privacy",
                "Hashed passwords, opaque secure sessions, CSRF and origin checks; no production security scan in this report.",
            ],
            [
                "NFR-02",
                "Data integrity",
                "Relational constraints, Alembic revisions, transactions, and soft-delete/audit flows.",
            ],
            [
                "NFR-03",
                "Performance",
                "Saved local model/retrieval timings; no production load or latency test.",
            ],
            [
                "NFR-04",
                "Reliability",
                "Bounded ingestion, structured failures, timeouts, and safe provider errors.",
            ],
            [
                "NFR-05",
                "Scalability",
                "Stateless Vercel functions and PostgreSQL; process-local login limiter needs shared enforcement.",
            ],
            [
                "NFR-06",
                "Maintainability",
                "Typed React and FastAPI modules, service boundaries, tests, and migration history.",
            ],
            [
                "NFR-07",
                "Accessibility",
                "Responsive layout and native form controls; no formal accessibility audit was run.",
            ],
            [
                "NFR-08",
                "Transparency",
                "Publisher attribution, citation allowlist, and visible evidence limitations.",
            ],
            [
                "NFR-09",
                "Reproducibility",
                "Pinned data revision, seed, saved artifacts/metrics, and verified repository revision.",
            ],
        ],
        [0.75, 1.5, 4.8],
        7.6,
        caption="Nonfunctional requirements and evidence limits",
    )
    h(doc, "2.5 Use case specifications", 2)
    table(
        doc,
        ["Use case / actor", "Precondition", "Main flow", "Alternate flow", "Postcondition"],
        [
            [
                "Browse news / Visitor",
                "Site is reachable.",
                "Open index, filter, open result.",
                "Empty result state.",
                "Public story view shown.",
            ],
            [
                "Search news / Visitor",
                "Search route available.",
                "Submit terms and filters.",
                "No matches or invalid filter.",
                "Matching list or empty state.",
            ],
            [
                "Register / Visitor",
                "Valid fields and allowed origin.",
                "Submit, hash password, create session.",
                "Conflict or validation error.",
                "Account/session created.",
            ],
            [
                "Login / Visitor",
                "Existing account.",
                "Submit credentials and CSRF token.",
                "Invalid credentials or rate limit.",
                "Authenticated session issued.",
            ],
            [
                "Ask AI / Reader",
                "Valid session and owned conversation.",
                "Retrieve evidence, optionally generate, validate, save.",
                "No evidence or provider disabled/error.",
                "Answer or safe limitation stored.",
            ],
            [
                "View citations / Reader",
                "Answer has retrieved evidence IDs.",
                "Open linked publisher record.",
                "Citation ID rejected or record unavailable.",
                "Source context is displayed.",
            ],
            [
                "Continue history / Reader",
                "Owned conversation exists.",
                "List conversations and load selected turns.",
                "Unknown or non-owned ID rejected.",
                "Only owner-scoped history returned.",
            ],
            [
                "Use voice / Reader",
                "Browser API and permission available.",
                "Capture speech or speak response.",
                "Unsupported API or permission denied.",
                "Text input/output remains available.",
            ],
            [
                "Manage article / Admin",
                "Administrator session and CSRF token.",
                "Correct category or soft-delete.",
                "Unauthorized or validation error.",
                "Change and audit record stored.",
            ],
            [
                "Trigger ingestion / Admin or schedule",
                "Admin session or valid cron secret.",
                "Fetch bounded feed, deduplicate, classify, persist.",
                "Feed error recorded in run failure.",
                "Run summary is persisted.",
            ],
        ],
        [1.0, 1.15, 1.9, 1.45, 1.4],
        7.0,
        caption="Use case specification summary",
    )
    h(doc, "2.6 Implemented scope", 2)
    for s in [
        "Public homepage, searchable and filterable news index, article detail pages, source links, and topic labels.",
        "Email and password registration, login, profile update, opaque sessions, logout, conversation ownership, and persistent chat history.",
        "Administrator overview, source/run visibility, bounded ingestion, article category correction, and soft deletion with audit history.",
        "A serialized TF-IDF LinearSVC model loaded at backend startup without training during request handling.",
        "Lexical BM25-style retrieval, single-source limitation reporting, structured generation adapter, citation-ID validation, and a disabled-provider mode.",
        "Browser speech recognition and speech synthesis controls with a user-facing unsupported-browser fallback.",
    ]:
        bullet(doc, s)
    h(doc, "2.7 Out-of-scope or proposed capability", 2)
    p(
        doc,
        "Semantic embedding retrieval, pgvector, multi-publisher coverage, Nigerian-language classification, political-bias measurement, misinformation detection, full article mirroring, a permanent background worker, and long-running durable workflows are not evidenced as deployed capabilities. They remain possible future work. The system should not be described using those claims.",
    )
    h(doc, "2.8 Acceptance and evidence matrix", 2)
    table(
        doc,
        ["Requirement", "Current evidence", "Status"],
        [
            [
                "Actual rendered website",
                "Clean production Chrome screenshots and page/resource checks.",
                "Verified for public routes",
            ],
            [
                "Model results",
                "Saved JSON, CSV, confusion matrices, and exact artifact hash.",
                "Verified from repository",
            ],
            [
                "Persistent application schema",
                "Alembic chain and prior production verification note.",
                "Migration history verified; live count historical",
            ],
            ["Full-stack tests", "39 backend, 9 Vitest, 2 Playwright on this revision.", "Passed"],
            [
                "Production admin operations",
                "Unauthenticated route redirects to login.",
                "Not exercised in production",
            ],
            [
                "Scheduled ingestion",
                "Vercel cron entry and protected endpoint code.",
                "Configured; run not observed",
            ],
        ],
        [2.0, 3.8, 1.3],
        8.5,
        caption="Acceptance and evidence matrix",
    )
    fig(
        doc,
        diagrams["01_system_architecture"],
        "Figure 1. Current system architecture. The LLM integration is optional and configured server-side.",
    )

    h(doc, "3. System design and research background")
    h(doc, "3.1 User and service boundaries", 2)
    p(
        doc,
        "The browser loads static React assets from Vercel. Frontend API calls use a same-origin /api path, which the frontend project rewrites to the FastAPI deployment. FastAPI routes apply request schemas, authentication dependencies, service boundaries, and database sessions. The backend reads a serialized classifier and accesses PostgreSQL. A daily schedule or an administrator action can trigger bounded RSS ingestion. An OpenAI Responses API adapter is available when configured, but the checked-in default is disabled. This follows the project’s source architecture [E1–E5].",
    )
    h(doc, "3.2 Design principles and research", 2)
    p(
        doc,
        "Linear support-vector machines are a well-established margin-based classifier for sparse high-dimensional features [1]. Random forests aggregate randomized tree predictors and provide a contrasting nonlinear ensemble baseline [2]. TF-IDF weights are the standard term-frequency and inverse-document-frequency transformation used by scikit-learn’s text feature extraction implementation [12].",
    )
    p(
        doc,
        "BM25 is a probabilistic-relevance ranking family with document-length normalization and saturation behavior [3]. Retrieval-augmented generation provides a general design pattern in which an external evidence store conditions generated responses [4]. This application uses a smaller lexical metadata-retrieval design. It should not be equated with the dense Wikipedia-based research system in the original RAG paper.",
    )
    h(doc, "3.3 System context and use cases", 2)
    fig(
        doc,
        diagrams["02_use_case"],
        "Figure 2. Reader, administrator, RSS publisher, and optional model-provider interactions. Use cases reflect implemented routes and pages.",
    )
    p(
        doc,
        "The reader can browse without an account. Chat and account tools require a session. Administrator actions require the server-side administrator role, with protected state changes carrying CSRF validation. Publisher RSS is an external input to ingestion. OpenAI is an optional external dependency and is not needed for public news routes.",
    )
    h(doc, "3.4 Architectural tradeoffs", 2)
    table(
        doc,
        ["Choice", "Benefit", "Tradeoff / risk"],
        [
            [
                "React SPA + Vercel static hosting",
                "Independent static delivery and client navigation.",
                "The API proxy and SPA fallback must remain correctly ordered.",
            ],
            [
                "FastAPI Python function",
                "Retains the existing ASGI application and Python ML stack.",
                "Cold starts and process-local state require serverless-aware operations.",
            ],
            [
                "Managed PostgreSQL",
                "Shared durable storage across instances.",
                "Connection pooling, migration discipline, and backup/restore must be managed.",
            ],
            [
                "Serialized TF-IDF SVM",
                "Small artifact and fast local inference; no training at startup.",
                "Domain shift and uncalibrated decision scores remain.",
            ],
            [
                "Metadata BM25-style search",
                "No embedding service or vector index required.",
                "Lexical mismatch and single-publisher recall limit evidence coverage.",
            ],
        ],
        [1.55, 2.55, 2.95],
        8.2,
        caption="Architecture tradeoffs",
    )

    h(doc, "4. Dataset and machine-learning methodology")
    h(doc, "4.1 Dataset provenance and ethical constraints", 2)
    p(
        doc,
        "The source is SetFit/bbc-news pinned to revision 9c31f7087a8c225be8b4c420d70216ef1f121eb0. The dataset card describes 2,225 BBC News articles published in 2004–2005 and states that the BBC retains article-content rights. Raw text is excluded from Git. The report relies on derived counts and metrics rather than reproducing article text [18, E6].",
    )
    h(doc, "4.2 Cleaning and partitioning", 2)
    table(
        doc,
        ["Step", "Observed value"],
        [
            ["Input records", "2,225"],
            ["Missing text / empty rows", "0 / 0"],
            ["Exact duplicates removed", "101"],
            ["Near duplicates removed", "34 using 64-bit trigram SimHash, Hamming distance ≤3"],
            ["Usable records", "2,090"],
            ["Stratified split", "1,463 train / 313 validation / 314 test"],
            ["Random seed", "42"],
            ["Class counts", "Business 501, entertainment 366, politics 397, sport 493, tech 333"],
            ["Article length (words)", "Min 90, median 334.5, mean 389.4, p95 741.1, max 4,492"],
        ],
        [2.1, 4.95],
        9,
        caption="Dataset cleaning and partition counts",
    )
    p(
        doc,
        "Global exact and conservative near-duplicate removal was done before a seeded stratified 70/15/15 split. The manifest records a dataset-content hash and training revision. The test partition is reserved for final metrics. The retrieved dataset has no open license stated in its saved report, so the raw text is not bundled with this deliverable.",
    )
    fig(
        doc,
        FIG / "dataset_overview.png",
        "Figure 3. Dataset category counts and article-length distribution. Length is measured as whitespace-separated tokens in the saved cleaned records.",
    )
    h(doc, "4.3 TF-IDF and classifiers", 2)
    p(
        doc,
        "The selected text pipeline uses lowercasing, Unicode accent stripping, English stopword removal, word unigrams and bigrams, sublinear term frequency, smoothed inverse document frequency, L2 normalization, minimum document frequency 2, maximum document frequency 0.95, and a 20,000 feature cap. The vectorizer feeds a LinearSVC classifier with C=0.5, balanced class weights, random_state 42, and squared-hinge loss. The deployed class scores are decision-function margins, not calibrated probabilities.",
    )
    p(
        doc,
        "The RandomForestClassifier baseline uses 200 trees, unlimited maximum depth, square-root feature sampling, balanced bootstrap class weights, and the vectorizer configuration saved in the fitted pipeline. Its larger sparse-feature representation has a different memory and latency profile. Details are in the saved pipeline and metadata [E7].",
    )
    h(doc, "4.4 Evaluation definitions", 2)
    p(
        doc,
        "For a class, precision = TP/(TP+FP), recall = TP/(TP+FN), and F1 = 2·precision·recall/(precision+recall). Accuracy is correct predictions divided by all test predictions. Macro averages weight the five classes equally. Weighted averages weight each class by test support. The confusion matrix rows are actual classes and columns are predicted classes. Training time is the recorded fit duration; inference milliseconds per article are from the saved benchmark and are not cloud latency.",
    )
    p(
        doc,
        "TF-IDF can be written as tfidf(t,d) = tf_sublinear(t,d) × idf(t), where tf_sublinear(t,d)=1+log(tf(t,d)) when tf(t,d)>0 and idf(t)=log((1+N)/(1+df(t)))+1 under smoothed IDF. N is the training corpus size and df(t) is the number of training documents containing term t. These values are learned from the fit data, not from the test set.",
    )
    fig(
        doc,
        diagrams["16_ml_pipeline"],
        "Figure 4. Dataset, feature extraction, validation-based model selection, held-out evaluation, and selected artifact flow.",
    )

    h(doc, "5. Machine-learning experiments and results")
    h(doc, "5.1 Main held-out test comparison", 2)
    table(
        doc,
        ["Metric", "Linear SVM", "Random Forest", "Interpretation"],
        [
            ["Accuracy", "0.9809", "0.9618", "SVM +1.91 percentage points"],
            ["Macro precision", "0.9786", "0.9619", "Equal-class average"],
            ["Macro recall", "0.9824", "0.9604", "Equal-class average"],
            ["Macro F1", "0.9800", "0.9608", "SVM +0.0192"],
            ["Weighted F1", "0.9810", "0.9616", "Support-weighted average"],
            ["Training time", "2.5878 s", "3.8322 s", "Recorded local experiment time"],
            [
                "Inference",
                "0.6787 ms/article",
                "0.8299 ms/article",
                "Recorded per-article benchmark",
            ],
            ["Artifact size", "972,734 B", "3,985,932 B", "Serialized fitted model files"],
            ["Validation macro F1", "0.9929", "0.9582", "Selection criterion"],
        ],
        [1.45, 1.35, 1.35, 2.9],
        8.4,
        caption="Held-out model comparison",
    )
    p(
        doc,
        "The saved experiment JSON, CSV comparison, model-selection record, and selected-model metadata agree on the main values. The SVM test macro F1 exceeds the Random Forest by approximately 0.0192 absolute, or 1.92 percentage points. The deployment choice followed the highest validation macro F1 rather than a test-set search [E7–E10].",
    )
    figs = [
        (
            ROOT / "ml/results/figures/accuracy_comparison.png",
            "Figure 5. Test accuracy comparison from the original experiment.",
        ),
        (
            FIG / "macro_precision_comparison.png",
            "Figure 6. Macro precision calculated from saved model metrics.",
        ),
        (
            FIG / "macro_recall_comparison.png",
            "Figure 7. Macro recall calculated from saved model metrics.",
        ),
        (
            ROOT / "ml/results/figures/f1_comparison.png",
            "Figure 8. Saved F1 comparison. Macro and weighted values are reported in the metrics table.",
        ),
    ]
    for path, caption in figs:
        fig(doc, path, caption)
    h(doc, "5.2 Class-level behavior and confusion matrices", 2)
    table(
        doc,
        ["Category", "Support", "SVM precision", "SVM recall", "SVM F1", "RF F1"],
        [
            ["Business", "75", "1.0000", "0.9467", "0.9726", "0.9600"],
            ["Entertainment", "55", "1.0000", "0.9818", "0.9908", "0.9630"],
            ["Politics", "60", "0.9672", "0.9833", "0.9752", "0.9402"],
            ["Sport", "74", "1.0000", "1.0000", "1.0000", "0.9801"],
            ["Tech", "50", "0.9259", "1.0000", "0.9615", "0.9608"],
        ],
        [1.15, 0.75, 1.35, 1.25, 1.15, 1.15],
        8.1,
        caption="Class-level classifier performance",
    )
    p(
        doc,
        "For SVM, 71 of 75 business examples were correctly classified; two were predicted politics and two tech. One entertainment and one politics example were predicted tech. All 74 sport examples and all 50 tech examples were correctly classified in the saved matrix. For Random Forest, the largest recorded off-diagonal count is politics predicted sport (3); category-specific details are in Appendix B. Counts describe the test partition only.",
    )
    fig(
        doc,
        ROOT / "ml/results/figures/svm_confusion_matrix.png",
        "Figure 9. LinearSVC confusion matrix. Rows are actual categories; columns are predictions.",
    )
    fig(
        doc,
        ROOT / "ml/results/figures/rf_confusion_matrix.png",
        "Figure 10. Random Forest confusion matrix. Rows are actual categories; columns are predictions.",
    )
    fig(
        doc,
        ROOT / "ml/results/figures/per_class_performance.png",
        "Figure 11. Per-class precision, recall, and F1 from the saved evaluation.",
    )
    h(doc, "5.3 Efficiency comparison", 2)
    for path, caption in [
        (
            ROOT / "ml/results/figures/training_time_comparison.png",
            "Figure 12. Recorded training duration.",
        ),
        (
            ROOT / "ml/results/figures/inference_time_comparison.png",
            "Figure 13. Recorded local inference time per article.",
        ),
        (
            FIG / "model_size_comparison.png",
            "Figure 14. Serialized artifact size derived from the saved metrics.",
        ),
    ]:
        fig(doc, path, caption)
    p(
        doc,
        "The SVM artifact is about 0.93 MiB versus about 3.81 MiB for the Random Forest artifact. The result supports the current bundle choice for this small text-classification task. The local inference benchmark is not a Vercel service-level measurement, and the report does not extrapolate it to concurrent requests or cold starts.",
    )
    h(doc, "5.4 Selection rationale and limitations", 2)
    p(
        doc,
        "The LinearSVC pipeline has better validation macro F1, test macro F1, test accuracy, recorded training duration, per-article inference duration, and serialized size than the saved forest baseline. This supports choosing it for the current five-label topic task. The experiment is historical and small. Its test is from a single English publisher dataset from 2004–2005. It does not measure Nigerian news domain performance, multilingual coverage, class calibration, editorial bias, truthfulness, or future-topic drift. A separate Nigerian-domain held-out dataset is needed before representing these results as local production accuracy.",
    )

    h(doc, "6. News ingestion, retrieval, and chatbot")
    h(doc, "6.1 Ingestion and content boundary", 2)
    p(
        doc,
        "The configured source is Punch Newspapers’ official latest-news RSS feed. Ingestion is bounded by a 50-item limit and uses retry/timeout settings from the environment configuration. It saves publisher metadata and excerpts within the configured 1,500-character maximum, plus source URL, publication timestamps, content hash, category, model prediction, ingestion-run summary, and failure rows. Article detail pages send readers to the publisher for full coverage. There is no evidence of a second production publisher in the current source configuration.",
    )
    fig(
        doc,
        diagrams["04_news_ingestion_activity"],
        "Figure 15. Ingestion activity, including authorization and duplicate-aware persistence.",
    )
    fig(
        doc,
        diagrams["08_ingestion_svm_sequence"],
        "Figure 16. Scheduled or administrator ingestion through the existing classifier and persistence services.",
    )
    h(doc, "6.2 Retrieval mechanics", 2)
    p(
        doc,
        "The retriever selects up to 500 active, non-deleted articles with retrieval metadata. It applies source, category, and publication-date filters when requested. Query terms are normalized and deduplicated. BM25-style scoring uses term document frequency, document-length normalization with k1=1.2 and b=0.75, a title-term bonus, and a bounded freshness component. The reranker lowers repeated-source positions and removes duplicate URLs and content hashes. The final evidence list is capped at six. A single-source match adds an explicit cross-source-corroboration limitation.",
    )
    p(
        doc,
        "The study fixture contained 12 Punch title/URL records and eight manually judged queries. It intentionally excluded article bodies. Keyword and BM25 both had Precision@3=0.3333, Recall@3=1.0, and MRR=1.0. Saved average measured latency was 6.03 ms and 4.16 ms respectively. Three of three citation validator cases passed, including rejection of fabricated and missing citations. The evaluation did not call a live LLM because no key was configured [E11].",
    )
    fig(
        doc,
        diagrams["17_rag_pipeline"],
        "Figure 17. Lexical retrieval, optional generation, citation validation, and safe response behavior.",
    )
    fig(
        doc,
        ROOT / "ml/results/rag/retrieval_comparison.png",
        "Figure 18. Original eight-query retrieval comparison. Equal relevance metrics do not show a ranking-quality improvement.",
    )
    h(doc, "6.3 Generation and citation policy", 2)
    p(
        doc,
        "The provider adapter sends a strict JSON Schema request to the Responses endpoint. The schema requires answer text, citation IDs, and limitations, with no additional fields. Requests set store=false, apply configured maximum output tokens, a bounded timeout, and at most the configured retry count. The provider can be disabled. If evidence is empty, the application returns an insufficient-evidence response. If a returned citation identifier is not in the retrieved evidence set, the answer is suppressed. These controls constrain provenance and output shape, but do not independently verify that a supported sentence is factually correct [15, E12].",
    )
    p(
        doc,
        "Checked-in defaults set LLM_PROVIDER=disabled, LLM_MODEL=gpt-4o-mini, a 20-second request timeout, two attempts, and a 700-token output cap. The provider API key is server-side configuration. These are source defaults, not a claim about current production environment values or a provider call observed during this report.",
    )
    fig(
        doc,
        diagrams["05_chatbot_activity"],
        "Figure 19. Chat request lifecycle and no-evidence handling.",
    )
    fig(
        doc,
        diagrams["09_rag_chat_sequence"],
        "Figure 20. Conversation loading, evidence retrieval, optional generation, validation, and persistence.",
    )
    fig(
        doc,
        diagrams["10_citation_validation_sequence"],
        "Figure 21. Citation IDs are checked against the current retrieval allowlist before a response is returned.",
    )
    h(doc, "6.4 Production interaction observation", 2)
    p(
        doc,
        "An authenticated production Chrome session displayed a question asking about sports news that day and an answer referring to women’s sports achievements in 2026. The visible answer linked to a Punch Newspapers item titled Women who redefined Nigerian sports in 2026 and displayed a single-source limitation. This is evidence that a stored interaction and citation card were visible in the signed-in browser. The report did not inspect a provider trace, network request payload, or provider billing record, so it does not label the response as a newly generated live OpenAI call. The screenshot is omitted because the authenticated view showed the user’s account identity.",
    )
    h(doc, "6.5 Prompt-injection and memory boundaries", 2)
    p(
        doc,
        "The prompt template separates system instructions, question, bounded conversation history, and retrieved evidence. Retrieved content is treated as untrusted evidence and output citations are allowlisted. This is a useful control, though it is not a complete prompt-injection guarantee. Conversation records are stored in PostgreSQL and checked against the session owner. Cross-user access is denied in the API service and covered by tests. The app does not store LLM provider-side conversations by setting store=false in the request.",
    )

    h(doc, "7. Software implementation and data model")
    h(doc, "7.1 Frontend", 2)
    p(
        doc,
        "The interface uses React 18, TypeScript, Vite, React Router, Tailwind CSS, reusable news cards and citation components, an API client with credentialed requests, an authentication context, and protected routes. Public routes cover home, news index, and article detail. Account, chat, and administration pages are separate route modules. Vite emits static HTML, JavaScript, and CSS. The Vercel frontend rewrites /api/* before the catch-all SPA fallback. React is structured as a component-based UI framework [11].",
    )
    h(doc, "7.2 Backend", 2)
    p(
        doc,
        "FastAPI exposes typed route handlers and response models. The ASGI application mounts health, news, ML, authentication, chat, admin, and cron routes. SQLAlchemy models use request-scoped sessions. Alembic manages schema revisions. Services separate RSS parsing, ingestion, classification, retrieval, RAG prompting, citation validation, and provider adaptation. FastAPI’s ASGI and typed route design is documented by its official project [14].",
    )
    fig(
        doc,
        diagrams["14_component_diagram"],
        "Figure 23. Application component boundaries. Request handlers use services and persistence rather than duplicating model or retrieval logic.",
    )
    h(doc, "7.3 API inventory", 2)
    endpoints = [
        ["GET", "/health", "Health status", "Public"],
        ["GET", "/api/v1/news", "Paginated articles / filters", "Public"],
        ["GET", "/api/v1/news/search", "Search articles", "Public"],
        ["GET", "/api/v1/news/categories", "Category list", "Public"],
        ["GET", "/api/v1/news/sources", "Source list", "Public"],
        ["GET", "/api/v1/news/{article_id}", "Article detail / excerpt", "Public"],
        ["GET", "/api/v1/ml/model-info", "Model metadata", "Public"],
        ["POST", "/api/v1/ml/classify", "Classify submitted text", "Public"],
        ["POST", "/api/v1/auth/register", "Create account / session", "Public + CSRF/origin"],
        ["POST", "/api/v1/auth/login", "Create session", "Public + CSRF/origin"],
        ["POST", "/api/v1/auth/logout", "Revoke session", "Session + CSRF"],
        ["GET", "/api/v1/auth/me", "Current profile", "Session"],
        ["GET", "/api/v1/auth/csrf", "Issue session-bound CSRF token", "Session"],
        ["PATCH", "/api/v1/auth/me", "Update account fields", "Session + CSRF"],
        ["GET", "/api/v1/chat/health", "Chat capability status", "Public"],
        ["POST", "/api/v1/chat", "Grounded question / answer", "Session + CSRF"],
        ["GET", "/api/v1/chat/conversations", "Conversation list", "Session"],
        ["GET", "/api/v1/chat/conversations/{id}", "Conversation detail", "Owner session"],
        ["DELETE", "/api/v1/chat/conversations/{id}", "Delete conversation", "Owner + CSRF"],
        ["GET", "/api/v1/admin/overview", "Operational counts", "Administrator"],
        ["GET", "/api/v1/admin/sources", "Source health metadata", "Administrator"],
        ["GET", "/api/v1/admin/news", "Admin news page", "Administrator"],
        ["POST", "/api/v1/admin/news/ingest", "Bounded manual ingestion", "Administrator + CSRF"],
        ["GET", "/api/v1/admin/ingestion-runs", "Run / failure history", "Administrator"],
        ["PATCH", "/api/v1/admin/news/{id}", "Category correction", "Administrator + CSRF"],
        ["DELETE", "/api/v1/admin/news/{id}", "Soft-delete article", "Administrator + CSRF"],
        ["GET", "/api/v1/cron/ingest", "Daily scheduled ingestion", "Bearer CRON_SECRET"],
    ]
    table(
        doc,
        ["Method", "Endpoint", "Purpose", "Access"],
        endpoints,
        [0.7, 2.6, 2.45, 1.3],
        7.3,
        caption="API endpoint inventory",
    )
    p(
        doc,
        "Routes above are derived from the checked-in route decorators and their router prefixes. Any deployment proxy or protection layer can add a separate access gate. OpenAPI is generated by FastAPI at runtime; the report does not treat a route’s existence as proof of a public production request.",
    )
    fig(
        doc,
        diagrams["19_conversation_history_sequence"],
        "Figure 22. Conversation list and detail retrieval are scoped to the authenticated owner.",
    )
    h(doc, "7.4 Authentication, cookies, CSRF, CORS, and rate limits", 2)
    p(
        doc,
        "Passwords are stored as salted scrypt hashes. Session IDs are random opaque tokens whose hashes are persisted. Session expiry, revocation, last-seen data, and CSRF state live in PostgreSQL. The application uses a Secure cookie in production configuration, HttpOnly session-cookie handling, SameSite=Lax, no broad cookie Domain, and a frontend same-origin API rewrite. Mutating routes validate the CSRF token and exact allowed origin. SameSite is defense in depth and does not replace a CSRF token [9–10].",
    )
    p(
        doc,
        "The authentication rate limiter is in-memory per Python process. It resets on cold starts and is not a global counter across concurrent serverless instances. It is a local backstop rather than an enforceable fleet-wide ceiling. A shared limiter or verified edge rate-limit rule is needed for consistent distributed protection. The repository deployment document recommends a Vercel WAF rule or a managed shared limiter. This report did not verify a current WAF rule.",
    )
    h(doc, "7.5 Administrator and voice functionality", 2)
    p(
        doc,
        "Administrator screens expose ingestion history, source status, article corrections, and soft deletion. API authorization is role-backed and records audit events. Production admin behavior was not exercised because the clean browser context had no admin session and this work did not create or modify production accounts. Voice controls wrap browser speech recognition and speech synthesis; actual feature support depends on browser engines and permissions. The automated tests include an unsupported-browser fallback. No neural WaveNet service was found in the implementation.",
    )
    h(doc, "7.6 Database schema dictionary", 2)
    schema_rows = [
        ["users", "Identity", "id, email, display_name, password_hash, active, timestamps"],
        ["roles", "Role catalog", "id, name, description"],
        ["user_roles", "User-role join", "user_id + role_id composite key"],
        [
            "auth_sessions",
            "Opaque session / CSRF state",
            "user_id, token_hash, csrf_token, expiry, revocation",
        ],
        [
            "data_sources",
            "Publisher configuration",
            "name, slug, base_url, feed_url, active, last_success",
        ],
        ["article_categories", "Five label taxonomy", "slug, display_name"],
        [
            "news_articles",
            "Publisher metadata / excerpt",
            "source, categories, title, content/excerpt, URL, hashes, dates",
        ],
        [
            "classification_predictions",
            "Model outputs and review",
            "article, model, label, decision score, correction, reviewer",
        ],
        [
            "user_feedback",
            "Prediction feedback",
            "user, prediction, correctness, corrected label, comment",
        ],
        [
            "user_preferences",
            "Per-user filters / retention",
            "categories, sources, conversation_retention_days",
        ],
        [
            "chat_conversations",
            "Persistent chat owner and title",
            "user_id or owner_subject, title, lifecycle timestamps",
        ],
        [
            "chat_messages",
            "Chat turns and citations",
            "conversation, role, content, citations, status, timestamp",
        ],
        [
            "ingestion_runs",
            "Bounded run counters",
            "source, status, requested/fetched/inserted/duplicate/failed counts",
        ],
        ["ingestion_failures", "Stage failures", "run, stage, reference, error_type, message"],
        [
            "administrative_audit_logs",
            "Administrative trace",
            "actor, action, target, details, timestamp",
        ],
        [
            "retrieval_metadata",
            "Lexical index metadata",
            "article, text hash, terms, title terms, length, version",
        ],
    ]
    table(
        doc,
        ["Table", "Purpose", "Key fields"],
        schema_rows,
        [1.55, 1.9, 3.6],
        7.8,
        caption="Database schema dictionary",
    )
    p(
        doc,
        "Current repository SQLAlchemy metadata contains 16 application tables, including the user_roles association, 131 columns, 37 explicit index objects, 15 foreign-key constraint objects, and 13 unique constraint or unique-column declarations. A field-level dictionary with SQL types, primary/foreign-key flags, nullability, unique-column flags, and concise descriptions is provided at reports/evidence/database_dictionary.csv. The companion database_indexes.csv lists the repository index objects. The previous production execution record reports 17 public base tables, 65 indexes, 15 foreign keys, 11 unique constraints, and Alembic head 0004_application_auth. One plausible reconciliation for 17 tables is 16 application tables plus the Alembic version table, though the old record does not state its counting query. The differing index and unique counts may reflect object-counting conventions or schema drift. Historical production counts and constraints were not independently queried during this report build. PostgreSQL remains the declared managed production store [13, E15].",
    )
    fig(
        doc,
        diagrams["13_database_erd"],
        "Figure 24. Core entity relationships. The full schema includes preferences, feedback, ingestion, audit, and retrieval tables.",
    )

    h(doc, "8. Testing, deployment, and production verification")
    h(doc, "8.1 Test strategy and results", 2)
    table(
        doc,
        ["Check", "Command / scope", "Observed result"],
        [
            [
                "Backend tests",
                ".venv/bin/python -m pytest -q",
                "39 passed; one Starlette/AnyIO deprecation warning",
            ],
            ["Ruff lint", "ruff check .", "Passed"],
            ["Ruff format", "ruff format --check .", "112 files already formatted"],
            ["TypeScript", "cd frontend && npm run typecheck", "Passed"],
            ["ESLint", "npm run lint", "Passed, zero warnings"],
            ["Prettier", "npm run format:check", "Passed"],
            ["Vitest", "npm test -- --reporter=dot", "1 file, 9 tests passed"],
            ["Vite build", "npm run build", "Passed; 0.50 KB HTML, 21.54 KB CSS, 231.33 KB JS"],
            ["Playwright", "npm run test:e2e", "2 passed in 12.2 s against local test services"],
            [
                "Production browser",
                "Clean Chrome on custom frontend domain",
                "Public routes, assets and API data verified",
            ],
        ],
        [1.25, 2.8, 3.0],
        8.2,
        caption="Current test strategy and results",
    )
    p(
        doc,
        "The first Playwright attempt was blocked by the sandbox’s inability to bind loopback port 8765. The suite was then rerun with local-network permission and both tests passed. These E2E tests use the repository’s local test FastAPI service and deterministic test provider. They do not validate production provider billing, production admin operations, or production database data. No standalone vulnerability scan or load test was run.",
    )
    fig(
        doc,
        diagrams["15_cloud_deployment"],
        "Figure 25. Current Vercel and Neon deployment arrangement observed on 26 Dec 2026.",
    )
    h(doc, "8.2 Current production website evidence", 2)
    p(
        doc,
        "The custom frontend apex returned a redirect to the www hostname. The www hostname loaded with HTTP 200. Vercel Domain settings showed ai-news-chatbot-frontend.app as a valid configuration with status 308 to www, and www.ai-news-chatbot-frontend.app as a valid Production domain. The older frontend sigma alias remains assigned in Vercel project domains. The backend production alias ai-news-chatbot.vercel.app remains assigned to the backend project.",
    )
    p(
        doc,
        "The clean browser session loaded homepage, news listing, article detail, registration, and login. The home view showed seven rendered cards from a public API response. The news page reported 30 results and rendered 20 article elements in the first loaded page state. Article detail showed its source link and a classification disclaimer. JavaScript and CSS loaded with HTTP 200. API calls for public news, sources, categories, and article detail returned 200. The only console error message was a 401 from /api/v1/auth/me for an unauthenticated session. No pageerror exception was observed.",
    )
    p(
        doc,
        "At a 390 × 844 mobile emulated viewport, document scrollWidth equalled clientWidth (390), showing no horizontal overflow in the captured homepage state. This is a viewport layout check, not a device matrix across iOS Safari, Android Chrome, or tablet breakpoints. The /chat and /admin paths redirected a signed-out browser to /login. This confirms the access gate, not successful production chat or administration.",
    )
    h(doc, "8.3 Deployment identity and limits", 2)
    table(
        doc,
        ["Deployment", "Vercel dashboard observation", "Evidence boundary"],
        [
            [
                "Backend",
                "Current deployment 5pAwHLvWjaqbj9kLCb3emHSqdjGa; Production / READY; commit 314917f; Python 3.13; IAD1; 53.4 MB; ≤300 s.",
                "Resource row is dashboard data; memory was not shown in that view.",
            ],
            [
                "Frontend",
                "Production deployment 8EGqTC7f49YZRwH3xKKjP44qU5Zj; READY; commit 1a98cc7; domain settings show valid .app and www assignments.",
                "Diff to current repository commit consists of docs and environment example changes.",
            ],
            [
                "Python model bundle",
                "Current production function size 53.4 MB, with includeFiles for selected_model.joblib and model_metadata.json.",
                "Current memory peak and cold-start duration were not measured.",
            ],
            [
                "Execution duration",
                "Configured maximum 300 seconds in root vercel.json and shown as ≤300 s in Vercel Resources.",
                "This is a configured ceiling, not a measured request duration.",
            ],
            [
                "Database migration",
                "Prior execution record reports successful Neon migration to 0004_application_auth.",
                "No fresh SQL query, data audit, or restore drill was run.",
            ],
        ],
        [1.15, 3.8, 2.1],
        7.8,
        caption="Deployment identity and observed limits",
    )
    p(
        doc,
        "Vercel’s current Python runtime documentation supports ASGI applications such as FastAPI and Python entrypoint configuration. The repository’s pyproject.toml points at backend.app.main:app. The currently observed function bundle is far below Vercel’s documented 500 MB uncompressed Python limit. The platform documentation lists 2 GB maximum memory for Hobby and 4 GB for Pro/Enterprise, while this project’s prior record reported 2,048 MiB. Because the current Resources table did not show memory, the report treats the exact current memory setting as a historical recorded value, not a fresh dashboard verification [5, 7].",
    )
    p(
        doc,
        "The frontend and backend are separate Vercel projects on the same Git repository, using each project’s Root Directory. Vercel documents separate projects and roots for monorepo deployments [6]. The root function config includes the serialized SVM and metadata and excludes unrelated research and frontend folders. Static assets were independently verified in the browser.",
    )
    h(doc, "8.4 Current network and protection observations", 2)
    p(
        doc,
        "The production custom frontend URL worked from a clean headless Chrome process on the Mac when network access was authorized for the probe. The user’s prior timeout reports concerned generated Vercel aliases and were consistent with the old deployment log that reported external alias access problems. The new domain being reachable from the same workstation provides a configuration-only access path and is consistent with a hostname- or route-specific issue. It does not prove the user’s phone route works. Current deployment protection settings and WAF rules were not independently re-opened in the project settings during this report. Public access through the custom domain does establish that the tested homepage path was not blocked by a Vercel interstitial at capture time.",
    )
    h(doc, "8.5 PostgreSQL migration and operational procedure", 2)
    for number, step in enumerate(
        [
            "Create a Neon branch or verify a restorable backup before schema work.",
            "Review pending Alembic upgrades and downgrade behavior. Do not run migrations at function import or cold start.",
            "Use a trusted operator or CI environment with a direct TLS PostgreSQL URI for Alembic. Keep the application on the pooled Neon endpoint and low per-instance pool settings.",
            "Apply alembic upgrade head once as a release step. Confirm alembic current and run migrations/API checks against the target database.",
            "Provision the administrator through the interactive script. Do not create a default password or commit secrets.",
            "Verify health, public API, account/CSRF flows, role authorization, and a rollback/restore plan before broad exposure.",
        ],
        start=1,
    ):
        numbered(doc, step, number)
    p(
        doc,
        "No migration, SQL mutation, admin provisioning, production ingestion, or provider API call was made for this report. PostgreSQL and Vercel documentation support explicit schema and serverless runtime configuration, while the exact database counts remain sourced from the repository’s prior deployment record [13].",
    )
    h(doc, "8.6 Scheduled ingestion and serverless state", 2)
    p(
        doc,
        "Root vercel.json defines a daily GET schedule at 05:00 UTC to /api/v1/cron/ingest. The route checks an Authorization bearer secret and calls the existing bounded ingestion service. Vercel Cron Jobs send HTTP requests to a production route; they do not keep a worker running. Current Vercel notices describe Cron Jobs as a legacy feature migrating to Schedules and retain existing handlers during migration [8]. No scheduled production invocation was observed. A durable queue or long-running retry workflow would need a separate managed scheduler/worker.",
    )
    p(
        doc,
        "Persistent user, session, article, run, and chat state is in PostgreSQL. Per-process limiter counters are not persistent or globally shared. No local filesystem state is relied on for user sessions. For launch readiness, use edge rate limiting or a shared limiter, confirm provider credentials and model configuration server-side, monitor the cron run table, and verify a backup restore.",
    )

    h(doc, "9. Discussion and contributions")
    h(doc, "9.1 Demonstrated contribution", 2)
    p(
        doc,
        "The project combines a trained five-class news-topic classifier, source-aware ingestion, a relational news and conversation model, a React interface, role-protected operations, and evidence-linked chatbot responses. It demonstrates how modest lexical ranking can support source navigation without embedding a second copy of articles. It stores citation IDs, displays publisher links, and reports evidence limitations when one publisher is available. The work is a functional engineering demonstration rather than evidence of a validated newsroom-quality fact-checking system.",
    )
    h(doc, "9.2 Empirical contribution", 2)
    p(
        doc,
        "On the BBC benchmark, LinearSVC outperformed the saved Random Forest on all reported aggregate metrics while using a smaller serialized file and lower measured local training and inference time. The evidence supports the selected model for that dataset. The 8-query retrieval comparison found equal ranking scores at the reported cutoffs. It therefore supports implementation feasibility and citation-validation testing, but not improved search quality.",
    )
    h(doc, "9.3 Reliability, privacy, and evidence concerns", 2)
    p(
        doc,
        "Production confidence is strongest for static rendering and public news data on the currently assigned custom domain. Confidence is lower for individual device routing, authenticated production flows, current database counts, provider-backed chat generation, admin mutations, and scheduled ingestion because they were not all exercised live. The custom domain change is present in Vercel state while repository README and environment examples still describe the older sigma alias. Future documentation updates should align the supported user-facing domain and exact allowed-origin configuration before a backend environment change.",
    )
    p(
        doc,
        "Authentication data is stored as session hashes and protected by secure cookie attributes and CSRF checks. A process-local rate limiter is a known serverless weakness. Per-request database connections are bounded, but remote database performance and end-to-end query latency were not measured. Vercel’s default function region in the dashboard was IAD1, and Vercel recommends placing compute near the database [7].",
    )
    h(doc, "9.4 Proposal ambitions versus implementation", 2)
    table(
        doc,
        ["Ambition", "Implemented evidence", "Status"],
        [
            [
                "Current Nigerian news",
                "Punch RSS metadata and excerpts, visible publisher link.",
                "Implemented, one publisher observed",
            ],
            [
                "News topic classification",
                "Five-label BBC-trained TF-IDF/SVM classifier.",
                "Implemented; Nigerian test validity unknown",
            ],
            [
                "Grounded chatbot",
                "Lexical retrieval, optional Responses API, citation ID checks.",
                "Implemented; live provider trace not verified",
            ],
            [
                "Political bias / fake news detection",
                "No labeled task, evaluation, or corresponding product claim.",
                "Not implemented",
            ],
            [
                "Broad Nigerian publisher coverage",
                "Saved production observation showed Punch records.",
                "Not demonstrated",
            ],
            [
                "Continuous background processing",
                "Daily scheduled HTTP request, no resident worker.",
                "Not implemented as a permanent worker",
            ],
        ],
        [1.8, 3.65, 1.6],
        8.1,
        caption="Proposal ambitions and implemented scope",
    )

    h(doc, "10. Conclusion and recommendations")
    p(
        doc,
        "The repository contains a complete, tested news application with a compact supervised topic classifier, public news browsing, session-backed account tools, administration routes, scheduled ingestion configuration, and a retrieval-grounded chat design. Current public production UI renders from the custom frontend domain. The latest backend deployment is READY on Vercel and its observed package size and timeout are within published function limits. The model results are reproducible from saved experiment outputs and are strong on the BBC test split.",
    )
    p(
        doc,
        "The report’s principal cautions are substantive. The classifier uses old British English news, the deployed feed evidence is single-publisher, the retrieval evaluation is small and did not show better top-3 relevance, citation validation does not establish factual truth, the authentication limiter is per process, and several production functions remain unverified live. Those limits should be explicit in product language and client presentations.",
    )
    for number, item in enumerate(
        [
            "Build a rights-cleared, Nigerian-domain labeled corpus and evaluate by publication, time, topic, and language with leakage controls. Publish confidence intervals and calibration checks.",
            "Add publishers only after confirming RSS terms, canonical URLs, excerpt limits, attribution, duplicate handling, and operational rate policies. Track source diversity explicitly.",
            "Expand relevance judgments beyond eight single-publisher queries. Compare BM25, keyword, hybrid, and alternative retrieval on a pre-registered set using judged ranking metrics and inter-annotator agreement.",
            "Separate answer faithfulness evaluation from citation-ID validation. Measure claim support, citation completeness, abstention behavior, and temporal accuracy with human-reviewed tests.",
            "Verify production OpenAI provider configuration and safe response behavior in a non-sensitive test environment, then monitor latency, rate limiting, timeouts, cost, and failure states.",
            "Move authentication counters to an edge WAF or managed shared store and verify same-origin cookies, CSRF, exact origins, and admin authorization across all production domains.",
            "Check current Neon migration revision, backup retention, and a tested restore in a safe branch. Keep schema changes independent from function startup.",
            "Record a scheduled-ingestion run, failures, duplicates, and dashboard logs. Evaluate Vercel Schedules migration and use a durable workflow service if retries or runtime requirements exceed the function model.",
            "Capture device-specific checks on iOS Safari and Android Chrome, including the custom domain, redirects, login, cookie persistence, and network conditions reported by users.",
            "Align README and .env.example production origins with the active custom domain so future deployments preserve the verified public access path.",
        ],
        start=1,
    ):
        numbered(doc, item, number)
    h(doc, "Final readiness statement", 2)
    p(
        doc,
        "The public website is visually verified on the tested Mac Chrome path and is ready for public-route functional exploration. This is not a full production sign-off for provider-backed chat, administrative writes, cron delivery, database recovery, or every user network. The frontend custom domain is the verified route at the time of this report.",
    )

    reference_heading = h(doc, "References")
    reference_heading.paragraph_format.page_break_before = True
    refs = [
        "[1] C. Cortes and V. Vapnik, ‘Support-Vector Networks,’ Machine Learning, vol. 20, pp. 273–297, 1995. doi: 10.1007/BF00994018.",
        "[2] L. Breiman, ‘Random Forests,’ Machine Learning, vol. 45, no. 1, pp. 5–32, 2001. doi: 10.1023/A:1010933404324.",
        "[3] S. Robertson and H. Zaragoza, ‘The Probabilistic Relevance Framework: BM25 and Beyond,’ Foundations and Trends in Information Retrieval, vol. 4, nos. 1–2, pp. 1–174, 2009. doi: 10.1561/1500000019.",
        "[4] P. Lewis et al., ‘Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,’ Advances in Neural Information Processing Systems 33, 2020. arXiv:2005.11401.",
        "[5] Vercel, ‘Using the Python Runtime with Vercel Functions,’ documentation, accessed 26 Dec. 2026. https://vercel.com/docs/functions/runtimes/python.",
        "[6] Vercel, ‘Using Monorepos,’ documentation, accessed 26 Dec. 2026. https://vercel.com/docs/monorepos.",
        "[7] Vercel, ‘Vercel Functions Limits’ and ‘Configuring Memory and CPU for Vercel Functions,’ documentation, accessed 26 Dec. 2026. https://vercel.com/docs/functions/limitations and https://vercel.com/docs/functions/configuring-functions/memory.",
        "[8] Vercel, ‘Cron Jobs Overview’ and ‘Vercel Cron Jobs will migrate to Schedules,’ documentation/changelog, 17 Dec. 2026, accessed 26 Dec. 2026. https://vercel.com/docs/schedules/cron-jobs and https://vercel.com/changelog/vercel-cron-jobs-will-migrate-to-schedules.",
        "[9] OWASP Foundation, ‘Cross-Site Request Forgery Prevention Cheat Sheet,’ accessed 26 Dec. 2026. https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html.",
        "[10] OWASP Foundation, ‘Session Management Cheat Sheet,’ accessed 26 Dec. 2026. https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html.",
        "[11] React team, ‘Quick Start,’ React documentation, accessed 26 Dec. 2026. https://react.dev/learn.",
        "[12] scikit-learn developers, ‘Feature extraction,’ scikit-learn documentation, accessed 26 Dec. 2026. https://scikit-learn.org/stable/modules/feature_extraction.html.",
        "[13] PostgreSQL Global Development Group, PostgreSQL 19.0 Documentation, accessed 26 Dec. 2026. https://www.postgresql.org/docs/current/.",
        "[14] FastAPI, ‘FastAPI Documentation,’ accessed 26 Dec. 2026. https://fastapi.tiangolo.com/.",
        "[15] OpenAI, ‘Structured Model Outputs,’ API documentation, accessed 26 Dec. 2026. https://developers.openai.com/api/docs/guides/structured-outputs.",
        "[16] Microsoft, ‘Playwright Test,’ documentation, accessed 26 Dec. 2026. https://playwright.dev/docs/intro.",
        "[17] Object Management Group, OMG Unified Modeling Language Specification, version 2.5.1, Dec. 2017. https://www.omg.org/spec/UML.",
        "[18] SetFit, ‘BBC News Topic Dataset,’ dataset card, pinned repository revision 9c31f7087a8c225be8b4c420d70216ef1f121eb0. https://huggingface.co/datasets/SetFit/bbc-news.",
    ]
    for ref in refs:
        para = p(doc, ref)
        para.paragraph_format.left_indent = Inches(0.25)
        para.paragraph_format.first_line_indent = Inches(-0.25)

    appendix_titles = [
        "Appendix A — Complete ML evaluation metrics",
        "Appendix B — Confusion matrices and classification reports",
        "Appendix C — Selected model configuration and metadata",
        "Appendix D — Database schema dictionary",
        "Appendix E — API endpoint summary",
        "Appendix F — System diagram collection",
        "Appendix G — Actual software testing results",
        "Appendix H — Deployment evidence",
        "Appendix I — Selected UI screenshots",
        "Appendix J — Reproducibility instructions",
    ]
    for title in appendix_titles:
        heading = h(doc, title)
        heading.paragraph_format.page_break_before = True
        if title.startswith("Appendix A"):
            table(
                doc,
                ["Metric", "Linear SVM", "Random Forest"],
                [
                    ["Algorithm", metrics["algorithm"], rf["algorithm"]],
                    ["Test articles", str(metrics["test_articles"]), str(rf["test_articles"])],
                    ["Accuracy", f"{metrics['accuracy']:.10f}", f"{rf['accuracy']:.10f}"],
                    [
                        "Macro precision",
                        f"{metrics['macro_precision']:.10f}",
                        f"{rf['macro_precision']:.10f}",
                    ],
                    [
                        "Macro recall",
                        f"{metrics['macro_recall']:.10f}",
                        f"{rf['macro_recall']:.10f}",
                    ],
                    ["Macro F1", f"{metrics['macro_f1']:.10f}", f"{rf['macro_f1']:.10f}"],
                    ["Weighted F1", f"{metrics['weighted_f1']:.10f}", f"{rf['weighted_f1']:.10f}"],
                    [
                        "Training seconds",
                        f"{metrics['training_seconds']:.10f}",
                        f"{rf['training_seconds']:.10f}",
                    ],
                    [
                        "Total inference seconds",
                        f"{metrics['inference_seconds_total']:.10f}",
                        f"{rf['inference_seconds_total']:.10f}",
                    ],
                    [
                        "Inference ms/article",
                        f"{metrics['inference_milliseconds_per_article']:.10f}",
                        f"{rf['inference_milliseconds_per_article']:.10f}",
                    ],
                    ["Model bytes", str(metrics["artifact_bytes"]), str(rf["artifact_bytes"])],
                    [
                        "Validation macro F1",
                        f"{metrics['validation_macro_f1']:.10f}",
                        f"{rf['validation_macro_f1']:.10f}",
                    ],
                ],
                [2.3, 2.3, 2.3],
                8.6,
                caption="Complete ML evaluation metrics",
            )
            p(
                doc,
                "Values are read from ml/results/metrics/svm_metrics.json and random_forest_metrics.json. Accuracy and aggregate averages use the same 314-example test split.",
            )
        elif title.startswith("Appendix B"):
            for label, obj, figpath in [
                ("Linear SVM", metrics, ROOT / "ml/results/figures/svm_confusion_matrix.png"),
                ("Random Forest", rf, ROOT / "ml/results/figures/rf_confusion_matrix.png"),
            ]:
                model_heading = h(doc, label, 2)
                if label == "Random Forest":
                    model_heading.paragraph_format.page_break_before = True
                p(
                    doc,
                    "Class order is business, entertainment, politics, sport, tech. Matrix rows are true labels; columns are predicted labels.",
                )
                table(
                    doc,
                    ["True \\ Predicted", "Business", "Entertainment", "Politics", "Sport", "Tech"],
                    [
                        [cat.title()] + [str(v) for v in row]
                        for cat, row in zip(
                            ["Business", "Entertainment", "Politics", "Sport", "Tech"],
                            obj["confusion_matrix"],
                            strict=True,
                        )
                    ],
                    [1.5, 1.1, 1.3, 1.0, 0.9, 0.8],
                    7.7,
                    caption=f"{label} confusion matrix counts",
                )
                fig(
                    doc,
                    figpath,
                    f"Appendix Figure B-{1 if label == 'Linear SVM' else 2}. {label} confusion matrix.",
                    4.8,
                )
                rows = []
                for cat in ["business", "entertainment", "politics", "sport", "tech"]:
                    values = obj["classification_report"][cat]
                    rows.append(
                        [
                            cat.title(),
                            f"{values['precision']:.4f}",
                            f"{values['recall']:.4f}",
                            f"{values['f1-score']:.4f}",
                            str(int(values["support"])),
                        ]
                    )
                table(
                    doc,
                    ["Class", "Precision", "Recall", "F1", "Support"],
                    rows,
                    [1.6, 1.35, 1.35, 1.35, 1.35],
                    8.2,
                    caption=f"{label} classification report",
                )
        elif title.startswith("Appendix C"):
            meta = load_json("ml/artifacts/model_metadata.json")
            table(
                doc,
                ["Property", "Saved value"],
                [
                    [k, json.dumps(v) if isinstance(v, (list, dict)) else str(v)]
                    for k, v in meta.items()
                ],
                [2.0, 4.9],
                8.2,
                caption="Selected model configuration and metadata",
            )
            p(
                doc,
                "Fitted pipeline parameters were inspected by loading ml/artifacts/selected_model.joblib in the project virtual environment. The joblib pipeline is a TfidfVectorizer followed by LinearSVC. The metadata reports decision_function score semantics and artifact hash. It contains no calibrated probability output.",
            )
        elif title.startswith("Appendix D"):
            table(
                doc,
                ["Table", "Purpose", "Fields and constraints summary"],
                schema_rows,
                [1.35, 1.65, 3.9],
                8.0,
                caption="Database schema reference",
            )
            p(
                doc,
                "This appendix summarizes each application table. The field-level reports/evidence/database_dictionary.csv includes all 131 repository metadata columns with type, primary-key status, foreign-key target, nullability, uniqueness, and description. The companion database_indexes.csv records 37 explicit SQLAlchemy index objects. The source of truth is backend/app/db/models.py and Alembic revisions 0001 through 0004. Production counts are historical as qualified in Chapter 7.",
            )
        elif title.startswith("Appendix E"):
            table(
                doc,
                ["Method", "Path", "Access summary"],
                [[row[0], row[1], row[3]] for row in endpoints],
                [0.8, 4.0, 2.1],
                7.8,
                caption="API endpoint summary",
            )
        elif title.startswith("Appendix F"):
            names = list(diagrams)
            for idx, name0 in enumerate(names):
                cap = name0.replace("_", " ").title()
                fig(doc, diagrams[name0], f"Diagram F-{idx + 1}. {cap}.", 6.45)
                if idx % 2 == 1 and idx < len(names) - 1:
                    page(doc)
            p(
                doc,
                "Editable Mermaid source definitions for the 19 generated figures are stored in reports/diagrams/sources/. PNGs are included at 220 dpi. Formal UML-style activity, use-case, sequence, component, and deployment figures use the symbols shown in the graphic; the source definitions use Mermaid syntax for portability.",
            )
        elif title.startswith("Appendix G"):
            table(
                doc,
                ["Test group", "Verified result", "Limit"],
                [
                    ["Backend pytest", "39 passed", "One dependency deprecation warning"],
                    ["Ruff", "lint and format checks passed", "No security scanner invoked"],
                    [
                        "Frontend static checks",
                        "TypeScript, ESLint, Prettier passed",
                        "Current checkout only",
                    ],
                    ["Vitest", "9 passed", "Client component tests"],
                    ["Build", "Vite production bundle built", "Does not deploy"],
                    ["Playwright", "2 passed", "Local FastAPI/Vite test services"],
                    [
                        "Production Chrome",
                        "Public route screens and asset/API responses",
                        "No production writes; auth/admin gated",
                    ],
                    ["Mobile viewport", "390 px, no horizontal overflow", "Emulation only"],
                ],
                [1.6, 3.0, 2.3],
                8.2,
                caption="Actual software test results",
            )
            p(
                doc,
                "The first Playwright execution was blocked by loopback binding permissions and was rerun with permission. The successful command used the existing test suite without changing product code.",
            )
        elif title.startswith("Appendix H"):
            table(
                doc,
                ["Item", "Observed record", "Evidence source / boundary"],
                [
                    [
                        "Current backend",
                        "Production READY; deployment 5pAwHLvWjaqbj9kLCb3emHSqdjGa; commit 314917f.",
                        "Read-only Vercel dashboard, 26 Dec 2026.",
                    ],
                    [
                        "Current backend function",
                        "Python 3.13, IAD1, 53.4 MB, ≤300 seconds.",
                        "Vercel Resources panel.",
                    ],
                    [
                        "Frontend domain",
                        "Apex valid and redirects 308; www valid Production.",
                        "Vercel Domains settings and clean Chrome.",
                    ],
                    [
                        "Frontend deployment",
                        "Production READY on commit 1a98cc7.",
                        "Vercel Deployments list; intervening diff is docs/env only.",
                    ],
                    [
                        "Database",
                        "Prior record reports migration head 0004_application_auth and object counts.",
                        "Historical deployment note; no fresh query.",
                    ],
                    [
                        "Cron",
                        "Daily 05:00 UTC, GET, limit 50.",
                        "Root vercel.json and cron route; no live run observed.",
                    ],
                    [
                        "Production chat",
                        "Stored interaction displayed with Punch citation and single-source caveat.",
                        "Authenticated browser observation; no provider trace; screenshot withheld for identity privacy.",
                    ],
                ],
                [1.4, 3.35, 2.15],
                7.8,
                caption="Deployment evidence and boundaries",
            )
        elif title.startswith("Appendix I"):
            entries = [
                ("01-homepage.jpg", "Production homepage on the public custom domain."),
                ("02-news-listing.jpg", "Production news index, public content."),
                ("03-article-detail.jpg", "Production article detail with publisher attribution."),
                ("04-login.jpg", "Clean signed-out login screen without autofill."),
                ("05-registration.jpg", "Public account creation form."),
                ("06-chat-access-gate.jpg", "Signed-out chat route redirected to login."),
                ("07-admin-access-gate.jpg", "Signed-out admin route redirected to login."),
                ("08-homepage-mobile.jpg", "Production homepage at 390 × 844 emulated viewport."),
            ]
            for i, (filename, caption) in enumerate(entries):
                path0 = SHOT / filename
                if i == 7:
                    page(doc)
                if path0.exists():
                    width = 2.7 if i == 7 else 6.1
                    fig(doc, path0, f"Screenshot I-{i + 1}. {caption}", width)
                if i in (1, 3, 5):
                    page(doc)
            p(
                doc,
                "Screenshots were captured in a clean unauthenticated Chrome context. They contain public UI only. The authenticated production chat screenshot is intentionally absent because it displayed an account name.",
            )
        elif title.startswith("Appendix J"):
            for cmd in [
                "git checkout 314917f3b2eb7059c742b46f4d859e6552d9b7ca",
                ".venv/bin/python -m pytest -q",
                "ruff check . && ruff format --check .",
                "cd frontend && npm ci",
                "npm run typecheck && npm run lint && npm run format:check",
                "npm test -- --reporter=dot && npm run build && npm run test:e2e",
                "python ml/scripts/evaluate_models.py --help  (do not rerun training for this report)",
            ]:
                p(doc, cmd)
            p(
                doc,
                "Saved metrics and figures are sufficient for this report. Retraining is unnecessary and could change experimental values. Use only a disposable local or restored database when executing migrations. Production credentials must be injected from a secret manager and never printed into logs or report artifacts.",
            )


def build_exec_summary(metrics: dict, rf: dict) -> Document:
    doc = setup_doc("AI News Chatbot — Executive Summary", "Evidence snapshot 26 Dec 2026")
    doc.add_paragraph("AI News Chatbot", "Title")
    doc.add_paragraph("Executive summary", "Subtitle")
    p(doc, "Evidence snapshot • 26 December 2026 • main revision " + COMMIT[:7])
    h(doc, "What the system does")
    p(
        doc,
        "Naija Newsroom AI is a deployed React and FastAPI application for Nigerian news discovery. It displays publisher-attributed RSS metadata and excerpts, exposes topic classifications, supports accounts and persistent conversations, and offers a retrieval-grounded chat workflow with citations and limitations. Administrator tools cover operational views, bounded ingestion, category correction, and soft deletion.",
    )
    h(doc, "Production website verified")
    p(
        doc,
        "The current frontend domain is https://www.ai-news-chatbot-frontend.app. The apex custom domain redirects to www. Clean Chrome loaded public pages with HTTP 200, rendered real news cards, and loaded JavaScript and CSS with HTTP 200. Public news, source, category, and article API calls succeeded through the same-origin proxy. A 390-pixel mobile viewport had no horizontal overflow. Signed-out /chat and /admin routes redirected to login. These checks establish public UI reachability from the tested Mac path, not every phone or network.",
    )
    h(doc, "Machine-learning result")
    table(
        doc,
        ["Measure", "Linear SVM", "Random Forest"],
        [
            ["Test accuracy", f"{metrics['accuracy']:.4f}", f"{rf['accuracy']:.4f}"],
            ["Macro F1", f"{metrics['macro_f1']:.4f}", f"{rf['macro_f1']:.4f}"],
            [
                "Validation macro F1",
                f"{metrics['validation_macro_f1']:.4f}",
                f"{rf['validation_macro_f1']:.4f}",
            ],
            ["Artifact", f"{metrics['artifact_bytes']:,} bytes", f"{rf['artifact_bytes']:,} bytes"],
        ],
        [2.25, 2.25, 2.25],
        9,
        caption="Executive machine-learning comparison",
    )
    p(
        doc,
        "The selected model is TF-IDF + LinearSVC, selected by validation macro F1. The data is a pinned BBC News dataset from 2004–2005, with 2,090 examples after deduplication and a 314-item held-out test set. Results do not establish accuracy on Nigerian news, language diversity, political bias, or truthfulness.",
    )
    h(doc, "Architecture and operations")
    p(
        doc,
        "Vercel hosts the React static site and Python 3.13 FastAPI function. The current backend function is shown in Vercel as READY in IAD1, with a 53.4 MB deployment bundle and a 300-second maximum duration. Neon PostgreSQL is the documented managed database. The daily 05:00 UTC ingestion schedule is configured, but no live scheduled run was verified. The source uses a per-process authentication limiter, which is not a shared serverless rate limit.",
    )
    h(doc, "Demonstration scope")
    table(
        doc,
        ["Area", "What the evidence supports"],
        [
            [
                "Public news",
                "Homepage, filters, listing, article detail, publisher attribution, and live public API data.",
            ],
            [
                "Accounts",
                "Registration and login screens render. Authenticated production writes were not repeated.",
            ],
            [
                "Chat",
                "A signed-in stored interaction and citation were observed. Provider trace was unavailable.",
            ],
            [
                "Administration",
                "Protected route and source implementation are documented. No production mutation was attempted.",
            ],
            ["Responsive layout", "390 × 844 emulation had equal document and viewport widths."],
        ],
        [1.35, 5.4],
        8.5,
        caption="Client demonstration scope",
    )
    h(doc, "Research and operational boundaries")
    p(
        doc,
        "The SVM result is an old BBC News benchmark and is not a Nigerian-domain estimate. The retrieval comparison used eight queries from one publisher and found equal Precision@3, Recall@3, and MRR for BM25 and keyword search. Citation-ID validation checks whether identifiers belong to retrieved evidence. It does not establish that a cited statement is factually correct. The production database was not queried, scheduled ingestion was not observed, and the user’s phone network was not tested. These constraints should accompany any client or academic presentation of the results.",
    )
    h(doc, "Testing")
    p(
        doc,
        "This revision passed 39 backend tests, Ruff lint and format, TypeScript, ESLint, Prettier, 9 Vitest tests, Vite build, and 2 Playwright E2E tests. Playwright used local test services. The production checks covered public pages and do not substitute for provider-backed chat, administrative writes, cron, backup restore, or a device matrix.",
    )
    h(doc, "Decision and limitations")
    p(
        doc,
        "The public custom domain is the current verified route for starting functional testing. The saved model and application are suitable as an engineering demonstration with source disclosure. Keep claims narrow. The retrieval evaluation had eight queries from one publisher and showed equal quality metrics for BM25 and keyword ranking. Citation-ID validation does not prove factual correctness. Production database object counts are retained from a prior deployment record and were not re-queried. No production data or service was changed to produce this report.",
    )
    page(doc)
    h(doc, "Recommended next steps")
    p(
        doc,
        "The following checks extend the evidence already collected and avoid changing production data until the relevant operator and test conditions are clear.",
    )
    for x in [
        "Align README and environment examples to the current www custom domain.",
        "Verify the mobile route on the user’s actual phone and network.",
        "Confirm distributed login rate limiting and current CORS allowlist without exposing secrets.",
        "Record one production cron run and confirm alerting and failure history.",
        "Expand Nigerian-news model and retrieval evaluation before making quality claims.",
    ]:
        bullet(doc, x)
    h(doc, "Client review checklist")
    table(
        doc,
        ["Review area", "Evidence to request", "Current boundary"],
        [
            [
                "Access",
                "Open the custom www domain on the user’s phone and network.",
                "Only Mac Chrome and mobile viewport emulation were tested here.",
            ],
            [
                "Authentication",
                "Verify login, cookie persistence, logout, and role gates using approved test accounts.",
                "No production account or administrator mutation was created.",
            ],
            [
                "Operations",
                "Confirm a scheduled ingestion record and alert path.",
                "The schedule is configured; a live run was not observed.",
            ],
            [
                "Research",
                "Use a rights-cleared Nigerian corpus and judged retrieval queries.",
                "Current classifier and RAG results are small historical benchmarks.",
            ],
        ],
        [1.25, 3.2, 2.3],
        8.2,
        caption="Client review checklist",
    )
    p(
        doc,
        "This summary is intended to support review and planning. The complete technical report preserves the source-level detail, experiment records, test scope, production screenshots, and verification limits.",
    )
    return doc


def build_ml_appendix(metrics: dict, rf: dict, data: dict, rag: dict) -> Document:
    doc = setup_doc(
        "AI News Chatbot — ML Experimental Results", "Standalone machine-learning appendix"
    )
    doc.add_paragraph("Machine-learning experimental results", "Title")
    doc.add_paragraph("Standalone appendix • evidence snapshot 26 December 2026", "Subtitle")
    h(doc, "1. Data and protocol")
    p(
        doc,
        "The source is SetFit/bbc-news at revision 9c31f7087a8c225be8b4c420d70216ef1f121eb0. The repository report describes 2,225 English articles in five BBC categories. Global exact and conservative SimHash near-duplicate removal eliminated 101 and 34 records respectively. The remaining 2,090 were split stratified 70/15/15 with seed 42 into 1,463 train, 313 validation, and 314 test examples. Raw text is excluded from Git because the BBC retains copyright in the original article content.",
    )
    fig(
        doc,
        ROOT / "ml/results/figures/class_distribution.png",
        "Figure A1. Saved class-distribution plot.",
    )
    h(doc, "2. Pipeline configurations")
    table(
        doc,
        ["Stage", "Linear SVM", "Random Forest"],
        [
            [
                "Vectorizer",
                "TfidfVectorizer, word unigrams/bigrams, stop_words=english, max_features=20,000, min_df=2, max_df=0.95, sublinear_tf, strip_accents=unicode",
                "TfidfVectorizer with same preprocessing and 8,000 feature cap in the saved experiment configuration",
            ],
            [
                "Estimator",
                "LinearSVC(C=0.5, class_weight=balanced, random_state=42, squared_hinge)",
                "RandomForestClassifier(n_estimators=200, max_depth=None, max_features=sqrt, class_weight=balanced_subsample)",
            ],
            [
                "Selection",
                "Highest validation macro F1 across C ∈ {0.5, 1, 2}",
                "Highest validation macro F1 across max_depth 40 / None",
            ],
            [
                "Test",
                "One final held-out evaluation on 314 records",
                "One final held-out evaluation on same split",
            ],
        ],
        [1.15, 3.0, 2.9],
        8.0,
        caption="Machine-learning pipeline configurations",
    )
    h(doc, "3. Full reported results")
    table(
        doc,
        ["Metric", "Linear SVM", "Random Forest"],
        [
            ["Accuracy", f"{metrics['accuracy']:.10f}", f"{rf['accuracy']:.10f}"],
            [
                "Macro precision",
                f"{metrics['macro_precision']:.10f}",
                f"{rf['macro_precision']:.10f}",
            ],
            ["Macro recall", f"{metrics['macro_recall']:.10f}", f"{rf['macro_recall']:.10f}"],
            ["Macro F1", f"{metrics['macro_f1']:.10f}", f"{rf['macro_f1']:.10f}"],
            ["Weighted F1", f"{metrics['weighted_f1']:.10f}", f"{rf['weighted_f1']:.10f}"],
            [
                "Training seconds",
                f"{metrics['training_seconds']:.10f}",
                f"{rf['training_seconds']:.10f}",
            ],
            [
                "Inference seconds total",
                f"{metrics['inference_seconds_total']:.10f}",
                f"{rf['inference_seconds_total']:.10f}",
            ],
            [
                "Inference ms/article",
                f"{metrics['inference_milliseconds_per_article']:.10f}",
                f"{rf['inference_milliseconds_per_article']:.10f}",
            ],
            ["Model bytes", str(metrics["artifact_bytes"]), str(rf["artifact_bytes"])],
            [
                "Validation macro F1",
                f"{metrics['validation_macro_f1']:.10f}",
                f"{rf['validation_macro_f1']:.10f}",
            ],
        ],
        [2.4, 2.3, 2.3],
        8.5,
        caption="Full reported ML results",
    )
    charts = [
        (
            ROOT / "ml/results/figures/svm_confusion_matrix.png",
            "Figure A2. Linear SVM confusion matrix.",
        ),
        (
            ROOT / "ml/results/figures/rf_confusion_matrix.png",
            "Figure A3. Random Forest confusion matrix.",
        ),
        (ROOT / "ml/results/figures/accuracy_comparison.png", "Figure A4. Accuracy comparison."),
        (FIG / "macro_precision_comparison.png", "Figure A5. Macro precision comparison."),
        (FIG / "macro_recall_comparison.png", "Figure A6. Macro recall comparison."),
        (ROOT / "ml/results/figures/f1_comparison.png", "Figure A7. F1 comparison."),
        (ROOT / "ml/results/figures/per_class_performance.png", "Figure A8. Per-class metrics."),
        (ROOT / "ml/results/figures/training_time_comparison.png", "Figure A9. Training time."),
        (
            ROOT / "ml/results/figures/inference_time_comparison.png",
            "Figure A10. Inference time per article.",
        ),
        (FIG / "model_size_comparison.png", "Figure A11. Artifact size."),
    ]
    for path, caption in charts:
        fig(doc, path, caption, 6.2)
    h(doc, "4. Classification reports")
    for label, obj in [("Linear SVM", metrics), ("Random Forest", rf)]:
        h(doc, label, 2)
        rows = []
        for cat in ["business", "entertainment", "politics", "sport", "tech"]:
            item = obj["classification_report"][cat]
            rows.append(
                [
                    cat.title(),
                    f"{item['precision']:.4f}",
                    f"{item['recall']:.4f}",
                    f"{item['f1-score']:.4f}",
                    str(int(item["support"])),
                ]
            )
        avg = obj["classification_report"]["macro avg"]
        wavg = obj["classification_report"]["weighted avg"]
        rows.extend(
            [
                [
                    "Macro avg",
                    f"{avg['precision']:.4f}",
                    f"{avg['recall']:.4f}",
                    f"{avg['f1-score']:.4f}",
                    "314",
                ],
                [
                    "Weighted avg",
                    f"{wavg['precision']:.4f}",
                    f"{wavg['recall']:.4f}",
                    f"{wavg['f1-score']:.4f}",
                    "314",
                ],
            ]
        )
        table(
            doc,
            ["Class", "Precision", "Recall", "F1", "Support"],
            rows,
            [1.55, 1.35, 1.35, 1.35, 1.35],
            8.2,
            caption=f"{label} classification report",
        )
    h(doc, "5. Interpretation and limitations")
    p(
        doc,
        "LinearSVC is selected because validation macro F1 is 0.992948 versus 0.958177 for Random Forest. On the independent test split, LinearSVC has macro F1 0.980035 versus 0.960810. Its model artifact is approximately 24.4% of the Random Forest artifact size, and recorded local inference is approximately 18.2% lower. The latter two ratios derive directly from the saved values and do not predict cloud function memory or latency.",
    )
    p(
        doc,
        "The test set includes 75 business, 55 entertainment, 60 politics, 74 sport, and 50 tech examples. Class support differs. Macro metrics prevent the largest categories from entirely dominating the aggregate, while weighted metrics reflect support. The model outputs one of five topical labels. It is not a fake-news classifier, political-bias instrument, sentiment analyzer, or source credibility score.",
    )
    p(
        doc,
        "Main limitations include the age and UK editorial context of BBC items, domain shift to Nigerian publishers, English-only coverage, possible residual near-duplicates, no probability calibration, no confidence interval, and no temporal or publisher-held-out evaluation. Training and inference timing were collected in the original experiment environment and are not production service metrics.",
    )
    h(doc, "6. Artifact identity and reproducibility")
    meta = load_json("ml/artifacts/model_metadata.json")
    table(
        doc,
        ["Field", "Value"],
        [[k, json.dumps(v) if isinstance(v, (list, dict)) else str(v)] for k, v in meta.items()],
        [2.0, 4.9],
        8.2,
        caption="Saved selected-model metadata",
    )
    p(
        doc,
        "The saved model is loaded by backend startup from ml/artifacts/selected_model.joblib. The app does not retrain the estimator on import. Re-running experiments is not necessary to reproduce this document because exact JSON metrics, classification reports, CSV comparison, model metadata, and original plots are retained. Dataset raw text is excluded from this Git repository.",
    )
    h(doc, "7. Retrieval experiment cross-reference")
    p(
        doc,
        f"The related eight-query Phase 2B retrieval evaluation used {rag['corpus_size']} publisher-provided title/URL records. Keyword and BM25 Precision@3 were {rag['keyword_baseline']['precision_at_3']:.4f} and {rag['bm25_v1']['precision_at_3']:.4f}; Recall@3 and MRR were 1.0000 for both. Mean measured local latency was {rag['keyword_baseline']['mean_latency_ms']:.2f} ms and {rag['bm25_v1']['mean_latency_ms']:.2f} ms. This is a small corpus and does not show ranking-quality improvement.",
    )
    return doc


def main() -> None:
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    DIAG.mkdir(exist_ok=True)
    SRC.mkdir(exist_ok=True)
    metrics = load_json("ml/results/metrics/svm_metrics.json")
    rf = load_json("ml/results/metrics/random_forest_metrics.json")
    data = load_json("ml/results/reports/dataset_summary.json")
    length_summary = load_json("reports/evidence/dataset_length_summary.json")
    rag = load_json("ml/results/rag/retrieval_metrics.json")
    diagrams = make_diagrams()
    dataset_overview_chart(data, length_summary)
    shutil.copy2(
        FIG / "dataset_overview.png", OUT / "evidence" / "figures" / "dataset_overview.png"
    )
    chart_pair(
        "macro_precision_comparison",
        "Test macro precision",
        metrics["macro_precision"],
        rf["macro_precision"],
        "score",
        1.0,
    )
    chart_pair(
        "macro_recall_comparison",
        "Test macro recall",
        metrics["macro_recall"],
        rf["macro_recall"],
        "score",
        1.0,
    )
    chart_pair(
        "model_size_comparison",
        "Serialized model artifact size",
        metrics["artifact_bytes"] / 1_000_000,
        rf["artifact_bytes"] / 1_000_000,
        "MB",
        4.5,
    )
    main_doc = setup_doc(
        "AI News Chatbot — Complete Technical Report", "Evidence snapshot 26 Dec 2026"
    )
    main_content(main_doc, diagrams, metrics, rf, data, rag)
    main_path = OUT / "AI_News_Chatbot_Complete_Technical_Report.docx"
    normalize_document_text(main_doc)
    main_doc.save(main_path)
    exec_doc = build_exec_summary(metrics, rf)
    exec_path = OUT / "AI_News_Chatbot_Executive_Summary.docx"
    normalize_document_text(exec_doc)
    exec_doc.save(exec_path)
    ml_doc = build_ml_appendix(metrics, rf, data, rag)
    ml_path = OUT / "appendices" / "ML_Experimental_Results.docx"
    ml_path.parent.mkdir(exist_ok=True)
    normalize_document_text(ml_doc)
    ml_doc.save(ml_path)
    print(
        json.dumps(
            {
                "main_docx": str(main_path),
                "executive_docx": str(exec_path),
                "ml_appendix_docx": str(ml_path),
                "diagram_count": len(diagrams),
                "diagram_names": list(diagrams),
                "ml_metric_sources": [
                    "ml/results/metrics/svm_metrics.json",
                    "ml/results/metrics/random_forest_metrics.json",
                    "ml/results/rag/retrieval_metrics.json",
                ],
                "png_diagrams": len(list(DIAG.glob("*.png"))),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
