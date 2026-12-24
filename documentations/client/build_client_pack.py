from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.ticker import FuncFormatter


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MEDIA = HERE / "media"
LOGO = ROOT / "hospitality-erp" / "frontend" / "assests" / "logo-warm.png"
SOURCE = HERE / "hospitality-plus-client-guide.md"
CSS = HERE / "hospitality-plus-client-guide.css"
HTML = HERE / "hospitality-plus-client-guide.html"
DOCX = HERE / "hospitality-plus-client-guide.docx"
PDF = HERE / "hospitality-plus-client-guide.pdf"

BLACK = "#111111"
WHITE = "#ffffff"
ORANGE = "#f97316"
ORANGE_DARK = "#c2410c"
YELLOW = "#facc15"
YELLOW_DARK = "#a16207"
RED = "#b91c1c"
INK = BLACK
MUTED = "#525252"
LINE = "#e5e5e5"


def save_figure(fig: plt.Figure, filename: str) -> None:
    fig.savefig(MEDIA / filename, dpi=190, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_steps(
    filename: str,
    title: str,
    steps: list[tuple[str, str]],
    *,
    height: float = 3.0,
) -> None:
    width = 12
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_xlim(0, width)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(0, 0.94, title, fontsize=17, weight="bold", color=ORANGE_DARK, va="top")

    gap = 0.22
    box_width = (width - 0.35 - gap * (len(steps) - 1)) / len(steps)
    box_height = 0.5
    y = 0.34
    for index, (label, description) in enumerate(steps):
        x = 0.16 + index * (box_width + gap)
        color = BLACK if index in (0, len(steps) - 1) else WHITE
        text_color = WHITE if color == BLACK else INK
        patch = FancyBboxPatch(
            (x, y),
            box_width,
            box_height,
            boxstyle="round,pad=0.025,rounding_size=0.07",
            linewidth=1.2,
            edgecolor=ORANGE,
            facecolor=color,
        )
        ax.add_patch(patch)
        ax.text(
            x + box_width / 2,
            y + box_height * 0.67,
            label,
            ha="center",
            va="center",
            color=text_color,
            fontsize=9.5,
            weight="bold",
            wrap=True,
        )
        ax.text(
            x + box_width / 2,
            y + box_height * 0.29,
            description,
            ha="center",
            va="center",
            color="#d4d4d4" if color == BLACK else MUTED,
            fontsize=7.7,
            wrap=True,
        )
        if index < len(steps) - 1:
            ax.add_patch(
                FancyArrowPatch(
                    (x + box_width + 0.02, y + box_height / 2),
                    (x + box_width + gap - 0.02, y + box_height / 2),
                    arrowstyle="-|>",
                    mutation_scale=13,
                    linewidth=1.3,
                    color=ORANGE,
                )
            )
    ax.text(
        0.17,
        0.12,
        "Illustrative workflow · authorization, status rules and tenant configuration apply at each step.",
        fontsize=8,
        color=MUTED,
    )
    save_figure(fig, filename)


def build_architecture() -> None:
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.text(0.2, 5.7, "A shared application, with access and data scope at every layer", fontsize=16, weight="bold", color=ORANGE_DARK)

    layers = [
        ("PEOPLE & ACCESS", "Tenant members  ·  Roles & permissions  ·  Platform operators"),
        ("RESPONSIVE WORKSPACES", "Reservations  ·  Guest folios  ·  POS  ·  Housekeeping  ·  Finance  ·  Reports"),
        ("APPLICATION SERVICES", "Validation  ·  Business rules  ·  Auditing  ·  Notifications  ·  Background jobs"),
        ("DATA & REPORTING", "PostgreSQL  ·  Tenant isolation  ·  Operational records  ·  Reporting views"),
    ]
    positions = [4.7, 3.55, 2.4, 1.25]
    colors = ["#fff7ed", WHITE, "#fef2f2", "#fefce8"]
    for (label, text), y, fill in zip(layers, positions, colors, strict=True):
        box = FancyBboxPatch(
            (0.55, y),
            8.9,
            0.78,
            boxstyle="round,pad=0.02,rounding_size=0.09",
            linewidth=1.3,
            edgecolor=ORANGE,
            facecolor=fill,
        )
        ax.add_patch(box)
        ax.text(0.82, y + 0.52, label, fontsize=9, weight="bold", color=ORANGE_DARK)
        ax.text(0.82, y + 0.21, text, fontsize=9.3, color=INK)

    for y1, y2 in [(4.68, 4.36), (3.53, 3.21), (2.38, 2.06)]:
        ax.add_patch(
            FancyArrowPatch(
                (5, y1),
                (5, y2),
                arrowstyle="<|-|>",
                mutation_scale=12,
                linewidth=1.4,
                color=YELLOW_DARK,
            )
        )
    ax.text(
        0.57,
        0.62,
        "External services are enabled only when configured and verified for the client deployment.",
        fontsize=8.5,
        color=MUTED,
    )
    save_figure(fig, "product-architecture.png")


def build_workspace_chart() -> None:
    labels = ["Administration", "Front office", "Sales", "Stock", "Finance", "Overview", "People"]
    counts = [6, 5, 3, 3, 2, 1, 1]
    colors = [ORANGE, ORANGE_DARK, RED, YELLOW_DARK, YELLOW, BLACK, "#737373"]
    fig, ax = plt.subplots(figsize=(9, 4.7))
    bars = ax.barh(labels, counts, color=colors, height=0.62)
    ax.invert_yaxis()
    ax.set_xlim(0, 7)
    ax.set_xticks(range(0, 8))
    ax.set_xlabel("Navigable entries", color=MUTED, labelpad=8)
    ax.set_title("21 workspaces grouped across seven areas", loc="left", color=ORANGE_DARK, weight="bold", pad=16)
    ax.grid(axis="x", color=LINE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(LINE)
    ax.tick_params(axis="y", length=0, colors=INK, labelsize=10)
    ax.tick_params(axis="x", colors=MUTED, labelsize=8)
    for bar, count in zip(bars, counts, strict=True):
        ax.text(count + 0.12, bar.get_y() + bar.get_height() / 2, str(count), va="center", color=INK, weight="bold")
    fig.text(
        0.12,
        0.01,
        "Counts reflect current application navigation, not relative feature depth or customer usage.",
        fontsize=8,
        color=MUTED,
    )
    save_figure(fig, "workspace-map.png")


def build_sample_folio_chart() -> None:
    labels = ["Total charges", "Payment recorded", "Remaining balance"]
    values = [92500, 50000, 42500]
    colors = [ORANGE, BLACK, YELLOW_DARK]
    fig, ax = plt.subplots(figsize=(8.7, 4.3))
    bars = ax.bar(labels, values, color=colors, width=0.58)
    ax.set_ylim(0, 112000)
    ax.set_ylabel("Illustrative amount (LKR)", color=MUTED)
    ax.set_title("Sample folio arithmetic — fictional values", loc="left", color=ORANGE_DARK, weight="bold", pad=16)
    ax.yaxis.grid(color=LINE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(LINE)
    ax.tick_params(axis="x", length=0, colors=INK, labelsize=9)
    ax.tick_params(axis="y", length=0, colors=MUTED, labelsize=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{int(value / 1000)}k"))
    for bar, value in zip(bars, values, strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 2500,
            f"{value:,.0f}",
            ha="center",
            color=INK,
            weight="bold",
        )
    fig.text(0.12, 0.01, "Room 80,000 + restaurant 12,500 − payment 50,000 = balance 42,500.", fontsize=8, color=MUTED)
    save_figure(fig, "sample-folio-chart.png")


def build_media() -> None:
    if not LOGO.is_file():
        raise FileNotFoundError(f"Product logo not found: {LOGO}")
    MEDIA.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(LOGO, MEDIA / "hospitality-plus-logo.png")
    build_architecture()
    build_workspace_chart()
    build_sample_folio_chart()
    draw_steps(
        "guest-journey.png",
        "A guest journey across front desk, operations and finance",
        [
            ("BOOK", "Guest · dates · rate"),
            ("CONFIRM", "Reservation · room"),
            ("WELCOME", "Check-in · folio"),
            ("SERVE", "Stay · dining charges"),
            ("SETTLE", "Payment · check-out"),
            ("REVIEW", "Reports · reconciliation"),
        ],
        height=3.3,
    )
    draw_steps(
        "procure-to-pay.png",
        "A controlled procure-to-pay handoff",
        [
            ("REQUEST", "Property · need"),
            ("APPROVE", "Authorized review"),
            ("ORDER", "Supplier · entity"),
            ("RECEIVE", "Quantity · stock"),
            ("MATCH", "Supplier invoice"),
            ("PAY", "Finance · reconcile"),
        ],
        height=3.3,
    )


def build_documents() -> None:
    subprocess.run(
        [
            "pandoc",
            str(SOURCE),
            "--standalone",
            "--from=markdown+raw_html",
            "--to=html5",
            f"--css={CSS.name}",
            f"--template={HERE / 'hospitality-plus-client-template.html'}",
            f"--output={HTML}",
        ],
        cwd=HERE,
        check=True,
    )
    with tempfile.TemporaryDirectory(prefix="hospitality-client-pack-") as temporary:
        work = Path(temporary)
        subprocess.run(
            [
                "pandoc",
                str(HTML),
                "--from=html",
                "--to=docx",
                f"--resource-path={HERE}",
                f"--output={DOCX}",
            ],
            cwd=HERE,
            check=True,
        )
        subprocess.run(
            [
                "google-chrome",
                "--headless",
                "--no-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--no-pdf-header-footer",
                f"--user-data-dir={work / 'chrome-profile'}",
                f"--print-to-pdf={work / PDF.name}",
                HTML.as_uri(),
            ],
            check=True,
            timeout=180,
            stdout=subprocess.DEVNULL,
        )
        generated_pdf = work / PDF.name
        if not generated_pdf.is_file():
            raise RuntimeError("Chrome did not produce the client PDF.")
        shutil.copyfile(generated_pdf, PDF)

    print(f"Created {DOCX}")
    print(f"Created {PDF}")
    print(f"Created {HTML}")


if __name__ == "__main__":
    build_media()
    build_documents()
