#!/usr/bin/env python3
"""
Compile Markdown articles and slide presentations into:
  1. Interactive self-contained HTML5 slide decks (.html)
  2. Landscape 16:9 printable PDF slide decks (.pdf) via ReportLab
  3. Formatted printable PDF articles (.pdf) via ReportLab
"""

import html
import os
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = "/botworkspace/hsv"
ART_DIR = os.path.join(BASE_DIR, "articles")
PRES_DIR = os.path.join(BASE_DIR, "presentations")
RES_DIR = os.path.join(BASE_DIR, "results")


def md_inline_to_rl(text: str) -> str:
    """Convert basic markdown bold/italic/code/math symbols into ReportLab XML markup safely."""
    replacements = {
        "$\\text{CD8}^+ \\text{T}_{\\text{RM}}$": "CD8+ T_RM",
        "$\\text{CD4}^+$": "CD4+",
        "$\\text{T}_{\\text{RM}}$": "T_RM",
        "$TR_L/IR_L$": "TR_L/IR_L",
        "$IR_S/TR_S$": "IR_S/TR_S",
        "$TR_L, IR_L$": "TR_L, IR_L",
        "$IR_S, TR_S$": "IR_S, TR_S",
        "$U_L$": "U_L",
        "$U_S$": "U_S",
        "$G_0$": "G0",
        "$\\ge$": ">=",
        "$\\le$": "<=",
        "$\\to$": "->",
        "$\\approx$": "~",
        "$>10^4$": ">10^4",
        "$>99.9\\%$": ">99.9%",
        "$5\\text{mC}$": "5mC",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    # Strip residual $...$
    text = re.sub(r"\$([^$]+)\$", r"\1", text)
    s = escape(text)
    # Bold **...**
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    # Italic *...*
    s = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<i>\1</i>", s)
    # Code `...`
    s = re.sub(r"`([^`]+?)`", r'<font face="Courier" color="#1e3a8a">\1</font>', s)
    return s


def md_inline_to_html(text: str) -> str:
    replacements = {
        "$\\text{CD8}^+ \\text{T}_{\\text{RM}}$": "CD8<sup>+</sup> T<sub>RM</sub>",
        "$\\text{T}_{\\text{RM}}$": "T<sub>RM</sub>",
        "$TR_L/IR_L$": "TR<sub>L</sub>/IR<sub>L</sub>",
        "$IR_S/TR_S$": "IR<sub>S</sub>/TR<sub>S</sub>",
        "$U_L$": "U<sub>L</sub>",
        "$U_S$": "U<sub>S</sub>",
        "$G_0$": "G<sub>0</sub>",
        "$\\to$": "&rarr;",
        "$\\ge$": "&ge;",
        "$>10^4$": "&gt;10<sup>4</sup>",
    }
    s = html.escape(text)
    for k, v in replacements.items():
        s = s.replace(html.escape(k), v)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"`([^`]+?)`", r"<code>\1</code>", s)
    return s


def parse_slides(md_path: str) -> tuple[str, list[dict]]:
    with open(md_path, "r", encoding="utf-8") as f:
        text = f.read()
    lines = text.splitlines()
    deck_title = lines[0].lstrip("# ").strip() if lines else "Presentation"
    raw_slides = re.split(r"\n##\s+", text)[1:]
    slides = []
    for chunk in raw_slides:
        chunk_lines = [ln.rstrip() for ln in chunk.strip().splitlines()]
        title = chunk_lines[0].strip()
        bullets = []
        for ln in chunk_lines[1:]:
            st = ln.strip()
            if not st or st == "---":
                continue
            indent = 1 if ln.startswith("  ") else 0
            st = re.sub(r"^[-*]\s+", "", st)
            st = re.sub(r"^\d+\.\s+", "• ", st)
            bullets.append((indent, st))
        slides.append({"title": title, "bullets": bullets})
    return deck_title, slides


def build_html_deck(deck_title: str, slides: list[dict], fig_map: dict, out_html: str, theme_accent: str):
    slide_divs = []
    n = len(slides)
    for idx, sl in enumerate(slides, 1):
        fig_html = ""
        if idx in fig_map:
            rel_img, cap = fig_map[idx]
            fig_html = f'<div class="fig-wrap"><img src="{rel_img}" alt="{html.escape(cap)}"><div class="cap">{html.escape(cap)}</div></div>'
        items_html = []
        for indent, b in sl["bullets"]:
            cls = "sub-bullet" if indent else "main-bullet"
            items_html.append(f'<li class="{cls}">{md_inline_to_html(b)}</li>')
        ul_html = "<ul>" + "".join(items_html) + "</ul>"
        active_cls = " active" if idx == 1 else ""
        slide_divs.append(
            f"""
            <section class="slide{active_cls}" id="slide-{idx}">
              <div class="slide-header">
                <span class="badge">Slide {idx} / {n}</span>
                <h2>{md_inline_to_html(sl['title'])}</h2>
              </div>
              <div class="slide-body {'two-col' if fig_html else ''}">
                <div class="text-col">{ul_html}</div>
                {fig_html}
              </div>
            </section>
            """
        )

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(deck_title)}</title>
<style>
  :root {{ --accent: {theme_accent}; --bg: #f8fafc; --card: #ffffff; --ink: #0f172a; --muted: #475569; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--ink); }}
  header {{ background: var(--ink); color: #fff; padding: 12px 28px; display: flex; justify-content: space-between; align-items: center; }}
  header h1 {{ font-size: 16px; margin: 0; font-weight: 600; opacity: 0.95; }}
  .controls button {{ background: var(--accent); color: #fff; border: none; border-radius: 6px; padding: 7px 14px; margin-left: 6px; cursor: pointer; font-weight: 600; }}
  .controls button:hover {{ opacity: 0.9; }}
  main {{ max-width: 1240px; margin: 24px auto; padding: 0 20px; }}
  .slide {{ display: none; background: var(--card); border-radius: 16px; padding: 36px 44px; min-height: 620px; box-shadow: 0 10px 30px rgba(15,23,42,0.08); border-top: 6px solid var(--accent); }}
  .slide.active {{ display: block; }}
  .badge {{ display: inline-block; background: #e2e8f0; color: #1e293b; font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 999px; margin-bottom: 10px; }}
  .slide-header h2 {{ margin: 4px 0 20px 0; font-size: 28px; color: var(--ink); line-height: 1.25; }}
  .slide-body.two-col {{ display: grid; grid-template-columns: 1.05fr 0.95fr; gap: 26px; align-items: start; }}
  ul {{ margin: 0; padding-left: 22px; }}
  li.main-bullet {{ font-size: 18px; line-height: 1.55; margin-bottom: 12px; color: #1e293b; }}
  li.sub-bullet {{ font-size: 16px; line-height: 1.48; margin-left: 22px; margin-bottom: 8px; color: var(--muted); list-style-type: circle; }}
  code {{ background: #eff6ff; color: #1d4ed8; padding: 2px 6px; border-radius: 4px; font-size: 0.92em; }}
  .fig-wrap {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 12px; text-align: center; }}
  .fig-wrap img {{ max-width: 100%; height: auto; border-radius: 6px; }}
  .cap {{ font-size: 12px; color: var(--muted); margin-top: 8px; }}
  footer {{ text-align: center; color: var(--muted); font-size: 13px; padding: 8px 0 24px; }}
  @media print {{
    header, footer {{ display: none; }}
    .slide {{ display: block !important; page-break-after: always; box-shadow: none; border: 1px solid #cbd5e1; margin-bottom: 20px; }}
  }}
</style>
</head>
<body>
<header>
  <h1>{html.escape(deck_title)}</h1>
  <div class="controls">
    <button onclick="go(-1)">&larr; Prev</button>
    <span id="counter" style="margin:0 10px;font-size:14px;">1 / {n}</span>
    <button onclick="go(1)">Next &rarr;</button>
    <button onclick="toggleAll()" style="background:#475569;">Show All / Print View</button>
  </div>
</header>
<main>
  {''.join(slide_divs)}
</main>
<footer>Use Left/Right Arrow keys or buttons to navigate slides &bull; HSV Cure Research Repository (/botworkspace/hsv)</footer>
<script>
  let cur = 1;
  const total = {n};
  let allMode = false;
  function show(k) {{
    if (allMode) return;
    cur = Math.max(1, Math.min(total, k));
    document.querySelectorAll('.slide').forEach((el, idx) => {{
      el.classList.toggle('active', idx + 1 === cur);
    }});
    document.getElementById('counter').textContent = cur + ' / ' + total;
  }}
  function go(delta) {{ show(cur + delta); }}
  function toggleAll() {{
    allMode = !allMode;
    document.querySelectorAll('.slide').forEach((el, idx) => {{
      el.classList.toggle('active', allMode || (idx + 1 === cur));
    }});
  }}
  document.addEventListener('keydown', (e) => {{
    if (e.key === 'ArrowRight' || e.key === ' ') go(1);
    if (e.key === 'ArrowLeft') go(-1);
  }});
</script>
</body>
</html>
"""
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(doc)


def build_pdf_deck(deck_title: str, slides: list[dict], fig_map_abs: dict, out_pdf: str, accent_hex: str):
    page_w, page_h = landscape(A4)
    doc = SimpleDocTemplate(
        out_pdf,
        pagesize=(page_w, page_h),
        leftMargin=36,
        rightMargin=36,
        topMargin=32,
        bottomMargin=32,
    )
    styles = getSampleStyleSheet()
    st_badge = ParagraphStyle("Badge", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor(accent_hex), spaceAfter=4, fontName="Helvetica-Bold")
    st_title = ParagraphStyle("SlideTitle", parent=styles["Heading1"], fontSize=18, leading=22, textColor=colors.HexColor("#0f172a"), spaceAfter=10, fontName="Helvetica-Bold")
    st_bul = ParagraphStyle("SlideBul", parent=styles["Normal"], fontSize=11.5, leading=16, leftIndent=14, spaceAfter=6, textColor=colors.HexColor("#1e293b"))
    st_sub = ParagraphStyle("SlideSub", parent=styles["Normal"], fontSize=10.2, leading=14.2, leftIndent=30, spaceAfter=4, textColor=colors.HexColor("#475569"))

    story = []
    n = len(slides)
    for idx, sl in enumerate(slides, 1):
        story.append(Paragraph(f"SLIDE {idx} OF {n}  |  {escape(deck_title[:75])}", st_badge))
        story.append(Paragraph(md_inline_to_rl(sl["title"]), st_title))
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor(accent_hex), spaceAfter=10))

        for indent, b in sl["bullets"]:
            prefix = "&ndash; " if indent else "&bull; "
            story.append(Paragraph(prefix + md_inline_to_rl(b), st_sub if indent else st_bul))

        if idx in fig_map_abs and os.path.exists(fig_map_abs[idx]):
            story.append(Spacer(1, 6))
            img = RLImage(fig_map_abs[idx], width=6.4 * inch, height=3.1 * inch, kind="proportional")
            story.append(img)

        if idx < n:
            story.append(PageBreak())

    doc.build(story)


def build_article_pdf(md_path: str, figs_to_append: list[str], out_pdf: str):
    doc = SimpleDocTemplate(
        out_pdf,
        pagesize=A4,
        leftMargin=44,
        rightMargin=44,
        topMargin=42,
        bottomMargin=42,
    )
    styles = getSampleStyleSheet()
    st_h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16.5, leading=21, textColor=colors.HexColor("#0f172a"), spaceAfter=10, fontName="Helvetica-Bold")
    st_h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, leading=17, textColor=colors.HexColor("#1e3a8a"), spaceBefore=12, spaceAfter=6, fontName="Helvetica-Bold")
    st_h3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=11, leading=14.5, textColor=colors.HexColor("#0f766e"), spaceBefore=8, spaceAfter=4, fontName="Helvetica-Bold")
    st_p = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.8, leading=14, textColor=colors.HexColor("#1e293b"), spaceAfter=6)
    st_li = ParagraphStyle("LI", parent=st_p, leftIndent=14, spaceAfter=4)
    st_tbl = ParagraphStyle("Tbl", parent=st_p, fontSize=7.8, leading=10.5, spaceAfter=2)

    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    story = []
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        st = ln.strip()
        if not st:
            i += 1
            continue
        if st == "---":
            story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#cbd5e1"), spaceBefore=4, spaceAfter=6))
            i += 1
            continue
        if st.startswith("# "):
            story.append(Paragraph(md_inline_to_rl(st[2:]), st_h1))
            i += 1
            continue
        if st.startswith("## "):
            story.append(Paragraph(md_inline_to_rl(st[3:]), st_h2))
            i += 1
            continue
        if st.startswith("### "):
            story.append(Paragraph(md_inline_to_rl(st[4:]), st_h3))
            i += 1
            continue
        if st.startswith("|"):
            tbl_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row_str = lines[i].strip().strip("|")
                cells = [c.strip() for c in row_str.split("|")]
                if not all(re.match(r"^:?-{2,}:?$", c) for c in cells):
                    tbl_rows.append([Paragraph(md_inline_to_rl(c), st_tbl) for c in cells])
                i += 1
            if tbl_rows:
                ncols = len(tbl_rows[0])
                avail_w = A4[0] - 88
                col_w = avail_w / max(1, ncols)
                t = Table(tbl_rows, colWidths=[col_w] * ncols, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eff6ff")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]))
                story.append(Spacer(1, 4))
                story.append(t)
                story.append(Spacer(1, 8))
            continue
        if re.match(r"^([-*]|\d+\.)\s+", st):
            clean_li = re.sub(r"^[-*]\s+", "&bull; ", st)
            story.append(Paragraph(md_inline_to_rl(clean_li), st_li))
            i += 1
            continue

        story.append(Paragraph(md_inline_to_rl(st), st_p))
        i += 1

    for fig_p in figs_to_append:
        if os.path.exists(fig_p):
            story.append(Spacer(1, 12))
            story.append(RLImage(fig_p, width=6.6 * inch, height=3.6 * inch, kind="proportional"))

    doc.build(story)


def main():
    # 1. Technical Presentation (HTML + PDF)
    t1, s1 = parse_slides(os.path.join(PRES_DIR, "01_scientific_investor_presentation.md"))
    build_html_deck(
        t1, s1,
        {
            6: ("../results/fig2_synergy_and_pan_hsv_map.png", "Pan-HSV-1/2 5-Cut Episomal Target Map & Delivery-Immunity Synergy"),
            9: ("../results/fig1_cure_regimen_comparison.png", "365-Day Simulated Cohort Outcomes Across Therapeutic & Curative Regimens"),
            12: ("../results/fig3_rd_timeline_and_cost_breakdown.png", "Stage-Gated Action Plan, P50/P80 R&D Cost Model & Per-Patient COGS"),
        },
        os.path.join(PRES_DIR, "01_scientific_investor_deck.html"),
        theme_accent="#1d4ed8",
    )
    build_pdf_deck(
        t1, s1,
        {
            6: os.path.join(RES_DIR, "fig2_synergy_and_pan_hsv_map.png"),
            9: os.path.join(RES_DIR, "fig1_cure_regimen_comparison.png"),
            12: os.path.join(RES_DIR, "fig3_rd_timeline_and_cost_breakdown.png"),
        },
        os.path.join(PRES_DIR, "01_scientific_investor_deck.pdf"),
        accent_hex="#1d4ed8",
    )

    # 2. Non-Specialist Presentation (HTML + PDF)
    t2, s2 = parse_slides(os.path.join(PRES_DIR, "02_nonspecialist_public_presentation.md"))
    build_html_deck(
        t2, s2,
        {
            8: ("../results/fig4_nonspecialist_how_cure_works.png", "How the 3-Part CLEAR-HSV Cure Works — Explained Simply"),
            9: ("../results/fig1_cure_regimen_comparison.png", "Simulated 1-Year Results: Daily Pills vs. Complete Drug-Free Cure"),
            11: ("../results/fig3_rd_timeline_and_cost_breakdown.png", "Action Plan Timeline, R&D Budget & Affordable Patient Cost"),
        },
        os.path.join(PRES_DIR, "02_nonspecialist_public_deck.html"),
        theme_accent="#059669",
    )
    build_pdf_deck(
        t2, s2,
        {
            8: os.path.join(RES_DIR, "fig4_nonspecialist_how_cure_works.png"),
            9: os.path.join(RES_DIR, "fig1_cure_regimen_comparison.png"),
            11: os.path.join(RES_DIR, "fig3_rd_timeline_and_cost_breakdown.png"),
        },
        os.path.join(PRES_DIR, "02_nonspecialist_public_deck.pdf"),
        accent_hex="#059669",
    )

    # 3. PDF Articles
    build_article_pdf(
        os.path.join(ART_DIR, "01_scientific_article_pan_hsv_cure.md"),
        [
            os.path.join(RES_DIR, "fig1_cure_regimen_comparison.png"),
            os.path.join(RES_DIR, "fig2_synergy_and_pan_hsv_map.png"),
            os.path.join(RES_DIR, "fig3_rd_timeline_and_cost_breakdown.png"),
        ],
        os.path.join(ART_DIR, "01_scientific_article_pan_hsv_cure.pdf"),
    )
    build_article_pdf(
        os.path.join(ART_DIR, "02_nonspecialist_article_understanding_hsv_cure.md"),
        [
            os.path.join(RES_DIR, "fig4_nonspecialist_how_cure_works.png"),
            os.path.join(RES_DIR, "fig3_rd_timeline_and_cost_breakdown.png"),
        ],
        os.path.join(ART_DIR, "02_nonspecialist_article_understanding_hsv_cure.pdf"),
    )
    print("Successfully built all HTML5 slide decks, PDF slide decks, and PDF articles!")


if __name__ == "__main__":
    main()
