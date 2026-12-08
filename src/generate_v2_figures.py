#!/usr/bin/env python3
"""
Generate visual charts for:
  - fig3_rd_timeline_and_cost_breakdown.png: Action Plan Gantt + R&D Cost Breakdown (Track A vs Track B & COGS)
  - fig4_nonspecialist_how_cure_works.png: Plain-language visual explainer for non-specialists & patients
"""

import json
import os
from PIL import Image, ImageDraw, ImageFont

RESULTS_DIR = "/botworkspace/hsv/results"


def load_font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_fig3(data: dict, out_path: str):
    W, H = 1520, 820
    img = Image.new("RGB", (W, H), (250, 251, 253))
    d = ImageDraw.Draw(img)

    f_title = load_font(23, bold=True)
    f_sub = load_font(14)
    f_hdr = load_font(17, bold=True)
    f_lbl = load_font(13)
    f_lbl_b = load_font(13, bold=True)

    d.text((38, 22), "CLEAR-HSV v2.0 Action Plan, Stage-Gated Timeline & R&D Cost Estimations (2026 USD)", fill=(18, 28, 45), font=f_title)
    d.text((38, 53), "Monte Carlo P50 / P80 Direct Program Budgets (10,000 runs) + Per-Patient Manufacturing COGS Comparison", fill=(82, 95, 115), font=f_sub)

    tb = data["translational_cost_and_timeline_model"]["Track_B_Global_Pan_HSV1_2_Full_BLA_Approval"]
    ta = data["translational_cost_and_timeline_model"]["Track_A_Orphan_HSV1_Keratitis_Trigeminal_Phase2a_PoC"]

    # Panel A: Track B 9.5-Year Stage-Gated Action Plan & Milestone Budget Bars
    d.rounded_rectangle([(35, 88), (1485, 545)], radius=12, fill=(255, 255, 255), outline=(216, 224, 235), width=2)
    d.text((55, 104), "A. Track B Global Pan-HSV-1/2 Cure Roadmap: Preclinical -> Phase 3 BLA Approval (P50 Total: $172.6M | P80: $186.8M)", fill=(30, 58, 138), font=f_hdr)

    # Timeline axis (Years 0 to 10)
    gx0, gx1 = 485, 1135
    gy_hdr = 142
    for yr in range(0, 11):
        xx = gx0 + int((gx1 - gx0) * (yr / 10.0))
        d.line([(xx, gy_hdr + 18), (xx, 520)], fill=(236, 240, 246), width=1)
        d.text((xx - 12, gy_hdr), f"Yr {yr}", fill=(90, 102, 120), font=load_font(12, bold=True))

    d.text((1165, gy_hdr), "P50 Budget (P80)", fill=(30, 58, 138), font=f_lbl_b)
    d.text((1330, gy_hdr), "Go / No-Go Gate", fill=(30, 58, 138), font=f_lbl_b)

    schedule = [
        (0.0, 1.0, (59, 130, 246), "0 off-target; >95% cut"),
        (1.0, 2.0, (37, 99, 235), ">85% GP; >=75% NHP DRG"),
        (1.3, 2.6, (139, 92, 246), "cGMP release & 12m ICH"),
        (2.2, 3.2, (124, 58, 237), "Normal pNF-H -> FDA IND"),
        (3.2, 4.9, (14, 165, 233), ">=90% human qPCR drop"),
        (4.9, 6.9, (16, 185, 129), "12m drug-free efficacy"),
        (6.9, 9.4, (22, 163, 74), ">=95% lesion-free->BLA"),
    ]

    for i, (item, (s0, s1, col, gate)) in enumerate(zip(tb["line_items"], schedule)):
        yy = 175 + i * 50
        bg = (246, 249, 253) if i % 2 == 0 else (255, 255, 255)
        d.rounded_rectangle([(50, yy), (1470, yy + 40)], radius=6, fill=bg)
        d.text((60, yy + 11), item["stage"], fill=(22, 32, 48), font=f_lbl_b)

        bx0 = gx0 + int((gx1 - gx0) * (s0 / 10.0))
        bx1 = gx0 + int((gx1 - gx0) * (s1 / 10.0))
        d.rounded_rectangle([(bx0, yy + 9), (bx1, yy + 31)], radius=6, fill=col)
        dur_txt = f"{item['duration_months']}m"
        d.text((bx0 + 8, yy + 12), dur_txt, fill=(255, 255, 255), font=load_font(11, bold=True))

        p50 = item["mc_p50_musd"]
        p80 = item["mc_p80_musd"]
        d.text((1165, yy + 11), f"${p50:5.1f}M  (${p80:.1f}M)", fill=(20, 30, 45), font=f_lbl_b)
        d.text((1325, yy + 12), gate[:24], fill=(65, 80, 100), font=load_font(11))

    # Bottom Left Box: Track A Fast-Track Orphan HSV-1 Keratitis PoC
    d.rounded_rectangle([(35, 565), (745, 795)], radius=12, fill=(239, 246, 255), outline=(147, 197, 253), width=2)
    d.text((55, 582), "B. Fast-Track Catalytic Path (Track A: Orphan HSV-1 Keratitis)", fill=(29, 78, 216), font=f_hdr)
    lines_a = [
        f"• Total Budget through Human Phase 2a Readout (~4.5 yrs): ${ta['direct_program_p50_musd']}M P50 (${ta['direct_program_p80_musd']}M P80)",
        "• Preclinical + cGMP + GLP Tox to Orphan IND: ~$9.1M (Months 1-30)",
        "• Phase 1/2a Corneal/Trigeminal Trial (N=30 refractory HSK): ~$6.9M",
        "• Advantages: Local low-volume dose, short V1 nerve path to TG, FDA Orphan",
        "  Drug fee waivers + 25% tax credit, de-risks pan-HSV payload in humans early!",
    ]
    for k, ln in enumerate(lines_a):
        d.text((55, 616 + k * 32), ln, fill=(30, 41, 59), font=f_lbl_b if k == 0 else f_lbl)

    # Bottom Right Box: Per-Patient Manufacturing Cost (COGS) & Global Scalability
    d.rounded_rectangle([(775, 565), (1485, 795)], radius=12, fill=(236, 253, 245), outline=(110, 231, 183), width=2)
    d.text((795, 582), "C. Per-Patient Cure Cost (COGS): Systemic AAV vs. CLEAR-HSV v2.0", fill=(6, 95, 70), font=f_hdr)
    lines_c = [
        "• 1st-Gen Systemic High-Dose AAV (10^14 vg):",
        "    Manufacturing COGS: $85,000 - $180,000/dose (Market price: $0.8M - $2.5M)",
        "    Global reach: Cannot scale to 500M+ people; 30-60% pre-existing anti-AAV.",
        "• CLEAR-HSV v2.0 (3x Non-Viral mRNA-LNP + 12wk Oral HPI + Prime-Pull):",
        "    Commercial Scale COGS: $1,150 - $2,450 total per complete cure course!",
        "    (<$500 COGS at global public-health volume; zero viral bioreactor bottleneck)",
    ]
    for k, ln in enumerate(lines_c):
        bold_line = k in (0, 3, 4)
        col_c = (185, 28, 28) if k == 1 else ((6, 95, 70) if k == 4 else (30, 41, 59))
        d.text((795, 614 + k * 28), ln, fill=col_c, font=f_lbl_b if bold_line else f_lbl)

    img.save(out_path)


def draw_fig4_nonspecialist(out_path: str):
    """Plain-English 3-Step visual diagram for non-specialists, patients & families."""
    W, H = 1480, 700
    img = Image.new("RGB", (W, H), (252, 252, 254))
    d = ImageDraw.Draw(img)

    f_title = load_font(25, bold=True)
    f_sub = load_font(15)
    f_box_t = load_font(16, bold=True)
    f_body = load_font(14)
    f_body_b = load_font(14, bold=True)

    d.text((40, 24), "How a Real Cure for Herpes (HSV) Works — Explained Simply", fill=(20, 30, 48), font=f_title)
    d.text((40, 58), "Why daily pills only pause outbreaks, and how a 3-part finite treatment can clear the hidden virus safely", fill=(85, 96, 115), font=f_sub)

    cards = [
        (
            40, 485, (254, 242, 242), (248, 113, 113), (153, 27, 27),
            "The Problem Today: Hidden Blueprints",
            [
                "• After infection, herpes hides inside nerve",
                "  hubs near the spine or cheek (ganglia).",
                "• Inside nerve cells, it stores closed rings",
                "  of viral DNA — like sleeping blueprints.",
                "• Standard pills (valacyclovir) block new",
                "  copies at the skin, NOT the blueprints.",
                "• We CANNOT destroy the nerve cells,",
                "  because our body needs those nerves.",
            ],
        ),
        (
            515, 965, (239, 246, 255), (96, 165, 250), (30, 64, 175),
            "Step 1 & 2: Quiet Shield + Molecular Scissors",
            [
                "• Step 1 (Weeks 1-12): A next-gen nerve-",
                "  penetrating pill puts the virus in deep",
                "  sleep so it cannot spread or wake up.",
                "• Step 2 (Weeks 2-7): Tiny fat droplets",
                "  deliver temporary mRNA 'scissors' right",
                "  to the nerve hub.",
                "• They snip each viral DNA ring in 4-5",
                "  spots; the cell recycles the broken bits,",
                "  and the scissors vanish within 3 days!",
            ],
        ),
        (
            995, 1440, (236, 253, 245), (52, 211, 153), (6, 95, 70),
            "Step 3: Local Skin Guards -> Stop All Pills",
            [
                "• Step 3 (Weeks 9-12): After the scissors",
                "  have completely disappeared, a vaccine",
                "  + gentle skin signal stations permanent",
                "  immune 'guards' (T_RM cells) in the skin.",
                "• If 1% of hidden virus ever tries to wake",
                "  up years later, local guards stop it in",
                "  hours — before any sore or contagion.",
                "• Week 12+: Stop all medicine -> Healthy!",
            ],
        ),
    ]

    for x0, x1, bg, border, hcol, title, bullets in cards:
        d.rounded_rectangle([(x0, 108), (x1, 520)], radius=16, fill=bg, outline=border, width=3)
        d.text((x0 + 22, 130), title, fill=hcol, font=f_box_t)
        d.line([(x0 + 22, 162), (x1 - 22, 162)], fill=border, width=2)
        for i, b in enumerate(bullets):
            is_emph = "CANNOT" in b or "4-5" in b or "Week 12+" in b
            d.text((x0 + 22, 182 + i * 34), b, fill=(28, 37, 52), font=f_body_b if is_emph else f_body)

    # Bottom Truth-Check Banner for Patients
    d.rounded_rectangle([(40, 548), (1440, 672)], radius=14, fill=(255, 251, 235), outline=(245, 158, 11), width=2)
    d.text((62, 564), "Honest Timeline & Warning Against Internet Scams:", fill=(146, 64, 14), font=load_font(16, bold=True))
    d.text((62, 594), "• FALSE 'Cures' to Avoid: Ozone blood therapy, silver, MMS/bleach, herbal 'detoxes', or lysine cannot reach nerve nuclei or erase viral DNA.", fill=(68, 42, 12), font=f_body_b)
    d.text((62, 622), "• REAL Near-Term Relief (~2028-2031): Weekly/monthly pills (GS-5366, GS-1179, IM-250) are in Phase 2 human trials now to stop outbreaks almost 100%.", fill=(20, 83, 45), font=f_body)
    d.text((62, 646), "• REAL Permanent Gene-Editing Cure (~5-9 yrs): Eye herpes CRISPR (BD111) is already in Phase 2a humans; genital/oral cures are in preclinical testing.", fill=(30, 58, 138), font=f_body)

    img.save(out_path)


def main():
    data = json.load(open(os.path.join(RESULTS_DIR, "epistemic_audit_and_cost_model.json")))
    f3 = os.path.join(RESULTS_DIR, "fig3_rd_timeline_and_cost_breakdown.png")
    f4 = os.path.join(RESULTS_DIR, "fig4_nonspecialist_how_cure_works.png")
    draw_fig3(data, f3)
    draw_fig4_nonspecialist(f4)
    print("Generated:", f3, f4)


if __name__ == "__main__":
    main()
