"""A tiny dependency-free PDF writer for experiment reports.

Only the Python standard library is used: text is set in the PDF base-14
Helvetica fonts, and tables/charts are drawn as vector graphics. That keeps the
hackathon build reproducible without pulling in ReportLab, WeasyPrint or a
headless browser.
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

# ---------------------------------------------------------------------------
# low-level PDF canvas
# ---------------------------------------------------------------------------

PAGE_W = 595.28
PAGE_H = 841.89
MARGIN = 46.0

INK = (0.188, 0.176, 0.227)
MUTED = (0.537, 0.518, 0.576)
VIOLET = (0.400, 0.337, 0.788)
ELECTRIC = (0.361, 0.404, 0.937)
ROSE = (0.788, 0.420, 0.561)
GREEN = (0.310, 0.616, 0.498)
AMBER = (0.898, 0.706, 0.290)
LINE = (0.933, 0.910, 0.941)
PAPER = (1.0, 1.0, 1.0)
WASH = (0.980, 0.973, 0.996)
LAV = (0.953, 0.937, 1.0)

_REPLACE = {
    "—": "-", "–": "-", "→": "->", "←": "<-", "·": ".", "•": "-",
    "’": "'", "‘": "'", "“": '"', "”": '"', "±": "+/-", "≥": ">=",
    "≤": "<=", "×": "x", "…": "...", "✓": "yes", "✕": "no", "≈": "~",
}


def _ascii(text: object) -> str:
    value = str(text if text is not None else "")
    for src, dst in _REPLACE.items():
        value = value.replace(src, dst)
    return value.encode("latin-1", "replace").decode("latin-1")


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


# Helvetica-ish advance widths (em units). Good enough for wrapping and alignment.
_NARROW = set("iljI.,;:'!|[](){}`")
_WIDE = set("mMW@%")
_DIGITS = set("0123456789")


def text_width(text: str, size: float, bold: bool = False) -> float:
    total = 0.0
    for ch in _ascii(text):
        if ch == " ":
            total += 0.278
        elif ch in _NARROW:
            total += 0.278
        elif ch in _WIDE:
            total += 0.86
        elif ch.isdigit():
            total += 0.556
        elif ch.isupper():
            total += 0.7
        else:
            total += 0.52
    return total * size * (1.03 if bold else 1.0)


def wrap(text: str, width: float, size: float, bold: bool = False) -> list[str]:
    words = _ascii(text).split()
    lines: list[str] = []
    current = ""
    for word in words:
        probe = f"{current} {word}".strip()
        if text_width(probe, size, bold) <= width or not current:
            current = probe
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


class Canvas:
    def __init__(self) -> None:
        self.pages: list[list[str]] = []
        self._ops: list[str] = []

    def new_page(self) -> None:
        if self._ops:
            self.pages.append(self._ops)
        self._ops = []

    def raw(self, op: str) -> None:
        self._ops.append(op)

    def fill(self, color: Sequence[float]) -> "Canvas":
        self._ops.append(f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg")
        return self

    def stroke(self, color: Sequence[float]) -> "Canvas":
        self._ops.append(f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f} RG")
        return self

    def width(self, value: float) -> "Canvas":
        self._ops.append(f"{value:.2f} w")
        return self

    def dash(self, pattern: Sequence[float] | None) -> "Canvas":
        if pattern:
            self._ops.append("[" + " ".join(f"{p:g}" for p in pattern) + "] 0 d")
        else:
            self._ops.append("[] 0 d")
        return self

    def rect(self, x: float, y: float, w: float, h: float, *, fill=None, stroke=None) -> "Canvas":
        if fill is not None:
            self.fill(fill)
        if stroke is not None:
            self.stroke(stroke)
        self._ops.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re")
        if fill is not None and stroke is not None:
            self._ops.append("B")
        elif fill is not None:
            self._ops.append("f")
        else:
            self._ops.append("S")
        return self

    def line(self, x1: float, y1: float, x2: float, y2: float, *, color=INK, width=0.8) -> "Canvas":
        self.stroke(color).width(width)
        self._ops.append(f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")
        return self

    def polyline(self, points: Iterable[tuple[float, float]], *, color=VIOLET, width=1.4) -> "Canvas":
        pts = list(points)
        if len(pts) < 2:
            return self
        self.stroke(color).width(width)
        x0, y0 = pts[0]
        self._ops.append(f"{x0:.2f} {y0:.2f} m")
        for x, y in pts[1:]:
            self._ops.append(f"{x:.2f} {y:.2f} l")
        self._ops.append("S")
        return self

    def circle(self, cx: float, cy: float, r: float, *, fill=VIOLET, stroke=None) -> "Canvas":
        k = 0.5523 * r
        self.fill(fill)
        if stroke is not None:
            self.stroke(stroke)
        self._ops.append(
            f"{cx - r:.2f} {cy:.2f} m "
            f"{cx - r:.2f} {cy + k:.2f} {cx - k:.2f} {cy + r:.2f} {cx:.2f} {cy + r:.2f} c "
            f"{cx + k:.2f} {cy + r:.2f} {cx + r:.2f} {cy + k:.2f} {cx + r:.2f} {cy:.2f} c "
            f"{cx + r:.2f} {cy - k:.2f} {cx + k:.2f} {cy - r:.2f} {cx:.2f} {cy - r:.2f} c "
            f"{cx - k:.2f} {cy - r:.2f} {cx - r:.2f} {cy - k:.2f} {cx - r:.2f} {cy:.2f} c "
            + ("B" if stroke is not None else "f")
        )
        return self

    def text(
        self,
        x: float,
        y: float,
        value: object,
        *,
        size: float = 10,
        bold: bool = False,
        color=INK,
    ) -> "Canvas":
        font = "F2" if bold else "F1"
        self._ops.append(
            f"BT /{font} {size:.2f} Tf {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg "
            f"1 0 0 1 {x:.2f} {y:.2f} Tm ({_esc(_ascii(value))}) Tj ET"
        )
        return self

    def text_right(
        self, x_right: float, y: float, value: object, *, size: float = 10, bold=False, color=INK
    ) -> "Canvas":
        w = text_width(_ascii(value), size, bold)
        return self.text(x_right - w, y, value, size=size, bold=bold, color=color)

    def build(self) -> bytes:
        if self._ops or not self.pages:
            self.pages.append(self._ops)

        base_font, bold_font = 3, 4
        next_num = 4
        page_nums: list[int] = []
        content_nums: list[int] = []
        for _ in self.pages:
            next_num += 1
            page_nums.append(next_num)
            next_num += 1
            content_nums.append(next_num)

        objs: dict[int, bytes] = {}
        objs[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
        kids = " ".join(f"{n} 0 R" for n in page_nums)
        objs[2] = f"<< /Type /Pages /Kids [{kids}] /Count {len(self.pages)} >>".encode("latin-1")
        objs[base_font] = (
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
        )
        objs[bold_font] = (
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"
        )
        for index, ops in enumerate(self.pages):
            payload = "\n".join(ops).encode("latin-1", "replace")
            objs[content_nums[index]] = (
                f"<< /Length {len(payload)} >>\nstream\n".encode("latin-1")
                + payload
                + b"\nendstream"
            )
            objs[page_nums[index]] = (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W:.2f} {PAGE_H:.2f}] "
                f"/Resources << /Font << /F1 {base_font} 0 R /F2 {bold_font} 0 R >> >> "
                f"/Contents {content_nums[index]} 0 R >>"
            ).encode("latin-1")

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: dict[int, int] = {}
        for num in sorted(objs):
            offsets[num] = len(out)
            out += f"{num} 0 obj\n".encode("latin-1") + objs[num] + b"\nendobj\n"
        xref = len(out)
        top = max(objs)
        out += f"xref\n0 {top + 1}\n".encode("latin-1")
        out += b"0000000000 65535 f \n"
        for num in range(1, top + 1):
            out += f"{offsets.get(num, 0):010d} 00000 n \n".encode("latin-1")
        out += (
            f"trailer\n<< /Size {top + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
        ).encode("latin-1")
        return bytes(out)


# ---------------------------------------------------------------------------
# report layout + content
# ---------------------------------------------------------------------------


class Report:
    def __init__(self, *, title: str = "Experiment report", subtitle: str = "") -> None:
        self.canvas = Canvas()
        self.title = title
        self.subtitle = subtitle
        self.page_no = 0
        self.y = PAGE_H - MARGIN
        self.canvas.new_page()
        self._begin_page()

    # -- page furniture -----------------------------------------------------
    def _begin_page(self) -> None:
        self.page_no += 1
        c = self.canvas
        if self.page_no == 1:
            c.rect(0, PAGE_H - 6, PAGE_W, 6, fill=VIOLET)
        # top rule + running header
        c.text(MARGIN, PAGE_H - 26, "WellLoop", size=10, bold=True, color=VIOLET)
        c.text_right(
            PAGE_W - MARGIN, PAGE_H - 26, self.title, size=8.5, color=MUTED
        )
        c.line(MARGIN, PAGE_H - 34, PAGE_W - MARGIN, PAGE_H - 34, color=LINE, width=0.8)
        self.y = PAGE_H - 54
        self._footer()

    def _footer(self) -> None:
        c = self.canvas
        c.line(MARGIN, 34, PAGE_W - MARGIN, 34, color=LINE, width=0.8)
        c.text(
            MARGIN,
            22,
            "WellLoop - synthetic data - wellness self-observation, not medical advice",
            size=7.5,
            color=MUTED,
        )
        c.text_right(PAGE_W - MARGIN, 22, f"Page {self.page_no}", size=7.5, color=MUTED)

    def new_page(self) -> None:
        self.canvas.new_page()
        self._begin_page()

    def ensure(self, height: float) -> None:
        if self.y - height < 52:
            self.new_page()

    # -- text ---------------------------------------------------------------
    def paragraph(self, text: str, *, size=9.5, color=INK, gap=6, width=None, bold=False) -> None:
        width = width or (PAGE_W - 2 * MARGIN)
        for line in wrap(text, width, size, bold):
            self.ensure(size + 4)
            self.y -= size + 2.4
            self.canvas.text(MARGIN, self.y, line, size=size, bold=bold, color=color)
        self.y -= gap

    def section(self, title: str, *, gap=8, min_block: float = 34) -> None:
        self.ensure(min_block)
        self.y -= 12
        self.canvas.text(MARGIN, self.y, title.upper(), size=8.2, bold=True, color=VIOLET)
        self.y -= 5
        self.canvas.line(MARGIN, self.y, PAGE_W - MARGIN, self.y, color=LINE, width=0.8)
        self.y -= gap

    def kv(self, label: str, value: object, *, size=9.5) -> None:
        self.ensure(size + 6)
        self.y -= size + 3
        self.canvas.text(MARGIN, self.y, label, size=size, color=MUTED)
        self.canvas.text(MARGIN + 132, self.y, value, size=size, bold=True, color=INK)

    # -- components ---------------------------------------------------------
    def stat_cards(self, items: Sequence[tuple[str, str, tuple[float, float, float]]]) -> None:
        n = len(items)
        gap = 10
        card_w = (PAGE_W - 2 * MARGIN - gap * (n - 1)) / n
        h = 58
        self.ensure(h + 6)
        top = self.y
        for i, (label, value, color) in enumerate(items):
            x = MARGIN + i * (card_w + gap)
            self.canvas.rect(x, top - h, card_w, h, fill=WASH, stroke=LINE)
            self.canvas.rect(x, top - h, 3, h, fill=color)
            self.canvas.text(x + 12, top - 18, label.upper(), size=7.2, bold=True, color=MUTED)
            self.canvas.text(x + 12, top - 42, value, size=19, bold=True, color=INK)
        self.y = top - h - 10

    def table(
        self,
        headers: Sequence[str],
        rows: Sequence[Sequence[object]],
        *,
        widths: Sequence[float],
        size=8.4,
        row_h=17,
        header_bg=LAV,
    ) -> None:
        total = sum(widths)
        scale = (PAGE_W - 2 * MARGIN) / total
        cols = [w * scale for w in widths]

        def draw_header() -> None:
            self.ensure(row_h + 6)
            top = self.y
            self.canvas.rect(MARGIN, top - row_h, sum(cols), row_h, fill=header_bg)
            x = MARGIN
            for header, w in zip(headers, cols):
                self.canvas.text(x + 6, top - row_h + 5.5, header, size=size - 0.4, bold=True, color=VIOLET)
                x += w
            self.y = top - row_h

        draw_header()
        for index, row in enumerate(rows):
            if self.y - row_h < 52:
                self.new_page()
                draw_header()
            top = self.y
            if index % 2 == 0:
                self.canvas.rect(MARGIN, top - row_h, sum(cols), row_h, fill=(0.994, 0.990, 1.0))
            x = MARGIN
            for cell, w in zip(row, cols):
                text = _ascii(cell if cell is not None else "-")
                while text and text_width(text, size) > w - 10:
                    text = text[:-1]
                self.canvas.text(x + 6, top - row_h + 5.6, text, size=size, color=INK)
                x += w
            self.canvas.line(MARGIN, top - row_h, PAGE_W - MARGIN, top - row_h, color=LINE, width=0.5)
            self.y = top - row_h
        self.y -= 8

    def bar_chart(
        self,
        groups: Sequence[tuple[str, float]],
        *,
        unit: str = "min",
        color=ELECTRIC,
        height=120,
    ) -> None:
        if not groups:
            return
        self.ensure(height + 34)
        top = self.y
        left = MARGIN + 40
        right = PAGE_W - MARGIN - 8
        bottom = top - height
        max_val = max(v for _, v in groups) or 1
        # gridlines
        for i in range(4):
            gy = bottom + (height * i / 3)
            self.canvas.line(left, gy, right, gy, color=LINE, width=0.5)
            self.canvas.text(MARGIN, gy - 2, f"{max_val * i / 3:.0f}", size=7, color=MUTED)
        slot = (right - left) / len(groups)
        bar_w = min(64, slot * 0.5)
        for i, (label, value) in enumerate(groups):
            cx = left + slot * (i + 0.5)
            bh = (value / max_val) * height
            self.canvas.rect(cx - bar_w / 2, bottom, bar_w, bh, fill=color)
            self.canvas.text(cx - 16, bottom + bh + 5, f"{value:.0f}", size=8.5, bold=True, color=INK)
            self.canvas.text(cx - text_width(label, 8) / 2, bottom - 12, label, size=8, color=MUTED)
        self.canvas.line(left, bottom, right, bottom, color=MUTED, width=0.8)
        self.canvas.text(MARGIN, top + 4, f"mean sleep onset ({unit} after 22:00)", size=7.5, color=MUTED)
        self.y = bottom - 22

    def line_chart(
        self,
        points: Sequence[tuple[int, float]],
        *,
        phase_of: dict[int, str],
        height=130,
    ) -> None:
        if len(points) < 2:
            self.paragraph("Not enough complete nights to draw a trend.", size=9, color=MUTED)
            return
        self.ensure(height + 30)
        top = self.y
        left = MARGIN + 40
        right = PAGE_W - MARGIN - 8
        bottom = top - height
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        x_min, x_max = min(xs), max(xs)
        y_min = 0
        y_max = max(60.0, math.ceil((max(ys) * 1.15) / 30.0) * 30.0)
        if x_max == x_min:
            x_max = x_min + 1

        def px(x: int) -> float:
            return left + (x - x_min) / (x_max - x_min) * (right - left)

        def py(y: float) -> float:
            return bottom + (y - y_min) / (y_max - y_min) * (height)

        # y grid
        for i in range(4):
            gy = bottom + height * i / 3
            self.canvas.line(left, gy, right, gy, color=LINE, width=0.5)
            if i < 3:
                self.canvas.text(MARGIN, gy - 2, f"{y_max * i / 3:.0f}", size=7, color=MUTED)
        # phase bands
        phases = [(x, phase_of.get(x, "")) for x in xs]
        run_start = xs[0]
        run_phase = phases[0][1]
        for idx in range(1, len(xs) + 1):
            if idx == len(xs) or phases[idx][1] != run_phase:
                end = xs[idx - 1] if idx < len(xs) else xs[-1]
                if run_phase == "intervention":
                    self.canvas.rect(px(run_start), bottom, max(2, px(end) - px(run_start)), height, fill=(0.972, 0.965, 1.0))
                if idx < len(xs):
                    run_start = xs[idx]
                    run_phase = phases[idx][1]
        # line + dots
        self.canvas.polyline([(px(x), py(y)) for x, y in points], color=VIOLET, width=1.3)
        for x, y in points:
            color = ROSE if phase_of.get(x) == "intervention" else ELECTRIC
            self.canvas.circle(px(x), py(y), 2.4, fill=color)
        self.canvas.line(left, bottom, right, bottom, color=MUTED, width=0.8)
        self.canvas.text(MARGIN, top + 4, "sleep onset by night (minutes after 22:00)", size=7.5, color=MUTED)
        # legend
        self.canvas.circle(left + 4, bottom - 12, 3, fill=ELECTRIC)
        self.canvas.text(left + 12, bottom - 14, "baseline", size=7.5, color=MUTED)
        self.canvas.circle(left + 70, bottom - 12, 3, fill=ROSE)
        self.canvas.text(left + 78, bottom - 14, "intervention", size=7.5, color=MUTED)
        self.y = bottom - 24

    def adherence(self, statuses: Sequence[str]) -> None:
        if not statuses:
            self.paragraph("No check-ins were logged for this experiment.", size=9, color=MUTED)
            return
        cell = min(12.0, (PAGE_W - 2 * MARGIN) / max(1, len(statuses)) - 1.5)
        self.ensure(30)
        top = self.y
        for i, status in enumerate(statuses):
            color = GREEN if status == "done" else AMBER if status == "skipped" else (0.812, 0.780, 0.863)
            self.canvas.rect(MARGIN + i * (cell + 1.5), top - cell, cell, cell, fill=color)
        self.y = top - cell - 12
        colors = [("done", GREEN), ("skipped", AMBER), ("unknown / missing", (0.812, 0.780, 0.863))]
        x = MARGIN
        for label, color in colors:
            self.canvas.rect(x, self.y, 7, 7, fill=color)
            self.canvas.text(x + 11, self.y + 0.5, label, size=7.5, color=MUTED)
            x += 84
        self.y -= 14


def _pct(value: float | None) -> str:
    return "-" if value is None else f"{round(value * 100)}%"


def _num(value: float | None, digits: int = 0) -> str:
    if value is None:
        return "-"
    text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return text


def _signed(value: float | None, digits: int = 0) -> str:
    if value is None:
        return "-"
    text = f"{value:+.{digits}f}"
    if digits == 0:
        text = text.replace(".0", "")
    return text


def build_experiment_report(
    detail: dict,
    *,
    store_label: str = "examples/demo.rl",
    relate_version: str = "",
    generated_at: str = "",
) -> bytes:
    result = detail.get("result") or {}
    phases = detail.get("phasesDetail") or {}
    base = phases.get("baseline") or {}
    inter = phases.get("intervention") or {}
    plan = detail.get("plan") or {}
    checkins = detail.get("checkins") or []
    confounders = detail.get("confounders") or []

    days: list[dict] = []
    for phase_name, phase in phases.items():
        for day in phase.get("days") or []:
            entry = dict(day)
            entry["phase"] = phase_name
            days.append(entry)
    days.sort(key=lambda d: d.get("dayIndex") or 0)

    onset_change = result.get("deltaOnsetMin")
    energy_change = result.get("deltaEnergy")
    adherence = result.get("adherenceRate")

    report = Report(title="Experiment report")
    c = report.canvas

    # cover / identity -----------------------------------------------------
    c.rect(MARGIN, report.y - 46, 42, 42, fill=VIOLET)
    c.text(MARGIN + 13, report.y - 34, "W", size=24, bold=True, color=PAPER)
    c.text(MARGIN + 54, report.y - 16, "WellLoop", size=20, bold=True, color=INK)
    c.text(MARGIN + 54, report.y - 30, "Personal wellness intelligence", size=8.5, color=MUTED)
    c.text_right(PAGE_W - MARGIN, report.y - 16, "EXPERIMENT REPORT", size=8, bold=True, color=VIOLET)
    c.text_right(PAGE_W - MARGIN, report.y - 30, generated_at, size=7.5, color=MUTED)
    report.y -= 58

    report.y -= 8
    for line in wrap(detail.get("name") or "Experiment", PAGE_W - 2 * MARGIN, 22, True):
        report.y -= 24
        c.text(MARGIN, report.y, line, size=22, bold=True, color=INK)
    report.y -= 12
    report.paragraph(detail.get("behaviour") or "", size=10.5, color=MUTED, gap=10)

    status = detail.get("status") or "unknown"
    report.stat_cards(
        [
            ("Sleep onset change", f"{_signed(onset_change)} min", ELECTRIC),
            ("Next-day energy", _signed(energy_change, 1), ROSE),
            ("Adherence", _pct(adherence), GREEN),
        ]
    )

    report.section("At a glance")
    report.kv("Status", status)
    report.kv("Window", f"{detail.get('startDate') or '-'} to {detail.get('endDate') or '-'}")
    report.kv("Primary outcome", detail.get("primaryOutcome") or plan.get("primaryOutcome") or "-")
    report.kv("Secondary outcome", detail.get("secondaryOutcome") or plan.get("secondaryOutcome") or "-")
    report.kv("Plan locked", (plan.get("lockedAt") or detail.get("lockedAt") or "-")[:10])
    report.kv("Minimum nights", plan.get("minN") if plan.get("minN") is not None else "-")
    if result.get("ciLow") is not None and result.get("ciHigh") is not None:
        report.kv(
            "Likely range (sleep)",
            f"{_num(result.get('ciLow'))} to {_num(result.get('ciHigh'))} min",
        )

    report.section("How to use this report")
    report.paragraph(
        "Keep it as a dated record of what you tried and what changed. Share it with a "
        "clinician, coach or friend when you talk about sleep and energy. Re-export it "
        "after more days so you compare like with like. Treat it as a personal "
        "observation, not a diagnosis.",
        size=9.5,
        color=INK,
    )

    # narrative ------------------------------------------------------------
    report.section("What the result says")
    if result.get("summary"):
        report.paragraph(result.get("summary"), size=9.8)
    else:
        report.paragraph(
            "This experiment has not been evaluated yet. Check in for a few more days, "
            "then evaluate it to produce a result.",
            size=9.5,
            color=MUTED,
        )

    # phase comparison -----------------------------------------------------
    report.section("Phase comparison")
    rows = []
    for name in ("baseline", "intervention"):
        phase = phases.get(name) or {}
        adherence_counts = phase.get("adherence") or {}
        rows.append(
            [
                name,
                f"{(phase.get('startDate') or '-')[5:]} to {(phase.get('endDate') or '-')[5:]}",
                phase.get("n", "-"),
                _num(phase.get("meanOnset")),
                _num(phase.get("meanEnergy"), 1),
                phase.get("missingDays", "-"),
                adherence_counts.get("done", 0),
                adherence_counts.get("skipped", 0),
                adherence_counts.get("unknown", 0),
            ]
        )
    report.table(
        ["Phase", "Window", "Nights", "Mean onset", "Mean energy", "Missing", "Done", "Skipped", "Unknown"],
        rows,
        widths=[66, 92, 44, 62, 62, 46, 40, 44, 50],
    )

    report.section("Sleep onset by night", min_block=150)
    chart_points = [
        (int(d.get("dayIndex") or 0), float(d["onsetMin"]))
        for d in days
        if d.get("onsetMin") is not None
    ]
    phase_of = {int(d.get("dayIndex") or 0): d.get("phase") for d in days}
    report.line_chart(chart_points, phase_of=phase_of)

    report.section("Adherence", min_block=90)
    statuses = [str(item.get("status") or "unknown") for item in checkins]
    report.adherence(statuses)
    report.paragraph(
        f"{sum(1 for s in statuses if s == 'done')} done, "
        f"{sum(1 for s in statuses if s == 'skipped')} skipped, "
        f"{sum(1 for s in statuses if s != 'done' and s != 'skipped')} unknown or not logged.",
        size=8.5,
        color=MUTED,
        gap=4,
    )

    # day-by-day -----------------------------------------------------------
    report.section("Day-by-day evidence", min_block=70)
    day_rows = []
    for day in days:
        day_rows.append(
            [
                day.get("date") or "-",
                day.get("phase") or "-",
                day.get("onsetTime") or (_num(day.get("onsetMin")) + " min" if day.get("onsetMin") is not None else "-"),
                _num(day.get("energy"), 1) if day.get("energy") is not None else "-",
                day.get("checkIn") or "-",
                ", ".join(sorted(day.get("confounders") or [])) or "-",
            ]
        )
    report.table(
        ["Date", "Phase", "Sleep onset", "Energy", "Check-in", "Confounders"],
        day_rows,
        widths=[74, 74, 78, 48, 58, 180],
        size=8,
        row_h=15,
    )

    # confounders + method -------------------------------------------------
    report.section("Confounders in this window")
    names = sorted({(item.get("label") or item.get("name") or "").replace("_", " ") for item in confounders})
    names = [name for name in names if name]
    if names:
        report.paragraph(
            "These real-life events can move sleep or energy on their own: " + ", ".join(names) + ".",
            size=9.3,
        )
    else:
        report.paragraph("No confounders were flagged in this window.", size=9.3, color=MUTED)

    report.section("How this was computed")
    report.paragraph(
        "WellLoop compares complete nights in the baseline window with complete nights in "
        "the intervention window. Missing nights are excluded, never scored as zero. The "
        "95% interval is a bootstrap estimate, so a wide interval means the sample is "
        "still small.",
        size=9.2,
    )
    report.kv("Store", store_label)
    if relate_version:
        report.kv("Relate", relate_version)
    report.kv("Experiment id", detail.get("id") or "-")
    report.kv("Reproduce", "make demo, then open /api/export/experiment/{id}.pdf")

    report.section("Limits")
    for line in [
        "This is an observational comparison in one person, not a controlled trial.",
        "Sleep and energy are self-reported; both are noisy measurements.",
        "Travel, illness, late exercise and stress can all move the outcome.",
        "A change in sleep timing is not proof that the behaviour caused it.",
    ]:
        report.paragraph("- " + line, size=9, color=INK, gap=2)

    return report.canvas.build()
