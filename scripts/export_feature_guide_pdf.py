#!/usr/bin/env python3
"""Export docs/FEATURE_GUIDE.md to docs/FEATURE_GUIDE.pdf."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "docs" / "FEATURE_GUIDE.md"
PDF_PATH = ROOT / "docs" / "FEATURE_GUIDE.pdf"
FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"


class GuidePDF(FPDF):
    def __init__(self) -> None:
        super().__init__(format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        for style in ("", "B", "I", "BI"):
            self.add_font("Body", style, FONT_PATH)
        self.set_font("Body", size=10)

    def header_block(self) -> None:
        pass

    def h1(self, text: str) -> None:
        self.ln(4)
        self.set_font("Body", "B", 20)
        self.set_text_color(0, 122, 255)
        self.multi_cell(0, 10, text)
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def h2(self, text: str) -> None:
        self.ln(6)
        self.set_font("Body", "B", 14)
        self.multi_cell(0, 8, text)
        self.ln(1)
        self.set_draw_color(210, 210, 210)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(3)

    def h3(self, text: str) -> None:
        self.ln(4)
        self.set_font("Body", "B", 11)
        self.multi_cell(0, 6, text)
        self.ln(1)

    def paragraph(self, text: str) -> None:
        if not text:
            return
        self.set_x(self.l_margin)
        self.set_font("Body", size=10)
        self.multi_cell(0, 5.5, text)
        self.ln(2)

    def bullet(self, text: str, indent: int = 0) -> None:
        x = self.l_margin + indent
        self.set_x(x)
        self.set_font("Body", size=10)
        self.multi_cell(0, 5.5, f"• {text}")

    def table(self, rows: list[list[str]]) -> None:
        if not rows:
            return
        col_count = max(len(r) for r in rows)
        usable = self.w - self.l_margin - self.r_margin
        col_w = usable / col_count
        line_h = 5.5

        for r_idx, row in enumerate(rows):
            padded = [strip_inline(c) for c in row] + [""] * (col_count - len(row))
            is_header = r_idx == 0
            self.set_font("Body", "B" if is_header else "", 9 if col_count > 4 else 10)

            x0 = self.l_margin
            y0 = self.get_y()
            if y0 + line_h * 3 > self.h - self.b_margin:
                self.add_page()
                y0 = self.get_y()

            max_lines = 1
            for cell in padded:
                if not cell:
                    continue
                max_lines = max(max_lines, max(1, len(cell) // max(1, int(col_w / 2.2)) + 1))
            row_h = max(line_h * max_lines + 3, line_h + 3)

            for col_idx, cell in enumerate(padded):
                x = x0 + col_idx * col_w
                self.rect(x, y0, col_w, row_h)
                self.set_xy(x + 1.5, y0 + 1.5)
                self.multi_cell(col_w - 3, line_h, cell or " ")

            self.set_xy(self.l_margin, y0 + row_h)

        self.ln(3)
        self.set_font("Body", size=10)

    def code_block(self, lines: list[str]) -> None:
        self.set_font("Body", size=8)
        self.set_fill_color(245, 245, 245)
        text = "\n".join(lines)
        self.multi_cell(0, 4.5, text, fill=True)
        self.ln(3)
        self.set_font("Body", size=10)


def strip_inline(text: str) -> str:
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text.strip()


def parse_table(lines: list[str], start: int) -> tuple[list[list[str]], int]:
    rows: list[list[str]] = []
    i = start
    while i < len(lines):
        line = lines[i].strip()
        if not line.startswith("|"):
            break
        if re.match(r"^\|[-:\s|]+\|$", line):
            i += 1
            continue
        cells = [strip_inline(c) for c in line.strip("|").split("|")]
        rows.append(cells)
        i += 1
    return rows, i


def export(md_path: Path, pdf_path: Path) -> None:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    pdf = GuidePDF()
    pdf.add_page()

    i = 0
    in_code = False
    code_lines: list[str] = []

    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()

        if line.strip().startswith("```"):
            if in_code:
                pdf.code_block(code_lines)
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not line.strip():
            i += 1
            continue

        if line.strip() == "---":
            pdf.ln(2)
            i += 1
            continue

        if line.startswith("# "):
            pdf.h1(strip_inline(line[2:]))
            i += 1
            continue

        if line.startswith("## "):
            pdf.h2(strip_inline(line[3:]))
            i += 1
            continue

        if line.startswith("### "):
            pdf.h3(strip_inline(line[4:]))
            i += 1
            continue

        if line.strip().startswith("|"):
            rows, i = parse_table(lines, i)
            pdf.table(rows)
            continue

        if line.lstrip().startswith("- "):
            pdf.bullet(strip_inline(line.lstrip()[2:]))
            i += 1
            continue

        if re.match(r"^\d+\.\s", line.lstrip()):
            num, rest = line.lstrip().split(".", 1)
            pdf.bullet(f"{num}. {strip_inline(rest.strip())}")
            i += 1
            continue

        if line.startswith(">"):
            pdf.paragraph(strip_inline(line.lstrip("> ").strip()))
            i += 1
            continue

        pdf.paragraph(strip_inline(line))
        i += 1

    pdf.output(str(pdf_path))


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else MD_PATH
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else PDF_PATH
    export(src, dst)
    print(f"Wrote {dst} ({dst.stat().st_size:,} bytes)")
