#!/usr/bin/env python3
"""
Generate high-resolution scientific PNG charts summarizing:
  1. Multi-scale 9-arm HSV cure & treatment comparison (fig1_cure_regimen_comparison.png)
  2. Delivery-Immunity synergy & 5-Cut Pan-HSV Episome Cleavage Map (fig2_synergy_and_pan_hsv_map.png)
"""

import json
import math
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


def draw_fig1(sim_data: dict, out_path: str):
    W, H = 1500, 860
    img = Image.new("RGB", (W, H), (250, 251, 253))
    d = ImageDraw.Draw(img)

    f_title = load_font(24, bold=True)
    f_sub = load_font(15, bold=False)
    f_hdr = load_font(16, bold=True)
    f_lbl = load_font(14, bold=False)
    f_lbl_b = load_font(14, bold=True)
    f_val = load_font(13, bold=True)

    d.text((40, 24), "Multi-Scale Quantitative Comparison of HSV-1/HSV-2 Therapeutic & Curative Regimens", fill=(18, 28, 45), font=f_title)
    d.text((40, 56), "365-Day Simulated Cohort (N = 300 patients x 2,500 ganglionic neurons x 200 mucosal micro-regions per arm; post-treatment drug-free vs ongoing drug)", fill=(80, 92, 112), font=f_sub)

    arms = sim_data["regimen_comparisons"]
    short_names = [
        "1. Untreated Chronic Baseline",
        "2. Valacyclovir 500mg QD [Ongoing]",
        "3. CNS-Penetrant HPI (IM-250/GS-5366) [Ongoing]",
        "4. Systemic IM Vaccine (GSK/mRNA-1608-like)",
        "5. Mucosal Prime-and-Pull CD8+ T_RM Vaccine",
        "6. 1x AAV Single-Cut Editor (75% Delivery)",
        "7. 1x AAV Multi-Cut Meganuclease (75% Deliv.)",
        "8. 3x Transient mRNA/eVLP 4-Cut Alone",
        "9. CLEAR-HSV Tri-Modal Cure [DRUG-FREE]",
    ]

    # Columns: Left labels (x: 40..440), Panel A Reservoir Clearance (460..780), Panel B Transmissible Shedding (810..1120), Panel C Lesions/yr (1150..1460)
    top_y = 130
    row_h = 72

    # Panel headers
    panels = [
        (460, 770, "A. Effective Reservoir Cleared (%)", (37, 99, 235)),
        (810, 1120, "B. Transmissible Days (>10^4, %)", (217, 119, 6)),
        (1160, 1460, "C. Clinical Lesions / Year", (220, 38, 38)),
    ]
    for x0, x1, title, col in panels:
        d.text((x0, 95), title, fill=col, font=f_hdr)
        d.line([(x0, 120), (x1, 120)], fill=(205, 213, 224), width=2)

    max_trans = max(a["mean_transmissible_days_pct_gt_1e4"] for a in arms) or 1.0
    max_les = max(a["mean_annual_lesions"] for a in arms) or 1.0

    for idx, (arm, sname) in enumerate(zip(arms, short_names)):
        y = top_y + idx * row_h
        is_clear = idx == 8
        bg = (232, 247, 238) if is_clear else ((243, 246, 250) if idx % 2 == 1 else (255, 255, 255))
        border = (22, 163, 74) if is_clear else (226, 232, 240)
        d.rounded_rectangle([(30, y), (1470, y + 58)], radius=8, fill=bg, outline=border, width=2 if is_clear else 1)

        font_row = f_lbl_b if is_clear else f_lbl
        txt_col = (15, 85, 42) if is_clear else (25, 35, 50)
        d.text((44, y + 11), sname, fill=txt_col, font=font_row)
        tag = "DRUG-FREE POST-TX" if arm["drug_free_post_treatment"] else "CONTINUOUS DOSING"
        tag_col = (22, 128, 60) if arm["drug_free_post_treatment"] else (147, 51, 234)
        d.text((44, y + 33), tag, fill=tag_col, font=load_font(11, bold=True))

        # Panel A bar (0..100%)
        val_a = arm["mean_effective_reservoir_clearance_pct"]
        x0, x1 = 460, 710
        d.rectangle([(x0, y + 18), (x1, y + 40)], fill=(228, 234, 243))
        bw = int((x1 - x0) * (val_a / 100.0))
        if bw > 0:
            col_a = (22, 163, 74) if is_clear else (37, 99, 235)
            d.rectangle([(x0, y + 18), (x0 + bw, y + 40)], fill=col_a)
        d.text((x1 + 8, y + 20), f"{val_a:.1f}%", fill=(20, 30, 45), font=f_val)

        # Panel B bar (0..max_trans)
        val_b = arm["mean_transmissible_days_pct_gt_1e4"]
        x0, x1 = 810, 1055
        d.rectangle([(x0, y + 18), (x1, y + 40)], fill=(243, 236, 224))
        bw = int((x1 - x0) * min(1.0, val_b / max_trans))
        if bw > 0:
            d.rectangle([(x0, y + 18), (x0 + max(2, bw), y + 40)], fill=(217, 119, 6))
        d.text((x1 + 8, y + 20), f"{val_b:.2f}%", fill=(20, 30, 45), font=f_val)

        # Panel C bar (0..max_les)
        val_c = arm["mean_annual_lesions"]
        x0, x1 = 1160, 1395
        d.rectangle([(x0, y + 18), (x1, y + 40)], fill=(245, 228, 228))
        bw = int((x1 - x0) * min(1.0, val_c / max_les))
        if bw > 0:
            d.rectangle([(x0, y + 18), (x0 + max(2, bw), y + 40)], fill=(220, 38, 38))
        d.text((x1 + 8, y + 20), f"{val_c:.2f}/yr", fill=(20, 30, 45), font=f_val)

    d.text(
        (40, H - 48),
        "Note: Arm 6 (Single-Cut AAV) generates 13.3% NHEJ in-frame escape resistance; Arm 8 (un-staged 4-Cut) induces >100 simultaneous DSBs in 6.05% of neurons.",
        fill=(90, 100, 115),
        font=load_font(13),
    )
    d.text(
        (40, H - 26),
        "Arm 9 (CLEAR-HSV) stages CRISPRoff epigenetic silencing prior to 3x multi-cut mRNA/eVLP + IM-250 bridge + T_RM pull: 0.000 lesions/yr, 99.1% reservoir silenced/cleared, <0.5% DSB stress.",
        fill=(15, 105, 48),
        font=load_font(13, bold=True),
    )

    img.save(out_path)


def draw_fig2(sim_data: dict, gen_data: dict, out_path: str):
    W, H = 1500, 720
    img = Image.new("RGB", (W, H), (250, 251, 253))
    d = ImageDraw.Draw(img)

    f_title = load_font(22, bold=True)
    f_hdr = load_font(17, bold=True)
    f_lbl = load_font(13, bold=False)
    f_lbl_b = load_font(13, bold=True)

    d.text((40, 22), "Pan-HSV-1/HSV-2 Five-Cut Episomal Architecture & Delivery-Immunity Synergy", fill=(18, 28, 45), font=f_title)

    # LEFT PANEL: Circular HSV Episome (~153 kb) & 3-Guide / 5-Cut Pan-HSV Cleavage + CRISPRoff Map
    d.rounded_rectangle([(35, 70), (735, 685)], radius=12, fill=(255, 255, 255), outline=(215, 223, 235), width=2)
    d.text((55, 88), "A. Universal Pan-HSV-1/2 Episome Target Map (8-Strain Conserved)", fill=(30, 58, 138), font=f_hdr)
    d.text((55, 114), "3 universal SpCas9 gRNAs inflict 5 simultaneous DSBs across HSV-1 & HSV-2:", fill=(85, 96, 112), font=f_lbl)

    cx, cy, r = 385, 375, 165
    # Draw circular episome segments (angles in degrees)
    # TRL (0..22), UL (22..272), IRL (272..294), IRS (294..310), US (310..344), TRS (344..360)
    segs = [
        (0, 24, (147, 197, 253), "TR_L"),
        (24, 270, (191, 219, 254), "U_L (~108 kb)"),
        (270, 294, (147, 197, 253), "IR_L"),
        (294, 312, (253, 224, 71), "IR_S"),
        (312, 342, (254, 240, 138), "U_S (~13 kb)"),
        (342, 360, (253, 224, 71), "TR_S"),
    ]
    bbox = [cx - r, cy - r, cx + r, cy + r]
    for a0, a1, col, _ in segs:
        d.arc(bbox, start=a0 - 90, end=a1 - 90, fill=col, width=28)

    d.text((cx - 88, cy - 26), "Latent HSV-1 / HSV-2", fill=(30, 41, 59), font=load_font(16, bold=True))
    d.text((cx - 82, cy - 2), "Nuclear cccDNA Episome", fill=(71, 85, 105), font=f_lbl)
    d.text((cx - 76, cy + 20), "68.3-70.4% GC | ~153 kb", fill=(100, 116, 139), font=load_font(12))

    # Mark the 5 cleavage sites!
    cut_sites = [
        (12, "Cut 1: RL2 (ICP0) [TR_L]", "TCATGCACGGGATGCAGAAG", (220, 38, 38), (470, 155)),
        (152, "Cut 3: UL30 (DNA Pol)", "104 pan-HSV sites", (220, 38, 38), (445, 575)),
        (282, "Cut 2: RL2 (ICP0) [IR_L]", "Diploid exact match", (220, 38, 38), (52, 375)),
        (303, "Cut 4: RS1 (ICP4) [IR_S]", "AGCAGTACGCCCTGATCACG", (185, 28, 28), (52, 250)),
        (351, "Cut 5: RS1 (ICP4) [TR_S]", "+ CpG Lock (17.2 CpG/100bp)", (185, 28, 28), (115, 155)),
    ]
    for deg, title_c, seq_c, col, (lx, ly) in cut_sites:
        rad = math.radians(deg - 90)
        px = cx + int(r * math.cos(rad))
        py = cy + int(r * math.sin(rad))
        ix = cx + int((r - 22) * math.cos(rad))
        iy = cy + int((r - 22) * math.sin(rad))
        ox = cx + int((r + 22) * math.cos(rad))
        oy = cy + int((r + 22) * math.sin(rad))
        d.line([(ix, iy), (ox, oy)], fill=col, width=5)
        d.ellipse([(px - 6, py - 6), (px + 6, py + 6)], fill=col, outline=(255, 255, 255))
        d.line([(ox, oy), (lx + 60, ly + 14)], fill=(180, 190, 205), width=1)
        d.text((lx, ly), title_c, fill=col, font=f_lbl_b)
        d.text((lx, ly + 17), seq_c, fill=(55, 65, 81), font=load_font(11))

    d.text((55, 632), "Result: Episome shatters into 5 linear pieces (15-108 kb) -> MRE11/EXO1 degradation.", fill=(22, 101, 52), font=f_lbl_b)
    d.text((55, 654), "RS1/ICP4 promoter CpG super-island (76.2% GC) enables DSB-free CRISPRoff pre-silencing.", fill=(30, 58, 138), font=f_lbl)

    # RIGHT PANEL: Sensitivity Sweep (1-Year Lesion-Free Patients vs Per-Pulse Ganglionic Delivery)
    d.rounded_rectangle([(765, 70), (1465, 685)], radius=12, fill=(255, 255, 255), outline=(215, 223, 235), width=2)
    d.text((785, 88), "B. Synergy of Gene Editing + Mucosal T_RM Homogenization", fill=(30, 58, 138), font=f_hdr)
    d.text((785, 114), "1-Yr Drug-Free Lesion-Free Cohort (%) vs. Per-Pulse Neuronal Delivery Efficiency", fill=(85, 96, 112), font=f_lbl)

    gx0, gy0, gx1, gy1 = 855, 180, 1415, 560
    d.line([(gx0, gy1), (gx1, gy1)], fill=(100, 116, 139), width=2)
    d.line([(gx0, gy0), (gx0, gy1)], fill=(100, 116, 139), width=2)

    for pct in [0, 20, 40, 60, 80, 100]:
        yy = gy1 - int((gy1 - gy0) * (pct / 100.0))
        d.line([(gx0, yy), (gx1, yy)], fill=(235, 240, 246), width=1)
        d.text((gx0 - 45, yy - 8), f"{pct}%", fill=(71, 85, 105), font=f_lbl)

    sweep = sim_data["delivery_threshold_sensitivity_sweep"]
    nat_pts = [s for s in sweep if s["immune_context"] == "Natural Patchy Immunity"]
    trm_pts = [s for s in sweep if s["immune_context"] == "With Mucosal Prime-and-Pull T_RM"]

    delivs = [0.40, 0.55, 0.65, 0.75, 0.85]
    for dv in delivs:
        xx = gx0 + int((gx1 - gx0) * ((dv - 0.35) / 0.55))
        d.line([(xx, gy1), (xx, gy1 + 6)], fill=(100, 116, 139), width=2)
        d.text((xx - 18, gy1 + 12), f"{int(dv*100)}%", fill=(71, 85, 105), font=f_lbl_b)

    d.text((1030, gy1 + 42), "Per-Pulse Human Ganglionic Delivery Efficiency", fill=(30, 41, 59), font=f_lbl_b)

    def plot_curve(pts, color, label, ly):
        coords = []
        for p in pts:
            dv = p["per_pulse_delivery"]
            val = p["patients_zero_lesions_1yr_pct"]
            xx = gx0 + int((gx1 - gx0) * ((dv - 0.35) / 0.55))
            yy = gy1 - int((gy1 - gy0) * (val / 100.0))
            coords.append((xx, yy, val))
        for i in range(len(coords) - 1):
            d.line([(coords[i][0], coords[i][1]), (coords[i+1][0], coords[i+1][1])], fill=color, width=4)
        for xx, yy, val in coords:
            d.ellipse([(xx - 6, yy - 6), (xx + 6, yy + 6)], fill=color, outline=(255, 255, 255), width=2)
            d.text((xx - 16, yy - 24), f"{val:.0f}%", fill=color, font=f_lbl_b)
        d.rectangle([(875, ly), (905, ly + 12)], fill=color)
        d.text((915, ly - 3), label, fill=color, font=f_lbl_b)

    plot_curve(trm_pts, (22, 163, 74), "3x Gene/Epigenetic Edit + Mucosal Prime-Pull T_RM + HPI Bridge", 630)
    plot_curve(nat_pts, (37, 99, 235), "3x Gene/Epigenetic Edit + HPI Bridge (Natural Patchy Immunity)", 654)

    img.save(out_path)


def main():
    sim_data = json.load(open(os.path.join(RESULTS_DIR, "hsv_cure_simulation_results.json")))
    gen_data = json.load(open(os.path.join(RESULTS_DIR, "pan_hsv_genomic_targets.json")))

    f1 = os.path.join(RESULTS_DIR, "fig1_cure_regimen_comparison.png")
    f2 = os.path.join(RESULTS_DIR, "fig2_synergy_and_pan_hsv_map.png")
    draw_fig1(sim_data, f1)
    draw_fig2(sim_data, gen_data, f2)
    print("Generated:", f1, f2)


if __name__ == "__main__":
    main()
