#!/usr/bin/env python3
"""
Export unified AF <= 0.001 JSON & TSV datasets with exact 4-axis meta-regression
driver attribution (Baseline Intercept, Slope of pLoF, Slope of AlphaMissense,
Slope of Constraint) for all 7 IBD & Epilepsy cohorts, and render the upgraded
4-axis vector PDF driver figure for the LaTeX Technical Report.
"""
import os
import re
import json
import math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

IBD_DIR  = "/Users/bonanza/.gemini/antigravity/scratch/ibd-unified-metaregression"
EPI_DIR  = "/Users/bonanza/.gemini/antigravity/scratch/epi25-unified-metaregression"
ART_DIR  = "/Users/bonanza/.gemini/antigravity/brain/2469b714-7d0e-430c-8918-b79c0c957ef5"
REPO_DIR = "/Users/bonanza/.gemini/antigravity/scratch/bayesian-betabinom-metaregression"

DATA_OUT = f"{REPO_DIR}/public/data"
FIG_OUT  = f"{REPO_DIR}/latex/figures"
os.makedirs(DATA_OUT, exist_ok=True)
os.makedirs(FIG_OUT, exist_ok=True)

PORTAL_EXOME_THR = 2.5e-6

# Curated concise biological annotations for key germline & somatic discoveries
GENE_BIO = {
    "NOD2":      ("Intracellular muramyl dipeptide (MDP) bacterial peptidoglycan sensor activating NF-κB & autophagy.", "Established IBD/CD"),
    "SBNO2":     ("IL-10-inducible transcriptional coregulator restraining pro-inflammatory macrophage NF-κB signaling.", "Established IBD/CD"),
    "TNFRSF6B":  ("Decoy receptor 3 (DcR3) neutralizing FasL, LIGHT & TL1A mucosal apoptotic/inflammatory signaling.", "Established IBD/CD"),
    "CSF2RB":    ("Common β-chain of GM-CSF/IL-3/IL-5 receptors governing mucosal myeloid differentiation & barrier repair.", "Gene-Burden Rescue (SV frameshift hit)"),
    "ATG4C":     ("Autophagy cysteine protease processing LC3 for intracellular bacterial xenophagy.", "Established CD"),
    "RPS6KA1":   ("Ribosomal S6 kinase 1 (RSK1) integrating MAPK/ERK signaling in intestinal epithelium & innate immunity.", "Established IBD/CD"),
    "IL10RA":    ("Alpha subunit of the interleukin-10 receptor; biallelic loss causes severe infantile enterocolitis.", "Established IBD"),
    "CARD9":     ("Myeloid adaptor coupling C-type lectin antifungal/bacterial receptors to NF-κB and IL-22 immunity.", "Established IBD"),
    "MST1R":     ("Macrophage-stimulating protein (MSP) receptor tyrosine kinase (RON) driving mucosal epithelial repair.", "Established IBD"),
    "PLCG1":     ("Phospholipase C-γ1 mediating T-cell receptor, MSP, and mucosal epithelial growth factor signaling.", "Sub-threshold Portal"),
    "RBCK1":     ("HOIL-1 catalytic subunit of the LUBAC linear ubiquitin complex directly downstream of NOD2–RIPK2; deficiency causes monogenic Crohn's-like ileocolitis.", "Novel vs. ibdseq"),
    "EPN2":      ("Epsin-2 clathrin-endocytic adaptor essential for Notch ligand activation and colonic mucus goblet-cell fate.", "Novel vs. ibdseq"),
    "IL10":      ("Master mucosal anti-inflammatory cytokine restraining gut T-cell/macrophage activation (ligand of IL10RA).", "Novel vs. ibdseq"),
    "TRIM4":     ("RING-finger E3 ubiquitin ligase mediating RIG-I K63-polyubiquitination and oxidative-stress NLRP3 inflammasome signaling.", "Novel vs. ibdseq"),
    "TESK2":     ("Dual-specificity cofilin kinase controlling actin cytoskeleton remodeling and intestinal tight-junction barrier repair.", "Novel vs. ibdseq"),
    "KLRD1":     ("CD94 C-type lectin receptor pairing with NKG2A/C on intestinal intraepithelial lymphocytes and NK cells.", "Novel vs. ibdseq"),
    "CCR4":      ("Chemokine receptor directing gut-homing regulatory and Th2/Th17 T-cell trafficking in ulcerative colitis.", "Novel vs. ibdseq"),
    "CXCL17":    ("Mucosal chemokine selectively expressed in gastrointestinal epithelium recruiting homeostatic dendritic cells.", "Novel vs. ibdseq"),
    "RABL2B":    ("Small GTPase controlling intraflagellar transport and apical epithelial cell-projection assembly.", "Novel vs. ibdseq"),
    "CARMIL1":   ("Actin capping-protein regulator governing brush-border microvilli and epithelial cytoskeleton organization.", "Novel vs. ibdseq"),
    "DNMT3A":    ("De novo DNA methyltransferase; negative pLoF/intercept reflects age-related clonal hematopoiesis (CHIP) in older biobank controls.", "Control CHIP (−)"),
    "TET2":      ("Methylcytosine dioxygenase; negative pLoF slope reflects somatic CHIP enrichment in older biobank controls.", "Control CHIP (−)"),
    "ASXL1":     ("Polycomb chromatin regulator; negative pLoF slope reflects somatic CHIP enrichment in older biobank controls.", "Control CHIP (−)"),
    "RUNX1":     ("Hematopoietic transcription factor; negative pLoF slope reflects somatic myeloid CHIP in controls.", "Control CHIP (−)"),
    "TAL1":      ("Erythroid/myeloid bHLH transcription factor; negative pLoF slope reflects somatic hematopoietic bias.", "Control CHIP (−)"),
    "SCN1A":     ("Voltage-gated sodium channel Nav1.1 in GABAergic interneurons; primary cause of Dravet syndrome & GEFS+.", "Established Epi25"),
    "DEPDC5":    ("GATOR1 complex subunit inhibiting mTORC1 signaling; leading cause of non-acquired focal epilepsy (NAFE).", "Established Epi25"),
    "NPRL3":     ("GATOR1 complex subunit partnering with DEPDC5 to suppress neuronal mTORC1 hyperactivation in focal epilepsy.", "Established Epi25"),
    "STX1B":     ("Presynaptic syntaxin-1B SNARE protein controlling synaptic vesicle exocytosis; cause of generalized/febrile epilepsies.", "Established Epi25"),
    "SYNGAP1":   ("Postsynaptic Ras/Rap GTPase-activating protein regulating excitatory AMPA synapse plasticity in DEE.", "Established Epi25"),
    "SLC6A1":    ("GAT-1 presynaptic GABA reuptake transporter in inhibitory interneurons & thalamocortical circuits (0 PTVs in GGE).", "Novel vs. epi25"),
    "SLC2A1":    ("GLUT1 blood-brain barrier glucose transporter; directly actionable via ketogenic diet therapy (0–1 PTVs).", "Novel vs. epi25"),
    "CACNA1A":   ("Cav2.1 P/Q-type presynaptic voltage-gated calcium channel controlling neurotransmitter release (AM slope in DEE, Constraint slope in GGE).", "Novel vs. epi25"),
    "STXBP1":    ("Munc18-1 core SNARE chaperone required for synaptic vesicle docking and fusion; missed split PTV & missense portal masks.", "Novel vs. epi25"),
    "GRIK5":     ("GluK5 high-affinity kainate ionotropic glutamate receptor subunit in thalamocortical and hippocampal synapses.", "Novel vs. epi25"),
    "KCNQ2":     ("Kv7.2 M-current voltage-gated potassium channel regulating neuronal subthreshold excitability and repolarization.", "Novel vs. epi25"),
    "TBL1XR1":   ("NCoR/SMRT nuclear chromatin corepressor associated with West syndrome and Rett-like epileptic encephalopathy.", "Novel vs. epi25"),
    "KCNA2":     ("Kv1.2 Shaker-type delayed-rectifier potassium channel controlling axonal action-potential repolarization.", "Novel vs. epi25"),
    "GABRA1":    ("GABA-A receptor α1 subunit mediating fast inhibitory synaptic chloride currents across DEE, GGE, and EPI.", "Novel vs. epi25"),
    "LGI1":      ("Secreted trans-synaptic ligand bridging presynaptic ADAM23/Kv1 channels and postsynaptic ADAM22/AMPA receptors in lateral-temporal focal epilepsy.", "Novel vs. epi25"),
    "SCN8A":     ("Voltage-gated sodium channel Nav1.6 enriched at axon initial segments; missense gain/loss causes DEE13 and epilepsy.", "Novel vs. epi25"),
    "NCAN":      ("Neurocan brain-specific chondroitin sulfate proteoglycan forming perineuronal nets around fast-spiking inhibitory interneurons.", "Novel vs. epi25"),
    "NPY5R":     ("Neuropeptide Y5 inhibitory G-protein-coupled receptor acting as an endogenous anticonvulsant seizure brake.", "Novel vs. epi25"),
    "KDM4B":     ("Histone H3K9me3/H3K36me3 demethylase regulating neurodevelopmental chromatin accessibility.", "Novel vs. epi25"),
    "RYR2":      ("Ryanodine receptor 2 intracellular Ca2+ release channel expressed in brain & heart; implicated in generalized seizures.", "Novel vs. epi25"),
    "DCLK2":     ("Doublecortin-like kinase 2 regulating neuronal dendritic microtubule dynamics and hippocampal seizure threshold.", "Novel vs. epi25"),
    "ATAD2":     ("AAA+ ATPase bromodomain chromatin remodeling cofactor showing AlphaMissense slope enrichment in NAFE.", "Novel vs. epi25"),
    "PARVA":     ("Alpha-parvin focal adhesion integrin-linked actin-binding adaptor showing baseline enrichment in NAFE.", "Novel vs. epi25"),
    "SP4":       ("Note: Contains 13 frameshift indels clustered inside an 83-bp low-complexity tandem-repeat region (chr7:21430493–21430576); flagged for indel QC review.", "Indel-Cluster QC Flag"),
}


def classify_4axis_driver(row) -> dict:
    """
    Classify each gene's meta-regression association across the exact 4 atomic drivers:
      1. Baseline Intercept  (alpha_g,   log10_BF_intercept)
      2. Slope of pLoF       (beta_LoF,  log10_BF_beta_M1_LoF_only)
      3. Slope of AlphaMissense (beta_AM, log10_BF_beta_M2_AM_only)
      4. Slope of Constraint (beta_con,  log10_BF_beta_M3_Constraint_only)
    """
    b_int = float(row["log10_BF_intercept"])
    b_lof = float(row["log10_BF_beta_M1_LoF_only"])
    b_am  = float(row["log10_BF_beta_M2_AM_only"])
    b_con = float(row["log10_BF_beta_M3_Constraint_only"])

    m4 = float(row["log10_BF_beta_M4_LoF_Constraint"])
    m5 = float(row["log10_BF_beta_M5_AM_LoF"])
    m6 = float(row["log10_BF_beta_M6_AM_Constraint"])
    m7 = float(row["log10_BF_beta_M7_AM_LoF_Constraint"])

    a_map   = float(row["alpha_map"])
    lof_map = float(row["beta_plof_map"])
    am_map  = float(row["beta_am_map"])
    con_map = float(row["beta_con_map"])

    axes = [
        ("Baseline Intercept",     "intercept", b_int, a_map),
        ("Slope of pLoF",          "lof",       b_lof, lof_map),
        ("Slope of AlphaMissense", "am",        b_am,  am_map),
        ("Slope of Constraint",    "con",       b_con, con_map),
    ]
    axes_sorted = sorted(axes, key=lambda x: -x[2])
    primary_label, primary_key, primary_bf, primary_map = axes_sorted[0]

    # Active axes: every single axis with log10(BF) >= 1.0 (10:1 support),
    # PLUS secondary synergy axes where adding that slope lifts a 2-moderator model (M4/M5/M6) by >= +0.50 over the best single slope!
    active_keys = []
    for lbl, k, bv, _ in axes_sorted:
        if bv >= 1.0:
            active_keys.append(k)
    if not active_keys:
        active_keys.append(primary_key)

    # Check genuine multi-slope synergy even if one component alone was 0.5..1.0
    if "am" in active_keys and "lof" not in active_keys and (m5 - max(b_am, b_lof) >= 0.50) and b_lof >= 0.35:
        active_keys.append("lof")
    if "lof" in active_keys and "am" not in active_keys and (m5 - max(b_am, b_lof) >= 0.50) and b_am >= 0.35:
        active_keys.append("am")
    if "am" in active_keys and "con" not in active_keys and (m6 - max(b_am, b_con) >= 0.50) and b_con >= 0.35:
        active_keys.append("con")
    if "con" in active_keys and "am" not in active_keys and (m6 - max(b_am, b_con) >= 0.50) and b_am >= 0.35:
        active_keys.append("am")
    if "lof" in active_keys and "con" not in active_keys and (m4 - max(b_lof, b_con) >= 0.50) and b_con >= 0.35:
        active_keys.append("con")
    if "con" in active_keys and "lof" not in active_keys and (m4 - max(b_lof, b_con) >= 0.50) and b_lof >= 0.35:
        active_keys.append("lof")

    key_to_short = {
        "intercept": "Baseline Intercept",
        "lof": "Slope of pLoF",
        "am": "Slope of AlphaMissense",
        "con": "Slope of Constraint",
    }
    # Preserve strength order
    order_map = {k: i for i, (_, k, _, _) in enumerate(axes_sorted)}
    active_keys = sorted(set(active_keys), key=lambda k: order_map[k])

    if len(active_keys) == 4:
        profile = "All 4 Axes (AM + Con + pLoF + Intercept)"
    else:
        profile = " + ".join(key_to_short[k] for k in active_keys)

    is_multi = len(active_keys) >= 2
    direction = "Risk (+)" if primary_map >= 0 else "Control / Protective (−)"

    best_slope_models = [
        ("M1: pLoF", m1 := b_lof),
        ("M2: AM", b_am),
        ("M3: Con", b_con),
        ("M4: LoF+Con", m4),
        ("M5: AM+LoF", m5),
        ("M6: AM+Con", m6),
        ("M7: AM+LoF+Con", m7),
    ]
    best_m_name, best_m_bf = max(best_slope_models, key=lambda x: x[1])

    return {
        "primary_driver": primary_label,
        "primary_key": primary_key,
        "driver_profile": profile,
        "active_axes": active_keys,
        "is_multi_driver": is_multi,
        "direction": direction,
        "best_slope_model": best_m_name,
        "best_slope_bf": round(best_m_bf, 2),
    }


def main():
    ibd_af1 = pd.read_csv(f"{IBD_DIR}/results/bayesian_betabinom_r005/ibd_bayesian_betabinom_ldpruned_r005_af001.tsv.gz", sep="\t")
    epi_af1 = pd.read_csv(f"{EPI_DIR}/results/bayesian_betabinom_r005/epi25_bayesian_betabinom_ldpruned_r005_af001.tsv.gz", sep="\t")
    ibd_vs  = pd.read_csv(f"{IBD_DIR}/results/bayesian_betabinom_r005/ibd_bayesian_betabinom_vs_freq_r005.tsv", sep="\t")
    epi_vs  = pd.read_csv(f"{EPI_DIR}/results/bayesian_betabinom_r005/epi25_bayesian_betabinom_vs_freq_r005.tsv", sep="\t")
    ibd_vs1 = ibd_vs[ibd_vs["af_tag"] == "af001"].copy()
    epi_vs1 = epi_vs[epi_vs["af_tag"] == "af001"].copy()

    # Load official portal gene-level burden tables
    ibd_portal = pd.read_csv(f"{IBD_DIR}/data/IBD_gene_results.tsv.bgz", sep="\t", compression="gzip")
    ibd_pcols = [c for c in ibd_portal.columns if "P_meta" in c]
    ibd_portal["min_p"] = ibd_portal[ibd_pcols].min(axis=1)
    ibd_pmap_grp = ibd_portal.set_index(["gene_id", "group"])["min_p"].to_dict()
    ibd_pmap_any = ibd_portal.groupby("gene_id")["min_p"].min().to_dict()

    epi_portal = pd.read_csv(f"{EPI_DIR}/data/Epi25_gene_results.tsv.bgz", sep="\t", compression="gzip")
    epi_pcols = [c for c in epi_portal.columns if "pval" in c.lower()]
    epi_portal["min_p"] = epi_portal[epi_pcols].min(axis=1)
    epi_pmap_grp = epi_portal.set_index(["gene_id", "group"])["min_p"].to_dict()
    epi_pmap_any = epi_portal.groupby("gene_id")["min_p"].min().to_dict()

    # Build full 116-row discovery dataset
    discoveries = []
    for ds_name, df_main, pmap_grp, pmap_any, portal_host in [
        ("IBD",   ibd_af1, ibd_pmap_grp, ibd_pmap_any, "ibdseq.broadinstitute.org"),
        ("Epi25", epi_af1, epi_pmap_grp, epi_pmap_any, "epi25.broadinstitute.org"),
    ]:
        hits = df_main[df_main["log10_BF_joint"] >= 2.0].sort_values(["group", "log10_BF_joint"], ascending=[True, False])
        for r in hits.itertuples():
            row_d = r._asdict()
            drv = classify_4axis_driver(row_d)
            p_grp = pmap_grp.get((r.gene_id, r.group), float("nan"))
            p_any = pmap_any.get(r.gene_id, float("nan"))
            p_ref = p_any if np.isfinite(p_any) else p_grp
            missed_portal = (not np.isfinite(p_ref)) or (p_ref >= PORTAL_EXOME_THR)
            if r.gene_name == "CSF2RB":
                portal_badge = "Missed Gene-Burden (SV Hit)"
            elif not missed_portal:
                portal_badge = f"Established ({'ibdseq' if ds_name == 'IBD' else 'epi25'})"
            else:
                portal_badge = f"Novel vs. {'ibdseq' if ds_name == 'IBD' else 'epi25'}"

            bio_note, _ = GENE_BIO.get(r.gene_name, ("Coding susceptibility signal passing log10(BF_joint) >= 2.0 at AF <= 0.001.", portal_badge))
            qc_flag = "Indel-Cluster QC Flag" if r.gene_name == "SP4" else ("Control CHIP (−)" if r.gene_name in {"DNMT3A", "TET2", "ASXL1", "RUNX1", "TAL1"} else "Clean Germline")

            discoveries.append({
                "dataset": ds_name,
                "cohort": str(r.group),
                "gene_id": str(r.gene_id),
                "gene": str(r.gene_name),
                "n_variants": int(r.n_variants),
                "n_plof": int(r.n_pLoF),
                "n_cov_meta": int(r.n_cov_meta),
                "n_betabinom": int(r.n_variants) - int(r.n_cov_meta),
                "bf_joint": round(float(r.log10_BF_joint), 2),
                "bf_intercept": round(float(r.log10_BF_intercept), 2),
                "bf_beta_bma": round(float(r.log10_BF_beta_BMA), 2),
                "bf_lof": round(float(r.log10_BF_beta_M1_LoF_only), 2),
                "bf_am": round(float(r.log10_BF_beta_M2_AM_only), 2),
                "bf_con": round(float(r.log10_BF_beta_M3_Constraint_only), 2),
                "bf_m4": round(float(r.log10_BF_beta_M4_LoF_Constraint), 2),
                "bf_m5": round(float(r.log10_BF_beta_M5_AM_LoF), 2),
                "bf_m6": round(float(r.log10_BF_beta_M6_AM_Constraint), 2),
                "bf_m7": round(float(r.log10_BF_beta_M7_AM_LoF_Constraint), 2),
                "alpha_map": round(float(r.alpha_map), 3),
                "beta_plof_map": round(float(r.beta_plof_map), 3),
                "beta_am_map": round(float(r.beta_am_map), 3),
                "beta_con_map": round(float(r.beta_con_map), 3),
                "portal_host": portal_host,
                "portal_grp_p": None if not np.isfinite(p_grp) else float(f"{p_grp:.3e}"),
                "portal_min_p": None if not np.isfinite(p_any) else float(f"{p_any:.3e}"),
                "missed_portal": bool(missed_portal),
                "portal_badge": portal_badge,
                "qc_flag": qc_flag,
                "bio_note": bio_note,
                **drv,
            })

    discoveries.sort(key=lambda d: (-d["bf_joint"], d["cohort"], d["gene"]))
    with open(f"{DATA_OUT}/discoveries_4axis.json", "w") as f:
        json.dump(discoveries, f, separators=(",", ":"))
    pd.DataFrame(discoveries).to_csv(f"{DATA_OUT}/discoveries_4axis_af001.tsv", sep="\t", index=False)

    # Print exact 4-axis summary counts for the LaTeX Technical Report
    pd.set_option("display.max_columns", 20)
    pd.set_option("display.width", 200)
    df_disc = pd.DataFrame(discoveries)
    print(f"Exported {len(df_disc)} discoveries at AF <= 0.001:")
    print("\n=== BY PRIMARY DRIVER (ALL 116 HITS) ===")
    print(df_disc.groupby(["dataset", "primary_driver"]).size().unstack(fill_value=0).to_string())
    print("\n=== BY PRIMARY DRIVER (POSITIVE GERMLINE RISK ONLY, EXCL. SP4 & CHIP) ===")
    clean_pos = df_disc[(df_disc["direction"] == "Risk (+)") & (df_disc["qc_flag"] == "Clean Germline")]
    print(clean_pos.groupby(["dataset", "primary_driver"]).size().unstack(fill_value=0).to_string())
    print("\n=== BY PRIMARY DRIVER (NOVEL VS PORTAL, CLEAN POSITIVE GERMLINE RISK) ===")
    print(clean_pos[clean_pos["missed_portal"]].groupby(["dataset", "primary_driver"]).size().unstack(fill_value=0).to_string())
    print("\n=== MULTI-AXIS VS SINGLE-AXIS (ALL 116) ===")
    print(df_disc.groupby(["dataset", "is_multi_driver"]).size().unstack(fill_value=0).to_string())

    # 2. Export compact exome scatter clouds for all 7 cohorts (AF <= 0.001)
    clouds = {}
    for ds_name, df_vs, cohorts in [
        ("IBD",   ibd_vs1, ["CD", "UC", "IBD"]),
        ("Epi25", epi_vs1, ["EPI", "DEE", "GGE", "NAFE"]),
    ]:
        for grp in cohorts:
            sub = df_vs[df_vs["group"] == grp].copy()
            sub["xp"] = np.clip(sub["nl10_best4_post"].fillna(sub["nl10_best4_pre"]).fillna(0.0), 0.0, 32.0)
            sub["xp_raw"] = sub["nl10_best4_post"].fillna(sub["nl10_best4_pre"]).fillna(0.0)
            sub["xp_unp"] = sub["nl10_best4_pre"].fillna(sub["xp_raw"])
            is_g = sub["n_variants"] >= 1500
            must = sub[(sub["log10_BF_joint"] >= 2.0) | is_g | (sub["xp"] >= 5.602) | (sub["gene_name"].isin(["TTN", "MUC16", "OBSCN", "SYNE1"]))].copy()
            bg = sub[~sub.index.isin(must.index)].iloc[::18].copy()
            sel = pd.concat([bg, must], ignore_index=True).drop_duplicates("gene_id")

            # Merge M1/M2/M3 for tooltip details on hits
            m_src = ibd_af1 if ds_name == "IBD" else epi_af1
            m_lut = m_src[m_src["group"] == grp].set_index("gene_id")[["log10_BF_beta_M1_LoF_only", "log10_BF_beta_M2_AM_only", "log10_BF_beta_M3_Constraint_only"]].to_dict("index")

            pts = []
            for r in sel.itertuples():
                mi = m_lut.get(r.gene_id, {})
                b_int = round(float(r.log10_BF_intercept), 2)
                b_lof = round(float(mi.get("log10_BF_beta_M1_LoF_only", 0.0)), 2)
                b_am  = round(float(mi.get("log10_BF_beta_M2_AM_only", 0.0)), 2)
                b_con = round(float(mi.get("log10_BF_beta_M3_Constraint_only", 0.0)), 2)
                # [gene, xp_plot, bfj, bfi, bfb, b_lof, b_am, b_con, n_var, is_giant]
                pts.append([
                    str(r.gene_name),
                    round(float(r.xp), 2),
                    round(float(r.log10_BF_joint), 2),
                    b_int,
                    round(float(r.log10_BF_beta_BMA), 2),
                    b_lof,
                    b_am,
                    b_con,
                    int(r.n_variants),
                    1 if int(r.n_variants) >= 1500 else 0,
                ])
            ttn_r = sub[sub["gene_name"] == "TTN"]
            clouds[grp] = {
                "dataset": ds_name,
                "cohort": grp,
                "n_genes": int(len(sub)),
                "orig_sig": int((sub["xp_raw"] >= 5.602).sum()),
                "bf2": int((sub["log10_BF_joint"] >= 2.0).sum()),
                "bf3": int((sub["log10_BF_joint"] >= 3.0).sum()),
                "bf4": int((sub["log10_BF_joint"] >= 4.0).sum()),
                "giants_orig": int((is_g & (sub["xp_raw"] >= 5.602)).sum()),
                "giants_bf": int((is_g & (sub["log10_BF_joint"] >= 2.0)).sum()),
                "ttn_orig": round(float(ttn_r["xp_unp"].iloc[0]), 2) if len(ttn_r) else None,
                "ttn_bf": round(float(ttn_r["log10_BF_joint"].iloc[0]), 2) if len(ttn_r) else None,
                "pts": pts,
            }
    with open(f"{DATA_OUT}/exome_clouds.json", "w") as f:
        json.dump(clouds, f, separators=(",", ":"))

    # 3. Export pathways.json (unified AF <= 0.001 across all 9 slices x 3 thresholds)
    ibd_enr = pd.read_csv(f"{IBD_DIR}/results/bayesian_betabinom_r005/ibd_bf_joint_pathway_enrichment_2_3_4.tsv", sep="\t")
    epi_enr = pd.read_csv(f"{EPI_DIR}/results/bayesian_betabinom_r005/epi25_bf_joint_pathway_enrichment_2_3_4.tsv", sep="\t")
    sum_enr = pd.read_csv(f"{IBD_DIR}/results/bayesian_betabinom_r005/bf_joint_pathway_enrichment_summary_all_diseases.tsv", sep="\t")

    prim_enr = pd.concat([ibd_enr[ibd_enr["af_tag"] == "af001"], epi_enr[epi_enr["af_tag"] == "af001"]], ignore_index=True)
    prim_sum = sum_enr[sum_enr["af_tag"] == "af001"].copy()

    def clean_term(t):
        t = re.sub(r"\s+R-HSA-\d+$", "", str(t))
        t = re.sub(r"\s+WP\d+$", "", t)
        return t

    pw_out = {}
    for coh in ["IBD", "CD", "UC", "ALL_IBD", "EPI", "DEE", "GGE", "NAFE", "ALL_EPI"]:
        pw_out[coh] = {}
        for thr in [2, 3, 4]:
            sr = prim_sum[(prim_sum["cohort"] == coh) & (prim_sum["bf_threshold"] == thr)].iloc[0]
            sub = prim_enr[(prim_enr["cohort"] == coh) & (prim_enr["bf_threshold"].round().astype(int) == thr)]
            def pack_pw(df_s, lim):
                res = []
                for r in df_s.head(lim).itertuples():
                    res.append({
                        "db": str(r.lib_short),
                        "term": clean_term(r.term),
                        "k": int(r.k_overlap),
                        "K": int(r.K_pathway),
                        "fe": round(float(r.fold_enrichment), 1),
                        "fe_vc": round(float(r.fold_enrichment_vc_adj), 1),
                        "p": f"{r.p_fisher:.2e}",
                        "q": float(f"{r.fdr_within_lib:.3g}"),
                        "genes": [g.strip() for g in str(r.overlap_genes).split(";") if g.strip()],
                    })
                return res
            pw_out[coh][str(thr)] = {
                "M": int(sr["M_universe"]),
                "n_genes": int(sr["n_query_genes"]),
                "n_mech_fdr05": int(sr["n_mech_fdr05_lib"]),
                "mech": pack_pw(sub[sub["category"] == "Mechanistic"], 10),
                "clin": pack_pw(sub[sub["category"] == "Clinical_Phenotype"], 8),
            }
    with open(f"{DATA_OUT}/pathways.json", "w") as f:
        json.dump(pw_out, f, separators=(",", ":"))

    # 4. Export calibration.json (cohort calibration + IGLL5 exclusion + 4-axis breakdown)
    cal_df = pd.read_csv(f"{EPI_DIR}/results/bayesian_betabinom_r005/cohort_calibration_summary.tsv", sep="\t")
    cal_af1 = cal_df[cal_df["af_tag"] == "af001"].copy()
    igll5_raw = pd.read_csv(f"{IBD_DIR}/results/bayesian_betabinom_r005/igll5_hypermutation_paralog_excluded.tsv", sep="\t")
    igll5_all = igll5_raw[igll5_raw["source_file"].astype(str).str.endswith("_af001.tsv.gz")].copy()

    cal_rows = []
    for r in cal_af1.itertuples():
        c_meta = clouds[r.group]
        cal_rows.append({
            "dataset": str(r.dataset),
            "cohort": str(r.group),
            "n_variants_total": int(r.n_variants_total),
            "n_cov_meta": int(r.n_cov_meta_variants),
            "lam_meta": round(float(r.lam_meta), 3),
            "phi_c": round(float(r.phi_fallback), 2),
            "rho_c": round(float(r.rho_fallback), 4),
            "tau0": round(float(r.tau0_null_sd), 3),
            "giants_orig": c_meta["giants_orig"],
            "giants_bf": c_meta["giants_bf"],
            "ttn_orig": c_meta["ttn_orig"],
            "ttn_bf": c_meta["ttn_bf"],
            "bf2": c_meta["bf2"],
            "bf3": c_meta["bf3"],
            "bf4": c_meta["bf4"],
        })

    driver_counts = {
        "all": df_disc["primary_driver"].value_counts().to_dict(),
        "clean_risk": clean_pos["primary_driver"].value_counts().to_dict(),
        "total_hits": int(len(df_disc)),
        "clean_risk_hits": int(len(clean_pos)),
        "novel_clean_risk_hits": int(clean_pos["missed_portal"].sum()),
    }
    igll5_rows = []
    for r in igll5_all.itertuples():
        igll5_rows.append({
            "cohort": str(r.group),
            "n_variants": int(r.n_variants),
            "n_cov_meta": int(r.n_cov_meta),
            "bf_intercept": round(float(r.log10_BF_intercept), 2),
            "bf_beta": round(float(r.log10_BF_beta_BMA), 2),
            "bf_joint": round(float(r.log10_BF_joint), 2),
        })

    with open(f"{DATA_OUT}/calibration.json", "w") as f:
        json.dump({"cohorts": cal_rows, "driver_counts": driver_counts, "igll5_audit": igll5_rows}, f, separators=(",", ":"))

    # 5. Render upgraded 4-axis vector PDF figure for the LaTeX Technical Report
    # Shows all 4 atomic Bayes factors (Baseline Intercept, pLoF Slope, AlphaMissense Slope, Constraint Slope)
    # across the curated showcase of missed/novel disease-relevant genes (+ CACNA1A GGE showing Constraint Slope!)
    showcase = [
        ("CSF2RB* (CD)",  "CD",   "CSF2RB",  "Slope of pLoF"),
        ("RBCK1 (CD)",    "CD",   "RBCK1",   "Baseline Intercept"),
        ("EPN2 (UC)",     "UC",   "EPN2",    "Baseline Intercept"),
        ("IL10 (IBD)",    "IBD",  "IL10",    "Baseline Intercept"),
        ("TRIM4 (UC)",    "UC",   "TRIM4",   "AM + pLoF Slopes"),
        ("TESK2 (UC)",    "UC",   "TESK2",   "Slope of pLoF"),
        ("SLC6A1 (GGE)",  "GGE",  "SLC6A1",  "Intercept + AM Slope"),
        ("SLC2A1 (GGE)",  "GGE",  "SLC2A1",  "AM + Con Slopes"),
        ("CACNA1A (DEE)", "DEE",  "CACNA1A", "Slope of AM"),
        ("STXBP1 (DEE)",  "DEE",  "STXBP1",  "AM + pLoF Slopes"),
        ("GRIK5 (GGE)",   "GGE",  "GRIK5",   "Baseline Intercept"),
        ("KCNQ2 (DEE)",   "DEE",  "KCNQ2",   "AM + Con Slopes"),
        ("TBL1XR1 (DEE)", "DEE",  "TBL1XR1", "Slope of AM"),
        ("KCNA2 (EPI)",   "EPI",  "KCNA2",   "AM + Con Slopes"),
        ("GABRA1 (EPI)",  "EPI",  "GABRA1",  "AM + Intercept"),
        ("LGI1 (NAFE)",   "NAFE", "LGI1",    "pLoF + AM Slopes"),
        ("CACNA1A (GGE)", "GGE",  "CACNA1A", "Slope of Constraint"),
        ("SCN8A (EPI)",   "EPI",  "SCN8A",   "AM + Con Slopes"),
        ("NCAN (DEE)",    "DEE",  "NCAN",    "Slope of AM"),
        ("NPY5R (DEE)",   "DEE",  "NPY5R",   "pLoF + Intercept"),
    ]
    disc_lut = {(d["cohort"], d["gene"]): d for d in discoveries}

    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Helvetica"]
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["ps.fonttype"] = 42

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 7.2), gridspec_kw={"width_ratios": [1.02, 1.32]})
    fig.patch.set_facecolor("white")

    # Panel A: Portal -log10(p) vs log10(BF_joint) colored by Primary 4-Axis Driver
    ax1.axvspan(0, 5.602, color="#f8fafc", zorder=0)
    ax1.axhspan(2.0, 10.4, color="#ecfdf5", alpha=0.50, zorder=0)
    ax1.axvline(5.602, color="#dc2626", ls="--", lw=1.2, zorder=2)
    ax1.axhline(2.0, color="#059669", ls="--", lw=1.2, zorder=2)

    drv_col = {
        "intercept": "#0284c7",  # Cyan-blue: Baseline Intercept
        "lof":       "#dc2626",  # Coral-red: Slope of pLoF
        "am":        "#d97706",  # Amber-gold: Slope of AlphaMissense
        "con":       "#7c3aed",  # Violet: Slope of Constraint
    }

    offsets = {
        "SLC6A1 (GGE)":  (-0.20,  0.22, "right"),
        "SLC2A1 (GGE)":  (-0.18,  0.22, "right"),
        "CSF2RB* (CD)":  ( 0.16,  0.16, "left"),
        "CACNA1A (DEE)": ( 0.16,  0.18, "left"),
        "STXBP1 (DEE)":  (-0.18,  0.28, "right"),
        "GRIK5 (GGE)":   (-0.18,  0.26, "right"),
        "KCNQ2 (DEE)":   ( 0.16, -0.06, "left"),
        "TBL1XR1 (DEE)": ( 0.16,  0.34, "left"),
        "KCNA2 (EPI)":   ( 0.16,  0.18, "left"),
        "GABRA1 (EPI)":  (-0.22,  0.22, "right"),
        "LGI1 (NAFE)":   ( 0.16,  0.34, "left"),
        "RBCK1 (CD)":    (-0.20, -0.24, "right"),
        "CACNA1A (GGE)": ( 0.16,  0.38, "left"),
        "SCN8A (EPI)":   ( 0.00, -0.46, "center"),
        "EPN2 (UC)":     ( 0.16,  0.02, "left"),
        "IL10 (IBD)":    ( 0.16, -0.34, "left"),
        "NCAN (DEE)":    (-0.08,  0.68, "right"),
        "TRIM4 (UC)":    ( 0.16, -0.14, "left"),
        "TESK2 (UC)":    ( 0.14, -0.44, "left"),
        "NPY5R (DEE)":   (-0.14,  0.48, "left"),
    }

    for lbl, coh, gname, tag_s in showcase:
        d = disc_lut[(coh, gname)]
        pp = d["portal_min_p"] if d["portal_min_p"] is not None else d["portal_grp_p"]
        if gname == "CACNA1A" and coh == "DEE":
            pp = d["portal_grp_p"]
        elif gname == "KCNQ2":
            pp = d["portal_grp_p"]
        xp = -math.log10(max(pp, 1e-30))
        bfj = d["bf_joint"]
        col = drv_col[d["primary_key"]]
        mk = "s" if d["dataset"] == "IBD" else "o"
        ax1.scatter([xp], [bfj], s=64, color=col, marker=mk, edgecolors="white", linewidths=0.8, zorder=5)
        dx, dy, ha = offsets[lbl]
        ax1.plot([xp, xp + dx * 0.80], [bfj, bfj + dy * 0.80], color="#94a3b8", lw=0.72, zorder=3)
        ax1.text(xp + dx, bfj + dy, lbl, fontsize=7.4, fontweight="bold", color="#1e293b", ha=ha, va="center", zorder=6)

    ax1.text(5.52, 6.2, "Portal cutoff\n($p = 2.5\\times 10^{-6}$)", fontsize=7.5, color="#dc2626", ha="right", va="center")
    ax1.set_xlim(0.15, 6.28)
    ax1.set_ylim(1.22, 10.2)
    ax1.set_xlabel("Official Portal Gene-Burden  $-\\log_{10}(p)$  (ibdseq / epi25)", fontsize=9.8, fontweight="bold", color="#0f172a")
    ax1.set_ylabel("Combined Omnibus  $\\log_{10}(\\mathrm{BF}_{\\mathrm{joint}})$  [Unified AF $\\leq 10^{-3}$]", fontsize=9.8, fontweight="bold", color="#0f172a")
    ax1.set_title("A. Missed Portal Genes Colored by Primary Driver", fontsize=10.5, fontweight="bold", color="#0f172a", pad=10)
    ax1.grid(True, linestyle=":", color="#cbd5e1", alpha=0.8, zorder=1)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    leg1 = [
        Line2D([0], [0], marker="o", color="w", label="Epilepsy (AF ≤ 10⁻³)", markerfacecolor="#475569", markersize=6.8),
        Line2D([0], [0], marker="s", color="w", label="IBD / CD / UC (AF ≤ 10⁻³)", markerfacecolor="#475569", markersize=6.8),
        Patch(facecolor="#0284c7", label="Primary: Baseline Intercept ($\\alpha_g$)"),
        Patch(facecolor="#dc2626", label="Primary: Slope of pLoF ($\\beta_{\\mathrm{LoF}}$)"),
        Patch(facecolor="#d97706", label="Primary: Slope of AlphaMissense ($\\beta_{\\mathrm{AM}}$)"),
        Patch(facecolor="#7c3aed", label="Primary: Slope of Constraint ($\\beta_{\\mathrm{con}}$)"),
    ]
    ax1.legend(handles=leg1, loc="upper left", fontsize=7.3, frameon=True, facecolor="white", framealpha=0.95, edgecolor="#cbd5e1")

    # Panel B: 4-Track Atomic Bayes Factor Heatmap / Dot-Bar Matrix
    y_pos = np.arange(len(showcase))[::-1]
    bh = 0.19
    ax2.axvline(0.0, color="#475569", lw=1.0, zorder=2)
    ax2.axvline(2.0, color="#059669", ls="--", lw=1.0, alpha=0.70, zorder=2)
    ax2.axhline(len(showcase) - 6 - 0.5, color="#94a3b8", ls="-", lw=1.0, zorder=2)

    for yi, (lbl, coh, gname, tag_s) in zip(y_pos, showcase):
        d = disc_lut[(coh, gname)]
        vals = [
            (d["bf_intercept"], "#0284c7",  1.5 * bh, "Baseline Intercept ($\\mathrm{BF}_\\alpha$)"),
            (d["bf_lof"],       "#dc2626",  0.5 * bh, "Slope of pLoF ($M_1$)"),
            (d["bf_am"],        "#d97706", -0.5 * bh, "Slope of AlphaMissense ($M_2$)"),
            (d["bf_con"],       "#7c3aed", -1.5 * bh, "Slope of Constraint ($M_3$)"),
        ]
        for bv, col, dy_b, leg_l in vals:
            ax2.barh(yi + dy_b, bv, height=bh * 0.92, color=col, alpha=0.90, edgecolor="none", zorder=4,
                     label=leg_l if yi == y_pos[0] else "")
        xmax_r = max(d["bf_intercept"], d["bf_lof"], d["bf_am"], d["bf_con"], 0.0)
        ax2.text(xmax_r + 0.14, yi, f"+{d['bf_joint']:.2f}  [{tag_s}]", fontsize=7.2, fontweight="bold", color="#0f172a", va="center")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([r[0] for r in showcase], fontsize=8.0, fontweight="bold", color="#1e293b")
    ax2.set_xlim(-1.15, 11.45)
    ax2.set_xlabel("Exact Atomic $\\log_{10}$ Bayes Factor: Intercept vs. pLoF vs. AlphaMissense vs. Constraint", fontsize=9.4, fontweight="bold", color="#0f172a")
    ax2.set_title("B. Exact 4-Axis Meta-Regression Driver Decomposition (AF $\\leq 10^{-3}$)", fontsize=10.5, fontweight="bold", color="#0f172a", pad=10)
    ax2.grid(True, axis="x", linestyle=":", color="#cbd5e1", alpha=0.8, zorder=1)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.text(11.3, len(showcase) - 6 + 0.15, "IBD / CD / UC", fontsize=8.1, fontweight="bold", color="#0369a1", ha="right")
    ax2.text(11.3, len(showcase) - 6 - 0.85, "Epilepsy Subtypes", fontsize=8.1, fontweight="bold", color="#7c3aed", ha="right")
    ax2.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor="white", framealpha=0.95, edgecolor="#cbd5e1")

    fig.text(0.01, 0.008, "*CSF2RB had a single-variant frameshift hit on ibdseq (p = 9.8e-15) while its gene-burden test failed (p = 8.3e-4). Note CACNA1A switches from AlphaMissense slope in DEE to Constraint slope in GGE.",
             fontsize=7.3, color="#64748b")

    plt.tight_layout(rect=[0, 0.025, 1, 1])
    for out_p in [
        f"{FIG_OUT}/novel_portal_discoveries_4axis_drivers.pdf",
        f"{ART_DIR}/scratch/novel_portal_discoveries_bf_drivers.pdf",
    ]:
        fig.savefig(out_p, dpi=300)
    fig.savefig(f"{ART_DIR}/scratch/novel_portal_discoveries_4axis_preview.png", dpi=220)
    plt.close(fig)
    print("Saved 4-axis vector PDF & JSON datasets cleanly!")


if __name__ == "__main__":
    main()
