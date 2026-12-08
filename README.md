# HSV Cure Research & Quantitative Systems Biology (`/botworkspace/hsv`)

> **Important Scientific & Medical Disclaimer:** This repository contains computational virology, genomic conservation analysis, biophysical modeling, and preclinical therapeutic architecture research aimed at accelerating a functional and sterilizing cure for Herpes Simplex Virus types 1 and 2 (HSV-1 / HSV-2). None of the experimental regimens modeled here are approved clinical cures yet; patients seeking medical management today should consult a licensed physician regarding approved therapies (e.g., valacyclovir, famciclovir, acyclovir, or FDA-approved pritelivir [`Hovilpri`] for acyclovir-refractory immunocompromised patients).

---

## 1. Overview & Key Findings

Herpes Simplex Virus (HSV-1 and HSV-2) establishes lifelong latency as non-integrated circular dsDNA **episomes (`cccDNA`, ~152–155 kb)** inside the nuclei of post-mitotic peripheral sensory neurons (trigeminal ganglia, dorsal root ganglia) and autonomic ganglia. Unlike HIV or HCV, curing HSV requires **inactivating or eliminating intranuclear viral episomes without killing the irreplaceable host neurons**.

This research repository combines **2024–2026 clinical/preclinical landscape synthesis**, **8-strain pan-HSV comparative genomics**, and **365-day multi-scale stochastic cohort modeling** (`N = 300` patients $\times$ `2,500` ganglionic neurons $\times$ `200` mucosal micro-regions per arm) to identify why single-modality candidates fall short and design a convergent curative architecture (**`CLEAR-HSV`**):

1. **Universal Pan-HSV-1/HSV-2 Five-Cut Episomal Shattering (Real 8-Genome Discovery):**
   - Across 4 complete/reference HSV-1 strains (`17`, `KOS`, `McKrae`, `F`) and 4 HSV-2 strains (`HG52`, `SD90e` low-passage clinical, `G`, `51-SV` uncultured clinical), we identified **15,118 100%-conserved 20-mers** and **331 exact pan-HSV-1/HSV-2 SpCas9 (`NGG`) target sites** (plus **28 compact SaCas9** and **11 staggered-cut Cas12a** pan-HSV sites) inside essential viral genes.
   - Crucially, **48 pan-HSV guides** lie inside the diploid inverted repeats encoding **`RL2` (`ICP0`, 12 guides)** and **`RS1` (`ICP4`, 36 guides)**. Because each circular episome carries two copies of `RL2` ($TR_L/IR_L$) and two copies of `RS1` ($IR_S/TR_S$), a minimal **3-guide universal cocktail** (`RL2` + `RS1` + `UL30` DNA polymerase) inflicts **5 simultaneous double-strand breaks per episome** in both HSV-1 and HSV-2, excising 15–108 kb fragments, preventing error-free NHEJ re-circularization, and driving escape resistance below $2 \times 10^{-6}$.
2. **Epigenetic CpG Super-Island Pre-Silencing (`CRISPRoff` Safety Gate):**
   - Genomic profiling of Immediate-Early promoters reveals that the diploid **`RS1` (`ICP4`) promoter** is an extreme CpG super-island (**76.2% GC**, **16.7–17.2 CpG dinucleotides per 100 bp**, Obs/Exp = **1.15–1.19** in both HSV-1 and HSV-2).
   - Staging DSB-free **`CRISPRoff` (`dCas9-KRAB-DNMT3A/3L`)** silencing *before* transient multi-cut nuclease pulses compacts viral chromatin and slows simultaneous cleavage bursts in high-copy neurons ($>50$ episomes/neuron), cutting high-DSB neuronal stress ($>100$ simultaneous breaks) **13-fold** (`6.05%` $\to$ `0.47%`).
3. **Overcoming the Human Delivery Bottleneck via Redosable Transient Neurotropic Delivery + Ganglia-Penetrant HPI + Mucosal $\text{CD8}^+ \text{T}_{\text{RM}}$ Homogenization:**
   - Single-dose AAV gene editing cannot be redosed (due to anti-AAV neutralizing antibodies and hepatotoxicity) and leaves `2.51` lesions/year if human ganglionic transduction reaches 75% instead of mouse-scale 95%.
   - Combining **3 redosable transient pulses** of retrograde neurotropic mRNA/eVLP editors with a **12-week CNS/ganglia-penetrant Helicase-Primase Inhibitor bridge (`Adibelivir / IM-250` class)** and **Mucosal `Prime-and-Pull` $\text{CD8}^+ \text{T}_{\text{RM}}$ homogenization** achieves **99.08% effective reservoir clearance**, **0.000 clinical lesions/year (`100.0%` 1-year drug-free lesion-free cohort)**, and a **99.84% reduction in transmissible shedding days ($>10^4$ copies)** after all drugs are stopped.

---

## 2. Repository Structure

- [`data/`](file:///botworkspace/hsv/data) — Downloaded NCBI RefSeq & clinical isolate genomes (`FASTA` + `GenBank`):
  - HSV-1: `NC_001806.2` (strain 17), `JQ673480.1` (KOS), `JQ730035.1` (McKrae), `GU734771.1` (F)
  - HSV-2: `NC_001798.2` (HG52), `KF781518.1` (SD90e clinical), `OM370995.1` (G), `PZ135825.1` (51-SV uncultured)
- [`src/pan_hsv_target_scanner.py`](file:///botworkspace/hsv/src/pan_hsv_target_scanner.py) — Comparative genomics pipeline computing IE promoter CpG islands and scanning all 8 strains for 100%-conserved pan-HSV SpCas9, SaCas9, and Cas12a guides.
- [`src/hsv_cure_simulation.py`](file:///botworkspace/hsv/src/hsv_cure_simulation.py) — Coupled 3-scale stochastic biophysical & 365-day clinical cohort simulator (`N = 300` patients/arm across 9 regimens + delivery-immunity sensitivity sweep).
- [`src/generate_figures.py`](file:///botworkspace/hsv/src/generate_figures.py) — Generates publication-grade comparison charts and episomal cleavage maps.
- [`results/pan_hsv_genomic_targets.json`](file:///botworkspace/hsv/results/pan_hsv_genomic_targets.json) — Complete machine-readable catalog of conserved pan-HSV targets and CpG promoter metrics.
- [`results/hsv_cure_simulation_results.json`](file:///botworkspace/hsv/results/hsv_cure_simulation_results.json) — Quantitative simulation outputs across all 9 therapeutic regimens and sensitivity sweeps.
- [`results/fig1_cure_regimen_comparison.png`](file:///botworkspace/hsv/results/fig1_cure_regimen_comparison.png) & [`results/fig2_synergy_and_pan_hsv_map.png`](file:///botworkspace/hsv/results/fig2_synergy_and_pan_hsv_map.png) — Summary visual figures.
- [`docs/CLEAR_HSV_CURE_ARCHITECTURE.md`](file:///botworkspace/hsv/docs/CLEAR_HSV_CURE_ARCHITECTURE.md) — Full scientific report, molecular blueprint, clinical trial landscape (through late 2026), and IND-enabling experimental roadmap.

---

## 3. Reproducing All Analyses

```bash
python3 /botworkspace/hsv/src/pan_hsv_target_scanner.py
python3 /botworkspace/hsv/src/hsv_cure_simulation.py
python3 /botworkspace/hsv/src/generate_figures.py
```
