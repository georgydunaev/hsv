#!/usr/bin/env python3
"""
Pan-HSV-1 / HSV-2 Genomic Conservation, Epigenetic CpG Landscape,
and Multi-Cut CRISPR Target Discovery Pipeline.

Analyzes 8 complete/near-complete NCBI genomes:
  HSV-1: NC_001806.2 (strain 17), JQ673480.1 (KOS), JQ730035.1 (McKrae), GU734771.1 (F)
  HSV-2: NC_001798.2 (HG52), KF781518.1 (SD90e clinical), OM370995.1 (G), PZ135825.1 (51-SV uncultured)
"""

import glob
import json
import os
import re
from collections import defaultdict

DATA_DIR = "/botworkspace/hsv/data"
RESULTS_DIR = "/botworkspace/hsv/results"

ESSENTIAL_GENES = {
    "UL30": "DNA polymerase catalytic subunit (lytic replication essential)",
    "UL29": "ICP8 single-stranded DNA-binding protein (replication essential)",
    "UL5":  "Helicase-primase helicase subunit (replication essential)",
    "UL52": "Helicase-primase primase subunit (replication essential)",
    "UL8":  "Helicase-primase accessory subunit (replication essential)",
    "UL19": "VP5 major capsid protein (capsid assembly essential)",
    "UL54": "ICP27 immediate-early mRNA export regulator (IE essential)",
    "UL48": "VP16 tegument transactivator (Phase II reactivation trigger)",
    "UL9":  "Origin-binding helicase (oriL/oriS replication initiation)",
    "RL2":  "ICP0 immediate-early E3 ubiquitin ligase (diploid repeat TRL/IRL)",
    "RS1":  "ICP4 major immediate-early transcriptional activator (diploid repeat IRS/TRS)",
}

IE_GENES = ["RL2", "RS1", "UL54", "US1", "US12"]


def revcomp(seq: str) -> str:
    trans = str.maketrans("ACGTNacgtn", "TGCANtgcan")
    return seq.translate(trans)[::-1]


def load_fasta(path: str) -> tuple[str, str]:
    header = ""
    chunks = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                header = line[1:]
            else:
                chunks.append(line.upper())
    return header, "".join(chunks)


def parse_genbank_cds(gb_path: str) -> list[dict]:
    """Extract CDS and gene annotations with coordinates from NCBI GenBank file."""
    with open(gb_path, "r", encoding="utf-8") as f:
        text = f.read()

    features_Match = re.search(r"\nFEATURES\s+Location/Qualifiers\n(.*?)\nORIGIN\s*\n", text, re.S)
    if not features_Match:
        return []
    feat_block = features_Match.group(1)

    entries = re.split(r"\n     (?=[A-Za-z_]+\s+)", "\n" + feat_block)
    genes = []
    for entry in entries:
        entry = entry.strip()
        if not entry:
            continue
        m = re.match(r"^([A-Za-z_]+)\s+([^\n]+)(.*)", entry, re.S)
        if not m:
            continue
        ftype, loc_first, rest = m.groups()
        if ftype not in ("CDS", "gene"):
            continue
        # Gather multi-line location if any before first '/'
        qual_split = rest.split("\n                     /")
        loc_cont = qual_split[0].replace("\n", "").replace(" ", "")
        loc_str = (loc_first.strip() + loc_cont).strip()

        gene_name = None
        product = None
        for q in qual_split[1:]:
            q_clean = re.sub(r"\s+", " ", q.replace("\n", " ")).strip()
            gm = re.match(r'gene="([^"]+)"', q_clean)
            if gm:
                gene_name = gm.group(1)
            pm = re.match(r'product="([^"]+)"', q_clean)
            if pm:
                product = pm.group(1)

        strand = -1 if "complement(" in loc_str else 1
        coords = [int(x) for x in re.findall(r"\d+", loc_str)]
        if len(coords) >= 2 and gene_name:
            genes.append({
                "type": ftype,
                "gene": gene_name,
                "product": product or "",
                "start": min(coords),  # 1-based inclusive
                "end": max(coords),
                "strand": strand,
                "raw_loc": loc_str,
            })
    return genes


def cpg_stats(seq: str) -> dict:
    n = len(seq)
    if n == 0:
        return {"len": 0, "gc_pct": 0.0, "cpg_count": 0, "cpg_per_100bp": 0.0, "obs_exp": 0.0}
    c = seq.count("C")
    g = seq.count("G")
    cpg = seq.count("CG")
    gc_pct = 100.0 * (c + g) / n
    expected = (c * g) / n if n > 0 else 0.0
    obs_exp = (cpg / expected) if expected > 0 else 0.0
    return {
        "len": n,
        "gc_pct": round(gc_pct, 2),
        "cpg_count": cpg,
        "cpg_per_100bp": round(100.0 * cpg / n, 2),
        "obs_exp": round(obs_exp, 3),
    }


def has_homopolymer(seq: str, max_run: int = 4) -> bool:
    for base in "ACGT":
        if base * (max_run + 1) in seq:
            return True
    if "TTTT" in seq:  # U6 Pol-III termination signal
        return True
    return False


def count_occurrences_both_strands(genome: str, target: str) -> int:
    rc = revcomp(target)
    c1 = genome.count(target)
    c2 = genome.count(rc) if rc != target else 0
    return c1 + c2


def score_spacer(spacer: str) -> float:
    """Heuristic guide quality score (0-100): favors 45-70% GC, balanced seed, no homopolymers."""
    gc = 100.0 * (spacer.count("G") + spacer.count("C")) / len(spacer)
    # Ideal GC ~ 55-60%
    gc_penalty = abs(gc - 57.5) * 1.1
    seed = spacer[-10:]
    seed_gc = 100.0 * (seed.count("G") + seed.count("C")) / len(seed)
    seed_penalty = abs(seed_gc - 55.0) * 0.4
    # Penalize self-complementarity (4-mer palindrome check)
    rc = revcomp(spacer)
    self_comp = sum(1 for i in range(len(spacer) - 4) if spacer[i:i+5] in rc) * 4.0
    # Favor G at position 20 (proximal to NGG PAM) for SpCas9
    prox_bonus = 4.0 if spacer[-1] in ("G", "C") else 0.0
    raw = 100.0 - gc_penalty - seed_penalty - self_comp + prox_bonus
    return round(max(0.0, min(100.0, raw)), 2)


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    # 1. Load all 8 genomes
    hsv1_genomes = {}
    hsv2_genomes = {}
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "*.fasta"))):
        fname = os.path.basename(path)
        hdr, seq = load_fasta(path)
        if fname.startswith("HSV1_"):
            hsv1_genomes[fname] = (hdr, seq)
        elif fname.startswith("HSV2_"):
            hsv2_genomes[fname] = (hdr, seq)

    print(f"Loaded {len(hsv1_genomes)} HSV-1 genomes and {len(hsv2_genomes)} HSV-2 genomes.")

    # 2. Parse GenBank annotations for reference HSV-1 (NC_001806.2) and HSV-2 (NC_001798.2)
    hsv1_feats = parse_genbank_cds(os.path.join(DATA_DIR, "HSV1_NC_001806.2.gb"))
    hsv2_feats = parse_genbank_cds(os.path.join(DATA_DIR, "HSV2_NC_001798.2.gb"))

    hsv1_ref_seq = hsv1_genomes["HSV1_NC_001806.2.fasta"][1]
    hsv2_ref_seq = hsv2_genomes["HSV2_NC_001798.2.fasta"][1]

    # 3. Epigenetic CpG island & GC analysis (whole genome vs IE promoter regions)
    epigenetic_report = {
        "HSV1_whole_genome": cpg_stats(hsv1_ref_seq),
        "HSV2_whole_genome": cpg_stats(hsv2_ref_seq),
        "HSV1_IE_promoters": {},
        "HSV2_IE_promoters": {},
    }

    for label, feats, seq, key in [
        ("HSV-1", hsv1_feats, hsv1_ref_seq, "HSV1_IE_promoters"),
        ("HSV-2", hsv2_feats, hsv2_ref_seq, "HSV2_IE_promoters"),
    ]:
        seen = set()
        for f in feats:
            if f["type"] == "CDS" and f["gene"] in IE_GENES and f["gene"] not in seen:
                seen.add(f["gene"])
                # Promoter window: -600 bp upstream to +400 bp downstream of TSS/ATG
                if f["strand"] == 1:
                    p_start = max(0, f["start"] - 601)
                    p_end = min(len(seq), f["start"] + 399)
                else:
                    p_start = max(0, f["end"] - 400)
                    p_end = min(len(seq), f["end"] + 600)
                subseq = seq[p_start:p_end]
                epigenetic_report[key][f["gene"]] = {
                    "promoter_window": f"{p_start+1}..{p_end}",
                    **cpg_stats(subseq),
                }

    # 4. Scan essential CDS regions in HSV-1 ref for pan-HSV-1/2 conserved CRISPR targets
    cds_hsv1 = [f for f in hsv1_feats if f["type"] == "CDS" and f["gene"] in ESSENTIAL_GENES]

    # Build fast k-mer index or direct substring search across all 8 genomes
    # Note: 8 genomes * 155kb = 1.24 MB total, direct checks or pre-indexed k-mer sets are instant!
    def build_20mer_set(seq: str) -> set[str]:
        s = set()
        rc = revcomp(seq)
        for source in (seq, rc):
            for i in range(len(source) - 20):
                s.add(source[i:i+20])
        return s

    print("Indexing 20-mers across all 8 HSV-1 and HSV-2 strains...")
    hsv1_20mers = [build_20mer_set(seq) for _, seq in hsv1_genomes.values()]
    hsv2_20mers = [build_20mer_set(seq) for _, seq in hsv2_genomes.values()]
    common_hsv1_20 = set.intersection(*hsv1_20mers)
    common_hsv2_20 = set.intersection(*hsv2_20mers)
    pan_hsv_20 = common_hsv1_20 & common_hsv2_20
    print(f"Conserved 20-mers: pan-HSV-1={len(common_hsv1_20)}, pan-HSV-2={len(common_hsv2_20)}, pan-HSV-1+2={len(pan_hsv_20)}")

    pan_spcas9_candidates = []
    pan_cas12a_candidates = []
    pan_sacas9_candidates = []
    diploid_hsv1_spcas9 = []
    diploid_hsv2_spcas9 = []

    seen_spacers = set()

    for cds in cds_hsv1:
        gene = cds["gene"]
        g_start = cds["start"] - 1
        g_end = cds["end"]
        gene_seq_plus = hsv1_ref_seq[g_start:g_end]
        gene_seq_minus = revcomp(gene_seq_plus)

        for strand_label, sseq in [("+", gene_seq_plus), ("-", gene_seq_minus)]:
            # --- SpCas9: 20nt + NGG ---
            for i in range(len(sseq) - 23):
                spacer = sseq[i:i+20]
                pam = sseq[i+20:i+23]
                if not pam.endswith("GG"):
                    continue
                if "N" in spacer or has_homopolymer(spacer, 4):
                    continue
                gc = 100.0 * (spacer.count("G") + spacer.count("C")) / 20.0
                if not (40.0 <= gc <= 75.0):
                    continue

                # Check pan-HSV-1+2 conservation INCLUDING functional NGG PAM in all 8 strains!
                if spacer in pan_hsv_20 and spacer not in seen_spacers:
                    all_ok = True
                    cuts_hsv1 = 0
                    cuts_hsv2 = 0
                    for gname, (_, gseq) in hsv1_genomes.items():
                        m1 = len(re.findall(spacer + "[ACGT]GG", gseq))
                        m2 = len(re.findall(spacer + "[ACGT]GG", revcomp(gseq)))
                        if m1 + m2 == 0:
                            all_ok = False
                            break
                        if gname == "HSV1_NC_001806.2.fasta":
                            cuts_hsv1 = m1 + m2
                    if all_ok:
                        for gname, (_, gseq) in hsv2_genomes.items():
                            m1 = len(re.findall(spacer + "[ACGT]GG", gseq))
                            m2 = len(re.findall(spacer + "[ACGT]GG", revcomp(gseq)))
                            if m1 + m2 == 0:
                                all_ok = False
                                break
                            if gname == "HSV2_NC_001798.2.fasta":
                                cuts_hsv2 = m1 + m2
                    if all_ok:
                        seen_spacers.add(spacer)
                        genomic_pos = (g_start + i + 1) if strand_label == "+" else (g_end - i - 23 + 1)
                        pan_spcas9_candidates.append({
                            "editor": "SpCas9 (NGG)",
                            "gene": gene,
                            "function": ESSENTIAL_GENES[gene],
                            "spacer": spacer,
                            "hsv1_pam": pam,
                            "gc_pct": round(gc, 1),
                            "hsv1_pos": genomic_pos,
                            "strand": strand_label,
                            "cuts_per_episome_hsv1": cuts_hsv1,
                            "cuts_per_episome_hsv2": cuts_hsv2,
                            "score": score_spacer(spacer),
                        })

                # Also track type-specific diploid repeat guides (RL2 / RS1, 2 cuts per episome!)
                if gene in ("RL2", "RS1") and spacer in common_hsv1_20 and (spacer + "_H1") not in seen_spacers:
                    ok1 = True
                    cuts1 = 0
                    for gname, (_, gseq) in hsv1_genomes.items():
                        c = len(re.findall(spacer + "[ACGT]GG", gseq)) + len(re.findall(spacer + "[ACGT]GG", revcomp(gseq)))
                        if c < 2:
                            ok1 = False
                            break
                        if gname == "HSV1_NC_001806.2.fasta":
                            cuts1 = c
                    if ok1:
                        seen_spacers.add(spacer + "_H1")
                        diploid_hsv1_spcas9.append({
                            "gene": gene,
                            "spacer": spacer,
                            "gc_pct": round(gc, 1),
                            "cuts_per_episome": cuts1,
                            "score": score_spacer(spacer),
                        })

            # --- Cas12a (AsCas12a/LbCas12a): TTTV (5' PAM) + 20nt ---
            for i in range(len(sseq) - 24):
                pam = sseq[i:i+4]
                if not (pam.startswith("TTT") and pam[3] in "ACG"):
                    continue
                spacer = sseq[i+4:i+24]
                if "N" in spacer or has_homopolymer(spacer, 4):
                    continue
                gc = 100.0 * (spacer.count("G") + spacer.count("C")) / 20.0
                if not (35.0 <= gc <= 75.0):
                    continue
                if spacer in pan_hsv_20 and (spacer + "_C12") not in seen_spacers:
                    all_ok = True
                    for _, gseq in list(hsv1_genomes.values()) + list(hsv2_genomes.values()):
                        c = len(re.findall("TTT[ACG]" + spacer, gseq)) + len(re.findall("TTT[ACG]" + spacer, revcomp(gseq)))
                        if c == 0:
                            all_ok = False
                            break
                    if all_ok:
                        seen_spacers.add(spacer + "_C12")
                        pan_cas12a_candidates.append({
                            "editor": "Cas12a (TTTV)",
                            "gene": gene,
                            "function": ESSENTIAL_GENES[gene],
                            "spacer": spacer,
                            "hsv1_pam": pam,
                            "gc_pct": round(gc, 1),
                            "score": score_spacer(spacer),
                        })

            # --- SaCas9 (compact 3.16 kb): 21nt + NNGRRT ---
            for i in range(len(sseq) - 27):
                spacer21 = sseq[i:i+21]
                pam6 = sseq[i+21:i+27]
                if not (pam6[2] == "G" and pam6[3] in "AG" and pam6[4] in "AG" and pam6[5] == "T"):
                    continue
                if "N" in spacer21 or has_homopolymer(spacer21, 4):
                    continue
                gc = 100.0 * (spacer21.count("G") + spacer21.count("C")) / 21.0
                if not (40.0 <= gc <= 75.0):
                    continue
                if spacer21[:20] in pan_hsv_20 and (spacer21 + "_SA") not in seen_spacers:
                    all_ok = True
                    for _, gseq in list(hsv1_genomes.values()) + list(hsv2_genomes.values()):
                        c = (
                            len(re.findall(spacer21 + "[ACGT]{2}G[AG]{2}T", gseq))
                            + len(re.findall(spacer21 + "[ACGT]{2}G[AG]{2}T", revcomp(gseq)))
                        )
                        if c == 0:
                            all_ok = False
                            break
                    if all_ok:
                        seen_spacers.add(spacer21 + "_SA")
                        pan_sacas9_candidates.append({
                            "editor": "SaCas9 (NNGRRT)",
                            "gene": gene,
                            "function": ESSENTIAL_GENES[gene],
                            "spacer": spacer21,
                            "hsv1_pam": pam6,
                            "gc_pct": round(gc, 1),
                            "score": score_spacer(spacer21),
                        })

    # Also scan HSV-2 diploid RL2/RS1 for pan-HSV-2 diploid guides
    cds_hsv2 = [f for f in hsv2_feats if f["type"] == "CDS" and f["gene"] in ("RL2", "RS1")]
    for cds in cds_hsv2:
        gene = cds["gene"]
        g_start = cds["start"] - 1
        g_end = cds["end"]
        sseq_plus = hsv2_ref_seq[g_start:g_end]
        for sseq in (sseq_plus, revcomp(sseq_plus)):
            for i in range(len(sseq) - 23):
                spacer = sseq[i:i+20]
                pam = sseq[i+20:i+23]
                if not pam.endswith("GG") or "N" in spacer or has_homopolymer(spacer, 4):
                    continue
                gc = 100.0 * (spacer.count("G") + spacer.count("C")) / 20.0
                if not (45.0 <= gc <= 72.0):
                    continue
                if spacer in common_hsv2_20 and (spacer + "_H2") not in seen_spacers:
                    ok2 = True
                    cuts2 = 0
                    for gname, (_, gseq) in hsv2_genomes.items():
                        c = len(re.findall(spacer + "[ACGT]GG", gseq)) + len(re.findall(spacer + "[ACGT]GG", revcomp(gseq)))
                        if c < 2:
                            ok2 = False
                            break
                        if gname == "HSV2_NC_001798.2.fasta":
                            cuts2 = c
                    if ok2:
                        seen_spacers.add(spacer + "_H2")
                        diploid_hsv2_spcas9.append({
                            "gene": gene,
                            "spacer": spacer,
                            "gc_pct": round(gc, 1),
                            "cuts_per_episome": cuts2,
                            "score": score_spacer(spacer),
                        })

    pan_spcas9_candidates.sort(key=lambda x: (-x["cuts_per_episome_hsv1"] - x["cuts_per_episome_hsv2"], -x["score"]))
    pan_cas12a_candidates.sort(key=lambda x: -x["score"])
    pan_sacas9_candidates.sort(key=lambda x: -x["score"])
    diploid_hsv1_spcas9.sort(key=lambda x: -x["score"])
    diploid_hsv2_spcas9.sort(key=lambda x: -x["score"])

    gene_counts_sp = defaultdict(int)
    by_gene_sp = defaultdict(list)
    for c in pan_spcas9_candidates:
        gene_counts_sp[c["gene"]] += 1
        if len(by_gene_sp[c["gene"]]) < 5:
            by_gene_sp[c["gene"]].append(c)

    summary = {
        "genomes_analyzed": {
            "HSV1": list(hsv1_genomes.keys()),
            "HSV2": list(hsv2_genomes.keys()),
        },
        "conserved_20mer_counts": {
            "pan_HSV1_4strains": len(common_hsv1_20),
            "pan_HSV2_4strains": len(common_hsv2_20),
            "pan_HSV1_and_HSV2_8strains": len(pan_hsv_20),
        },
        "epigenetic_cpg_landscape": epigenetic_report,
        "pan_hsv_target_counts": {
            "SpCas9_NGG_8strains": len(pan_spcas9_candidates),
            "SpCas9_by_gene": dict(gene_counts_sp),
            "SaCas9_NNGRRT_8strains": len(pan_sacas9_candidates),
            "Cas12a_TTTV_8strains": len(pan_cas12a_candidates),
            "HSV1_diploid_repeat_SpCas9": len(diploid_hsv1_spcas9),
            "HSV2_diploid_repeat_SpCas9": len(diploid_hsv2_spcas9),
        },
        "top_pan_spcas9_by_gene": dict(by_gene_sp),
        "top_pan_spcas9": pan_spcas9_candidates[:25],
        "top_pan_sacas9": pan_sacas9_candidates[:15],
        "top_pan_cas12a": pan_cas12a_candidates[:15],
        "top_diploid_hsv1_spcas9": diploid_hsv1_spcas9[:10],
        "top_diploid_hsv2_spcas9": diploid_hsv2_spcas9[:10],
    }

    out_path = os.path.join(RESULTS_DIR, "pan_hsv_genomic_targets.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n=== EPIGENETIC CpG LANDSCAPE ===")
    print("HSV-1 whole genome:", epigenetic_report["HSV1_whole_genome"])
    print("HSV-2 whole genome:", epigenetic_report["HSV2_whole_genome"])
    print("HSV-1 IE promoters:", json.dumps(epigenetic_report["HSV1_IE_promoters"], indent=2))
    print("HSV-2 IE promoters:", json.dumps(epigenetic_report["HSV2_IE_promoters"], indent=2))

    print("\n=== PAN-HSV-1/2 CONSERVED TARGET COUNTS (100% IDENTITY ACROSS ALL 8 STRAINS) ===")
    print(json.dumps(summary["pan_hsv_target_counts"], indent=2))

    print("\n=== TOP 12 PAN-HSV-1/2 SpCas9 CANDIDATES ===")
    for c in pan_spcas9_candidates[:12]:
        print(f"  [{c['gene']:4s}] {c['spacer']} ({c['hsv1_pam']}) GC={c['gc_pct']}% "
              f"cuts(H1/H2)={c['cuts_per_episome_hsv1']}/{c['cuts_per_episome_hsv2']} score={c['score']}")

    print("\n=== TOP 6 PAN-HSV-1/2 SaCas9 (COMPACT) CANDIDATES ===")
    for c in pan_sacas9_candidates[:6]:
        print(f"  [{c['gene']:4s}] {c['spacer']} ({c['hsv1_pam']}) GC={c['gc_pct']}% score={c['score']}")

    print("\n=== TOP 6 PAN-HSV-1/2 Cas12a CANDIDATES ===")
    for c in pan_cas12a_candidates[:6]:
        print(f"  [{c['gene']:4s}] ({c['hsv1_pam']}) {c['spacer']} GC={c['gc_pct']}% score={c['score']}")


if __name__ == "__main__":
    main()
