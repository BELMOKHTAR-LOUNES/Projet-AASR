#!/usr/bin/env python3
"""Convertit le rapport Markdown en PDF avec ReportLab.

Seul un sous-ensemble simple de Markdown est utilise (titres, paragraphes,
listes, tableaux pipe, images et legendes). Le fichier source reste
``report/rapport.md`` ; le PDF est un produit derive, toujours regenerate apres
une execution des experiences.

Reference : https://www.reportlab.com/docs/reportlab-userguide.pdf
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (HRFlowable, Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle,
                                XPreformatted)

ROOT = Path(__file__).resolve().parent.parent / "report"
SRC = ROOT / "rapport.md"
OUT = ROOT / "rapport.pdf"

styles = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9.2, leading=13.2,
                      alignment=TA_JUSTIFY, spaceAfter=6)
H1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=15, leading=19,
                    spaceBefore=12, spaceAfter=8, textColor=colors.HexColor("#1d3557"))
H2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=11.5, leading=15,
                    spaceBefore=10, spaceAfter=5, textColor=colors.HexColor("#2b7bba"))
H3 = ParagraphStyle("h3", parent=styles["Heading3"], fontSize=10, leading=13,
                    spaceBefore=7, spaceAfter=4)
CAPTION = ParagraphStyle("caption", parent=BODY, fontSize=7.8, leading=10,
                         alignment=1, textColor=colors.HexColor("#555555"), spaceAfter=10)
LIST = ParagraphStyle("list", parent=BODY, leftIndent=12, bulletIndent=3, spaceAfter=3)
CODE = ParagraphStyle("code", parent=BODY, fontName="Courier", fontSize=7.0, leading=8.6,
                      backColor=colors.HexColor("#f2f4f7"), borderColor=colors.HexColor("#c9d3df"),
                      borderWidth=0.4, borderPadding=5, alignment=0, spaceAfter=8)

# Styles de la page de garde (bloc <!-- COVER --> ... <!-- /COVER -->).
COVER_SMALL = ParagraphStyle("cover_small", parent=BODY, alignment=1, fontSize=8.4,
                             leading=11, textColor=colors.HexColor("#444444"), spaceAfter=1)
COVER_CENTER = ParagraphStyle("cover_center", parent=BODY, alignment=1, fontSize=10,
                              leading=14, spaceAfter=2)
COVER_BOLD = ParagraphStyle("cover_bold", parent=COVER_CENTER, fontName="Helvetica-Bold",
                            fontSize=10.5, leading=14, spaceBefore=2, spaceAfter=3)
COVER_TITLE = ParagraphStyle("cover_title", parent=COVER_BOLD, fontSize=17, leading=21,
                             textColor=colors.HexColor("#1d3557"), spaceBefore=6, spaceAfter=8)
COVER_THEME = ParagraphStyle("cover_theme", parent=COVER_BOLD, fontSize=12.5, leading=16,
                             textColor=colors.HexColor("#2b7bba"), spaceAfter=2)

FOOTER_TEXT = "Projet AASR - detection d'anomalies zero-day"
HEADER_TEXT = ""
PAGE_MARGIN = 1.8 * cm
PRO_LAYOUT = False

# Mise en page "pro" activee par <!-- layout: pro --> (rapport uniquement).
BODY_PRO = ParagraphStyle("body_pro", parent=BODY, fontSize=9.4, leading=13.4, spaceAfter=6)
H1_PRO = ParagraphStyle("h1_pro", parent=H1, fontSize=15.5, leading=19.5, spaceBefore=12,
                        spaceAfter=8, keepWithNext=1)
H2_PRO = ParagraphStyle("h2_pro", parent=H2, fontSize=12, leading=15.5, spaceBefore=10,
                        spaceAfter=6, keepWithNext=1)
H3_PRO = ParagraphStyle("h3_pro", parent=H3, fontSize=10.2, leading=13.5, keepWithNext=1)
CAPTION_PRO = ParagraphStyle("caption_pro", parent=CAPTION, fontSize=8, leading=10.2,
                             spaceAfter=7)


def inline(text: str) -> str:
    """Echappement XML + gras/italique/code-present dans le Markdown.

    Les passages entre backticks sont proteges : le code peut contenir des
    asterisques ou des crochets qui ne doivent pas etre interprets comme du
    gras / de l'italique.
    """
    parts = text.split("`")
    out = []
    for i, part in enumerate(parts):
        escaped = part.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if i % 2 == 1:
            out.append('<font face="Courier">' + escaped + "</font>")
        else:
            escaped = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", escaped)
            escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", escaped)
            out.append(escaped)
    return "".join(out)


def _page_number(canvas, doc):
    canvas.saveState()
    if PRO_LAYOUT and HEADER_TEXT and doc.page > 1:
        canvas.setStrokeColor(colors.HexColor("#1d3557"))
        canvas.setLineWidth(0.5)
        canvas.line(PAGE_MARGIN, A4[1] - 1.45 * cm, A4[0] - PAGE_MARGIN, A4[1] - 1.45 * cm)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#1d3557"))
        canvas.drawString(PAGE_MARGIN, A4[1] - 1.28 * cm, HEADER_TEXT)
        canvas.drawRightString(A4[0] - PAGE_MARGIN, A4[1] - 1.28 * cm,
                               "Année universitaire 2026-2027")
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawRightString(A4[0] - PAGE_MARGIN, 1.0 * cm, f"Page {doc.page}")
    canvas.drawString(PAGE_MARGIN, 1.0 * cm, FOOTER_TEXT)
    canvas.restoreState()


def build(src: Path = SRC, out: Path = OUT) -> None:
    global FOOTER_TEXT, HEADER_TEXT, PAGE_MARGIN, PRO_LAYOUT
    global BODY, H1, H2, H3, CAPTION
    FOOTER_TEXT = "Projet AASR - detection d'anomalies zero-day"
    HEADER_TEXT = ""
    PAGE_MARGIN = 1.8 * cm
    PRO_LAYOUT = False
    BODY = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9.2, leading=13.2,
                          alignment=TA_JUSTIFY, spaceAfter=6)
    H1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=15, leading=19,
                        spaceBefore=12, spaceAfter=8, textColor=colors.HexColor("#1d3557"))
    H2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=11.5, leading=15,
                        spaceBefore=10, spaceAfter=5, textColor=colors.HexColor("#2b7bba"))
    H3 = ParagraphStyle("h3", parent=styles["Heading3"], fontSize=10, leading=13,
                        spaceBefore=7, spaceAfter=4)
    CAPTION = ParagraphStyle("caption", parent=BODY, fontSize=7.8, leading=10,
                             alignment=1, textColor=colors.HexColor("#555555"), spaceAfter=10)
    lines = src.read_text(encoding="utf-8").splitlines()
    story = []
    i = 0
    in_code = False
    code_buf: list[str] = []
    while i < len(lines):
        line = lines[i].rstrip()
        # Pied de page configurable : <!-- footer: texte -->
        if line.startswith("<!-- footer:") and line.endswith("-->"):
            FOOTER_TEXT = line[len("<!-- footer:"):-3].strip()
            i += 1
            continue
        if line.strip() == "<!-- layout: pro -->":
            PRO_LAYOUT = True
            PAGE_MARGIN = 1.9 * cm
            HEADER_TEXT = "Rapport de projet AASR - BELMOKHTAR Lounes & BEN CHERIF Amine"
            BODY, H1, H2, H3, CAPTION = BODY_PRO, H1_PRO, H2_PRO, H3_PRO, CAPTION_PRO
            i += 1
            continue
        # Page de garde : <!-- COVER --> ... <!-- /COVER --> puis saut de page.
        if line.strip() == "<!-- COVER -->":
            i += 1
            while i < len(lines) and lines[i].strip() != "<!-- /COVER -->":
                raw = lines[i].strip()
                if raw.startswith("@space@"):
                    try:
                        pts = float(raw[len("@space@"):])
                    except ValueError:
                        pts = 8
                    story.append(Spacer(1, pts))
                elif raw.startswith("@logo@"):
                    rel = raw[len("@logo@"):].strip()
                    path = (ROOT / rel).resolve()
                    if path.exists():
                        from PIL import Image as PILImage
                        with PILImage.open(path) as pim:
                            iw, ih = pim.size
                        width = 2.7 * cm
                        logo = Image(str(path), width=width, height=width * ih / iw)
                        story.append(Table([[logo]], hAlign="CENTER"))
                elif raw == "@rule@":
                    story.append(HRFlowable(width="70%", thickness=0.8,
                                            color=colors.HexColor("#1d3557"),
                                            spaceBefore=3, spaceAfter=3, hAlign="CENTER"))
                else:
                    for marker, style in (("@small@", COVER_SMALL), ("@center@", COVER_CENTER),
                                          ("@bold@", COVER_BOLD), ("@title@", COVER_TITLE),
                                          ("@theme@", COVER_THEME)):
                        if raw.startswith(marker):
                            story.append(Paragraph(inline(raw[len(marker):]), style))
                            break
                i += 1
            i += 1
            story.append(PageBreak())
            continue
        # Blocs de code debutes par ``` : rendus monospace avec XPreformatted.
        if line.startswith("```"):
            if in_code:
                escaped = "\n".join(code_buf).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(XPreformatted(escaped, CODE))
                story.append(Spacer(1, 2))
                code_buf, in_code = [], False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_buf.append(lines[i])
            i += 1
            continue
        if not line.strip():
            i += 1
            continue
        if line.startswith("![") and "]" in line:
            m = re.match(r"!\[(.*?)\]\((.*?)\)", line)
            if m:
                caption, rel = m.groups()
                path = (ROOT / rel).resolve()
                if path.exists():
                    from PIL import Image as PILImage
                    with PILImage.open(path) as im:
                        w, h = im.size
                    max_w = 12 * cm
                    img = Image(str(path), width=max_w, height=max_w * h / w)
                    story.append(KeepTogether([img, Paragraph(inline(caption), CAPTION)]))
                else:
                    story.append(Paragraph(f"[Figure manquante : {rel}]", CAPTION))
                i += 1
                continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            header = [c.strip() for c in line.strip().strip("|").split("|")]
            i += 2
            data = [header]
            while i < len(lines) and lines[i].strip().startswith("|"):
                data.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            table = Table([[Paragraph(inline(c), ParagraphStyle("cell", parent=BODY, fontSize=7.4,
                                                                leading=9.2)) for c in row]
                           for row in data], repeatRows=1, hAlign="LEFT")
            n = len(header)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dce6f1")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#9fb3c8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f7fa")]),
            ]))
            story.append(table)
            story.append(Spacer(1, 8))
            continue
        if line.startswith("### "):
            story.append(Paragraph(inline(line[4:]), H3))
        elif line.startswith("## "):
            story.append(Paragraph(inline(line[3:]), H2))
        elif line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), H1))
        elif line.strip() == "\\newpage" or line.strip() == "---":
            story.append(PageBreak())
        elif line.startswith("- "):
            story.append(Paragraph("&bull; " + inline(line[2:]), LIST))
        else:
            story.append(Paragraph(inline(line), BODY))
        i += 1

    top = 2.0 * cm if PRO_LAYOUT else 1.7 * cm
    bottom = 1.7 * cm if PRO_LAYOUT else 1.6 * cm
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=PAGE_MARGIN,
                            rightMargin=PAGE_MARGIN, topMargin=top,
                            bottomMargin=bottom,
                            title=f"Projet AASR - {src.stem}",
                            author="BELMOKHTAR Lounes, BEN CHERIF Amine - encadrement F. CHERIFI")
    doc.build(story, onFirstPage=_page_number, onLaterPages=_page_number)
    print(f"[save] {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=SRC, help="Markdown source")
    parser.add_argument("--out", type=Path, default=OUT, help="PDF de sortie")
    args = parser.parse_args()
    build(args.src, args.out)
