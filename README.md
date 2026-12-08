# HSV Cure Research, Epistemic Audit, Action Plan, Cost Model, Articles & Presentations (`/botworkspace/hsv`)

> **Scientific & Medical Disclaimer:** This repository contains computational virology, 8-strain comparative genomics, epistemic falsification, biophysical cohort modeling, bottom-up R&D cost estimations, scientific/public articles, and slide decks aimed at accelerating a safe cure for Herpes Simplex Virus types 1 and 2 (`HSV-1` / `HSV-2`). None of the experimental regimens modeled here are approved clinical cures yet; patients seeking medical care today should consult a licensed physician regarding approved therapies (e.g., valacyclovir, famciclovir, acyclovir, or FDA-approved pritelivir [`Hovilpri`] for acyclovir-refractory immunocompromised adults).

---

## 1. Key Deliverables Index

### A. Articles (Technical Scientific & Plain-Language Non-Specialist)
1. **Scientific Research & Translational Monograph:**
   - Markdown: [`articles/01_scientific_article_pan_hsv_cure.md`](file:///botworkspace/hsv/articles/01_scientific_article_pan_hsv_cure.md)
   - Printable PDF: [`articles/01_scientific_article_pan_hsv_cure.pdf`](file:///botworkspace/hsv/articles/01_scientific_article_pan_hsv_cure.pdf)
2. **Public & Patient Guide for Non-Specialists ("Truth vs. Myth, How a Real Cure Works, Action Plan & Costs"):**
   - Markdown: [`articles/02_nonspecialist_article_understanding_hsv_cure.md`](file:///botworkspace/hsv/articles/02_nonspecialist_article_understanding_hsv_cure.md)
   - Printable PDF: [`articles/02_nonspecialist_article_understanding_hsv_cure.pdf`](file:///botworkspace/hsv/articles/02_nonspecialist_article_understanding_hsv_cure.pdf)

### B. Slide Presentations (Technical/Investor & Non-Specialist/Public)
1. **Technical, Scientific & Biotech Investor Presentation (14 Slides):**
   - Interactive HTML5 Deck: [`presentations/01_scientific_investor_deck.html`](file:///botworkspace/hsv/presentations/01_scientific_investor_deck.html)
   - Printable 16:9 PDF Deck: [`presentations/01_scientific_investor_deck.pdf`](file:///botworkspace/hsv/presentations/01_scientific_investor_deck.pdf)
   - Markdown Slide Script: [`presentations/01_scientific_investor_presentation.md`](file:///botworkspace/hsv/presentations/01_scientific_investor_presentation.md)
2. **Non-Specialist, Patient & Public Presentation (12 Slides):**
   - Interactive HTML5 Deck: [`presentations/02_nonspecialist_public_deck.html`](file:///botworkspace/hsv/presentations/02_nonspecialist_public_deck.html)
   - Printable 16:9 PDF Deck: [`presentations/02_nonspecialist_public_deck.pdf`](file:///botworkspace/hsv/presentations/02_nonspecialist_public_deck.pdf)
   - Markdown Slide Script: [`presentations/02_nonspecialist_public_presentation.md`](file:///botworkspace/hsv/presentations/02_nonspecialist_public_presentation.md)

### C. Computational Pipelines, Data & Results
- [`data/`](file:///botworkspace/hsv/data) — 8 complete/clinical NCBI HSV-1 (`NC_001806.2`, `JQ673480.1`, `JQ730035.1`, `GU734771.1`) and HSV-2 (`NC_001798.2`, `KF781518.1` [`SD90e`], `OM370995.1`, `PZ135825.1` [`51-SV`]) genomes (`1.24 Mb`).
- [`src/pan_hsv_target_scanner.py`](file:///botworkspace/hsv/src/pan_hsv_target_scanner.py) $\to$ [`results/pan_hsv_genomic_targets.json`](file:///botworkspace/hsv/results/pan_hsv_genomic_targets.json) (`331` pan-HSV `SpCas9` sites including `48` diploid dual-cut guides, `28` `SaCas9` sites, `11` `Cas12a` sites).
- [`src/epistemic_audit_and_cost_model.py`](file:///botworkspace/hsv/src/epistemic_audit_and_cost_model.py) $\to$ [`results/epistemic_audit_and_cost_model.json`](file:///botworkspace/hsv/results/epistemic_audit_and_cost_model.json) (`16` immune-orthogonal pan-HSV `CasX` [`Cas12e`] sites, `50-cm` axon falsification stress test, single-biologic `CLEAR-HSV` v2.0 cohort verification, and 10,000-run Monte Carlo R&D cost + COGS model).
- [`src/hsv_cure_simulation.py`](file:///botworkspace/hsv/src/hsv_cure_simulation.py) $\to$ [`results/hsv_cure_simulation_results.json`](file:///botworkspace/hsv/results/hsv_cure_simulation_results.json) (365-day multi-scale stochastic simulation across `N = 300` patients/arm).
- [`src/generate_figures.py`](file:///botworkspace/hsv/src/generate_figures.py), [`src/generate_v2_figures.py`](file:///botworkspace/hsv/src/generate_v2_figures.py), and [`src/build_pdfs_and_html_decks.py`](file:///botworkspace/hsv/src/build_pdfs_and_html_decks.py) — Reproducible figure and document compilers.
- [`docs/CLEAR_HSV_CURE_ARCHITECTURE.md`](file:///botworkspace/hsv/docs/CLEAR_HSV_CURE_ARCHITECTURE.md) — Architectural reference specification.

---

## 2. Reproducing Everything From Scratch

```bash
python3 /botworkspace/hsv/src/pan_hsv_target_scanner.py
python3 /botworkspace/hsv/src/hsv_cure_simulation.py
PYTHONPATH=/botworkspace/hsv/src python3 /botworkspace/hsv/src/epistemic_audit_and_cost_model.py
python3 /botworkspace/hsv/src/generate_figures.py
python3 /botworkspace/hsv/src/generate_v2_figures.py
python3 /botworkspace/hsv/src/build_pdfs_and_html_decks.py
```
