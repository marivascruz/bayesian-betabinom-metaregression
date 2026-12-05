#!/usr/bin/env python3
"""
Generate publication-grade vector figures for the Nature Genetics-style
Bayesian Beta-Binomial Meta-Regression (BBMR) manuscript:
  - fig1_two_equation_architecture.pdf/.png
  - fig3_four_axis_driver_landscape.pdf/.png
Also stages existing verified figures into manuscript/figures/:
  - fig2_exome_calibration_7cohorts.png
  - fig4_novel_portal_discoveries_4axis.pdf
  - fig5_pathway_enrichment_convergence.png
"""

import json
import shutil
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path("/Users/bonanza/.gemini/antigravity/scratch/bayesian-betabinom-metaregression")
DATA_DIR = ROOT / "public" / "data"
FIG_OUT = ROOT / "manuscript" / "figures"
FIG_OUT.mkdir(parents=True, exist_ok=True)

# Clean Nature-style typography with full Unicode + mathtext coverage
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "mathtext.fontset": "dejavusans",
    "font.size": 8.4,
    "axes.titlesize": 9.4,
    "axes.labelsize": 8.4,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 7.4,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#475569",
    "axes.linewidth": 0.8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

# Shared publication palette
NAVY = "#0F2942"
COL_INT = "#0284C7"   # Baseline Intercept
COL_LOF = "#DC2626"   # Slope of pLoF
COL_AM = "#D97706"    # Slope of AlphaMissense
COL_CON = "#7C3AED"   # Slope of Constraint
COL_GRN = "#047857"   # Calibrated / clean
COL_SLATE = "#475569"


def load_data():
    with open(DATA_DIR / "calibration.json") as f:
        cal = json.load(f)
    with open(DATA_DIR / "discoveries_4axis.json") as f:
        disc = json.load(f)
    return cal, disc


def make_fig1(cal):
    fig = plt.figure(figsize=(11.6, 5.9), dpi=300)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.08, 1.05], width_ratios=[1.06, 1.0],
                          hspace=0.44, wspace=0.28, left=0.055, right=0.985, top=0.94, bottom=0.14)

    # ------------------------------------------------------------------
    # Panel a (top spanning): Two-Equation Architecture & Workflow
    # ------------------------------------------------------------------
    ax = fig.add_subplot(gs[0, :])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 34)
    ax.axis("off")

    ax.text(0.0, 33.2, "a", fontsize=12, fontweight="bold", color=NAVY, va="top")
    ax.text(2.3, 33.2, "Two-Equation Covariate-Informed Bayesian Beta-Binomial Meta-Regression (BBMR) Architecture",
            fontsize=10.0, fontweight="bold", color=NAVY, va="top")

    def draw_box(x, y, w, h, title, body, fc="#F8FAFC", ec=NAVY, title_col=NAVY, lw=1.2, body_dy=-1.4):
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.0",
                             facecolor=fc, edgecolor=ec, linewidth=lw)
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 1.25, title, ha="center", va="top",
                fontsize=8.0, fontweight="bold", color=title_col)
        ax.text(x + w / 2, y + h / 2 + body_dy, body, ha="center", va="center",
                fontsize=7.0, color="#1E293B", linespacing=1.34)

    def draw_arrow(x1, y1, x2, y2, color=NAVY):
        arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>,head_length=5,head_width=3",
                              color=color, linewidth=1.35, mutation_scale=1.0)
        ax.add_patch(arr)

    # Box 1: QC & LD Pruning
    draw_box(0.5, 3.6, 20.4, 24.8,
             "1. Unified Germline QC",
             "7 IBD & Epi25 cohorts\n"
             "AF ≤ 10⁻³ protein-altering\n"
             "(pLoF, missense, inframe)\n"
             "• Ephemeral greedy LD\n"
             "  pruning |r| ≤ 0.05 (0 B)\n"
             "• IGLL5 somatic/paralog\n"
             "  locus excluded & audited",
             fc="#F1F5F9", ec="#334155", title_col=NAVY)

    # Box 2a (top): Eq 1 Gaussian
    draw_box(25.2, 17.2, 24.4, 11.2,
             r"2a. Eq. 1: Covariate-Adjusted ($\mathcal{I}_{\mathrm{meta}}$)",
             "Converged age/sex/PC meta-analysis\n"
             r"$\hat{\beta}_i - \mu_0 \sim \mathcal{N}(\theta_i,\; \lambda_{\mathrm{meta}}\hat{v}_i)$" + "\n"
             "Robust MAD² floor & IVW centering",
             fc="#EFF6FF", ec=COL_INT, title_col="#0369A1", body_dy=-1.75)

    # Box 2b (bottom): Eq 2 Beta-Binomial
    draw_box(25.2, 3.6, 24.4, 11.4,
             r"2b. Eq. 2: Ultra-Rare Counts ($\mathcal{I}_{\mathrm{count}}$)",
             r"Pseudocount-free $\mathrm{BetaBinom}(m_i, \mu_i, \phi_c)$" + "\n"
             r"$m_i = 1 \rightarrow$ exact Bernoulli (zero Firth drift)" + "\n"
             r"Discrete $(\mathrm{AN}_1, \mathrm{AN}_0)$ ridge strata ($\kappa = 25$)",
             fc="#ECFDF5", ec=COL_GRN, title_col=COL_GRN, body_dy=-1.75)

    # Box 3: Shared 4-Axis Predictor + Laplace BMA
    draw_box(53.4, 3.6, 22.8, 24.8,
             "3. Shared 4-Axis Predictor",
             r"$\theta_i = \alpha_g + \beta_{\mathrm{LoF}}\mathbb{I}(\mathrm{pLoF}_i)$" + "\n"
             r"$+\,\beta_{\mathrm{AM}}x_{\mathrm{AM},i} + \beta_{\mathrm{con}}x_{\mathrm{con},i}$" + "\n\n"
             "Exact Laplace marginal likelihoods\n"
             r"7 nested subsets ($M_1$–$M_7$)" + "\n"
             r"Prior scales $\sigma \in \{0.25, 0.50, 1.00\}$" + "\n"
             r"EB null dispersion $\hat{\tau}_0 \geq 0.025$",
             fc="#FEFCE8", ec=COL_AM, title_col="#92400E")

    # Box 4: Omnibus BF_joint & 4-Axis Attribution
    draw_box(79.8, 3.6, 19.7, 24.8,
             "4. Omnibus & 4-Axis Output",
             r"$\mathrm{BF}_{\mathrm{joint}} = \frac{1}{3}(\mathrm{BF}_\alpha + \mathrm{BF}_\beta + \mathrm{BF}_{\mathrm{full}})$" + "\n\n"
             "Atomic driver attribution:\n"
             r"• Baseline Intercept ($\alpha_g$)" + "\n"
             r"• Slope of pLoF ($M_1$)" + "\n"
             r"• Slope of AlphaMissense ($M_2$)" + "\n"
             r"• Slope of Constraint ($M_3$)" + "\n"
             "Signed MAP: Risk vs. CHIP",
             fc="#F5F3FF", ec=COL_CON, title_col="#5B21B6")

    # Arrows
    draw_arrow(21.1, 21.6, 24.9, 22.6, COL_INT)
    draw_arrow(21.1, 10.4, 24.9, 9.4, COL_GRN)
    draw_arrow(49.8, 22.6, 53.1, 19.4, COL_INT)
    draw_arrow(49.8, 9.4, 53.1, 12.6, COL_GRN)
    draw_arrow(76.4, 16.0, 79.5, 16.0, COL_CON)

    ax.text(23.0, 16.0, "Disjoint\npartition", ha="center", va="center", fontsize=6.4, color=COL_SLATE, style="italic")

    # ------------------------------------------------------------------
    # Panel b (bottom left): Giant-Gene False-Positive Elimination & TTN Collapse
    # ------------------------------------------------------------------
    ax_b = fig.add_subplot(gs[1, 0])
    order = ["IBD", "CD", "UC", "EPI", "DEE", "GGE", "NAFE"]
    cmap = {c["cohort"]: c for c in cal["cohorts"]}
    ordered = [cmap[k] for k in order]

    x = np.arange(len(order))
    ttn_orig = [c["ttn_orig"] for c in ordered]
    ttn_bf = [c["ttn_bf"] for c in ordered]
    g_orig = [c["giants_orig"] for c in ordered]

    w = 0.37
    ax_b.bar(x - w / 2, ttn_orig, width=w, color="#F43F5E", alpha=0.85, edgecolor="#9F1239",
             linewidth=0.7, label=r"Original Firth/IVW $-\log_{10}(p)$ [TTN]")
    ax_b.bar(x + w / 2, ttn_bf, width=w, color=COL_GRN, alpha=0.90, edgecolor="#064E3B",
             linewidth=0.7, label=r"BBMR $\log_{10}(\mathrm{BF}_{\mathrm{joint}})$ [TTN]")

    ax_b.axhline(2.0, color=COL_GRN, linestyle="--", linewidth=0.9, alpha=0.85)
    ax_b.text(6.42, 13.8, r"Discovery cutoff ($\log_{10}\mathrm{BF}=2$)", ha="right", va="bottom",
              fontsize=6.6, color=COL_GRN, fontweight="bold")
    ax_b.annotate("", xy=(6.2, 2.2), xytext=(6.2, 13.4),
                  arrowprops=dict(arrowstyle="->", color=COL_GRN, lw=0.75))
    ax_b.axhline(0.0, color="#64748B", linewidth=0.6)

    for i, (to, tb, go) in enumerate(zip(ttn_orig, ttn_bf, g_orig)):
        ax_b.text(i - w / 2, to + 1.1, f"{to:.1f}", ha="center", va="bottom", fontsize=6.7,
                  color="#9F1239", fontweight="bold")
        y_lbl = tb + 1.0 if tb >= 0 else tb - 1.4
        ax_b.text(i + w / 2, y_lbl, f"{tb:+.2f}", ha="center", va="bottom" if tb >= 0 else "top",
                  fontsize=6.4, color="#065F46", fontweight="bold")
        # Giant genes badge cleanly above max bar (45.0 + text ~ 49)
        ax_b.text(i, 53.8, f"{go}→0", ha="center", va="center", fontsize=6.7, fontweight="bold",
                  color=NAVY, bbox=dict(boxstyle="round,pad=0.22", fc="#ECFDF5", ec="#10B981", lw=0.65))

    ax_b.text(3.0, 60.4, r"Surviving Giant Coding Genes ($n_g \geq 1,500$): 71 Original $\rightarrow$ 0 BBMR Across All 7 Cohorts",
              ha="center", va="center", fontsize=7.0, fontweight="bold", color="#065F46")
    ax_b.axvline(2.5, color="#CBD5E1", linestyle=":", linewidth=1.0)
    ax_b.set_xticks(x)
    ax_b.set_xticklabels(order, fontweight="bold")
    ax_b.set_ylabel("TTN Association Score\n" + r"(Orig $-\log_{10}p$ vs. $\log_{10}\mathrm{BF}$)")
    ax_b.set_ylim(-7.5, 64.5)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.50, -0.17), ncol=2, frameon=False, fontsize=7.0)
    ax_b.set_title("b   Elimination of Giant-Gene Singleton Drift (0 / 71 Survive)", loc="left",
                   fontsize=9.2, fontweight="bold", color=NAVY, pad=8)

    # ------------------------------------------------------------------
    # Panel c (bottom right): Two-Equation Variant Composition Across Cohorts
    # ------------------------------------------------------------------
    ax_c = fig.add_subplot(gs[1, 1])
    tot_m = [c["n_variants_total"] / 1e6 for c in ordered]
    meta_m = [c["n_cov_meta"] / 1e6 for c in ordered]
    bb_m = [(c["n_variants_total"] - c["n_cov_meta"]) / 1e6 for c in ordered]
    phi_vals = [c["phi_c"] for c in ordered]

    ax_c.bar(x, meta_m, width=0.58, color=COL_INT, alpha=0.90, edgecolor="#075985", linewidth=0.7,
             label=r"Eq. 1: Cov-Adjusted Gaussian ($\mathcal{I}_{\mathrm{meta}}$)")
    ax_c.bar(x, bb_m, bottom=meta_m, width=0.58, color="#10B981", alpha=0.84, edgecolor="#065F46", linewidth=0.7,
             label=r"Eq. 2: Beta-Binomial Counts ($\mathcal{I}_{\mathrm{count}}$)")

    for i, (tm, mm, phi) in enumerate(zip(tot_m, meta_m, phi_vals)):
        pct = 100.0 * mm / tm
        ax_c.text(i, tm + 0.08, f"{tm:.2f}M\n" + r"($\phi$=" + f"{phi:.1f})", ha="center", va="bottom",
                  fontsize=6.5, color=NAVY, fontweight="bold", linespacing=1.15)
        if pct >= 10:
            ax_c.text(i, mm / 2, f"{pct:.0f}%", ha="center", va="center",
                      fontsize=6.7, color="white", fontweight="bold")
        else:
            ax_c.text(i, tm * 0.48, "99.9%\nEq. 2", ha="center", va="center",
                      fontsize=6.3, color="#064E3B", fontweight="bold")

    ax_c.axvline(2.5, color="#CBD5E1", linestyle=":", linewidth=1.0)
    ax_c.text(1.0, 3.86, "IBD Subtypes", ha="center", fontsize=7.4, fontweight="bold", color="#0369A1")
    ax_c.text(4.5, 3.86, "Epi25 Epilepsy Syndromes", ha="center", fontsize=7.4, fontweight="bold", color="#5B21B6")
    ax_c.set_xticks(x)
    ax_c.set_xticklabels(order, fontweight="bold")
    ax_c.set_ylabel("LD-Pruned Coding Variants\n" + r"(Millions, $\mathrm{AF} \leq 10^{-3}$, $|r| \leq 0.05$)")
    ax_c.set_ylim(0, 4.18)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.50, -0.17), ncol=2, frameon=False, fontsize=7.0)
    ax_c.set_title(r"c   Two-Equation Variant Partition & Overdispersion ($\hat{\phi}_c$)", loc="left",
                   fontsize=9.2, fontweight="bold", color=NAVY, pad=8)

    fig.savefig(FIG_OUT / "fig1_two_equation_architecture.pdf", bbox_inches="tight")
    fig.savefig(FIG_OUT / "fig1_two_equation_architecture.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved fig1_two_equation_architecture.pdf/.png")


def make_fig3(cal, disc):
    fig = plt.figure(figsize=(11.6, 5.2), dpi=300)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.38, 0.98], wspace=0.29,
                          left=0.055, right=0.985, top=0.89, bottom=0.16)

    # ------------------------------------------------------------------
    # Panel a: Architectural Contrast (IBD vs Epilepsy Clean Positive Risk)
    # ------------------------------------------------------------------
    ax_a = fig.add_subplot(gs[0, 0])
    drivers = ["Baseline Intercept", "Slope of pLoF", "Slope of AlphaMissense", "Slope of Constraint"]
    short_lbl = [r"Baseline Intercept ($\alpha$)", r"Slope of pLoF ($M_1$)",
                 r"Slope of AM ($M_2$)", r"Slope of Constraint ($M_3$)"]
    colors = [COL_INT, COL_LOF, COL_AM, COL_CON]

    def pcts_for(ds, clean_only=True):
        sub = [d for d in disc if d["dataset"] == ds and (not clean_only or (d["qc_flag"] == "Clean Germline" and d["direction"] == "Risk (+)"))]
        n = len(sub)
        return [100.0 * sum(1 for d in sub if d["primary_driver"] == drv) / n for drv in drivers], n

    ibd_p, n_ibd = pcts_for("IBD", True)
    epi_p, n_epi = pcts_for("Epi25", True)

    y_pos = np.array([1.15, 0.15])
    bar_h = 0.48
    left_ibd, left_epi = 0.0, 0.0
    for idx, (drv, col) in enumerate(zip(drivers, colors)):
        v_ibd, v_epi = ibd_p[idx], epi_p[idx]
        ax_a.barh(y_pos[0], v_ibd, left=left_ibd, height=bar_h, color=col, edgecolor="white", linewidth=1.0,
                  label=short_lbl[idx])
        ax_a.barh(y_pos[1], v_epi, left=left_epi, height=bar_h, color=col, edgecolor="white", linewidth=1.0)
        if v_ibd >= 9.0:
            ax_a.text(left_ibd + v_ibd / 2, y_pos[0], f"{v_ibd:.1f}%", ha="center", va="center",
                      color="white", fontweight="bold", fontsize=7.3)
        if v_epi >= 7.5:
            ax_a.text(left_epi + v_epi / 2, y_pos[1], f"{v_epi:.1f}%", ha="center", va="center",
                      color="white", fontweight="bold", fontsize=6.7 if v_epi < 10 else 7.3)
        left_ibd += v_ibd
        left_epi += v_epi

    ax_a.text(33.3, y_pos[0] + 0.30, "66.7% Intercept-Led", ha="center", va="bottom",
              fontsize=7.3, fontweight="bold", color="#0369A1")
    ax_a.text(65.3, y_pos[1] + 0.30, "69.4% Functional Slope-Led", ha="center", va="bottom",
              fontsize=7.3, fontweight="bold", color="#B45309")

    n_multi = sum(1 for d in disc if d["is_multi_driver"])
    ax_a.text(50.5, -0.45,
              f"Multi-Axis Synergy (≥2 axes): {n_multi}/{len(disc)} (34.5%)\n"
              "SCN1A (4 axes), SLC6A1 (α+AM),\nSTXBP1 & TRIM4 (AM+pLoF)",
              ha="center", va="top", fontsize=6.6, color=NAVY, linespacing=1.28,
              bbox=dict(boxstyle="round,pad=0.32", fc="#F8FAFC", ec="#CBD5E1", lw=0.8))

    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels([f"IBD Clean Risk\n(n = {n_ibd})", f"Epilepsy Clean Risk\n(n = {n_epi})"], fontweight="bold")
    ax_a.set_xlim(0, 100)
    ax_a.set_ylim(-0.98, 1.72)
    ax_a.set_xlabel("Share of Clean Positive Germline Hits (%)")
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.48, -0.17), ncol=2, frameon=False, fontsize=6.8)
    ax_a.set_title("a   IBD vs. Epilepsy Driver Contrast", loc="left", fontsize=9.2, fontweight="bold", color=NAVY, pad=10)

    # ------------------------------------------------------------------
    # Panel b: Signed Primary MAP Effect vs log10(BF_joint) (Germline Risk vs CHIP)
    # ------------------------------------------------------------------
    ax_b = fig.add_subplot(gs[0, 1])

    def primary_map_val(d):
        pk = d["primary_key"]
        if pk == "intercept":
            return d["alpha_map"]
        elif pk == "lof":
            return d["beta_plof_map"]
        elif pk == "am":
            return d["beta_am_map"]
        return d["beta_con_map"]

    clean_pos = [d for d in disc if d["qc_flag"] == "Clean Germline" and d["direction"] == "Risk (+)"]
    clean_neg = [d for d in disc if d["qc_flag"] == "Clean Germline" and d["direction"] != "Risk (+)"]
    chip_rows = [d for d in disc if d["qc_flag"] == "Control CHIP (−)"]
    indel_rows = [d for d in disc if d["qc_flag"] == "Indel-Cluster QC Flag"]

    ax_b.axvspan(-1.48, 0, color="#FEF2F2", alpha=0.55, zorder=0)
    ax_b.axvspan(0, 1.98, color="#F0FDF4", alpha=0.55, zorder=0)
    ax_b.axvline(0, color="#475569", linestyle="--", linewidth=0.9, zorder=1)
    ax_b.axhline(2.0, color="#94A3B8", linestyle=":", linewidth=0.8, zorder=1)

    for grp, marker, col, sz, lbl, z in [
        (clean_pos, "o", COL_INT, 34, f"Clean Germline Risk (n={len(clean_pos)})", 3),
        (clean_neg, "s", "#64748B", 26, f"Protective / Control-Enriched (n={len(clean_neg)})", 2),
        (chip_rows, "D", COL_LOF, 44, f"Somatic Control CHIP (n={len(chip_rows)})", 4),
        (indel_rows, "^", "#A855F7", 40, f"Indel-Cluster QC (SP4, n={len(indel_rows)})", 4),
    ]:
        xs = [primary_map_val(d) for d in grp]
        ys = [d["bf_joint"] for d in grp]
        ax_b.scatter(xs, ys, marker=marker, c=col, s=sz, alpha=0.88, edgecolors="white",
                     linewidths=0.5, label=lbl, zorder=z)

    # Non-overlapping exact target xytext coordinates
    row_lookup = {(d["gene"], d["cohort"]): d for d in disc}
    callouts = [
        ("NOD2", "CD", (0.14, 18.2), "left"),
        ("SCN1A", "EPI", (0.58, 16.5), "left"),
        ("DEPDC5", "NAFE", (1.58, 15.6), "right"),
        ("SBNO2", "CD", (0.56, 13.0), "left"),
        ("TNFRSF6B", "CD", (0.68, 11.2), "left"),
        ("SLC6A1", "GGE", (1.02, 10.2), "center"),
        ("SLC2A1", "GGE", (1.42, 9.6), "left"),
        ("SP4", "GGE", (1.68, 6.7), "center"),
        ("CSF2RB", "CD", (0.34, 8.7), "center"),
        ("CACNA1A", "DEE", (0.98, 4.9), "left"),
        ("TESK2", "UC", (1.35, 1.55), "left"),
        ("DNMT3A", "IBD", (-0.52, 7.6), "center"),
        ("TET2", "IBD", (-0.76, 5.8), "center"),
        ("ASXL1", "IBD", (-1.12, 5.1), "center"),
        ("TAL1", "IBD", (-1.28, 3.8), "center"),
        ("RUNX1", "IBD", (-1.18, 1.52), "center"),
        ("CARD9", "IBD", (-0.42, 1.52), "center"),
    ]
    for gene, coh, (tx, ty), ha in callouts:
        d = row_lookup.get((gene, coh))
        if not d:
            continue
        xv, yv = primary_map_val(d), d["bf_joint"]
        txt_col = COL_LOF if d["qc_flag"] == "Control CHIP (−)" else ("#7E22CE" if gene == "SP4" else NAVY)
        lbl_str = f"{gene} ({coh})" if gene in ("CACNA1A", "SP4") else gene
        ax_b.annotate(lbl_str, xy=(xv, yv), xytext=(tx, ty),
                      fontsize=6.4, fontweight="bold", color=txt_col, ha=ha, va="center",
                      arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.65, shrinkA=1, shrinkB=2.5))

    ax_b.text(-0.74, 19.6, "Control-Enriched (−)\nCHIP & Protective", ha="center", va="top",
              fontsize=7.2, fontweight="bold", color="#991B1B")
    ax_b.text(1.30, 19.6, "Germline Disease Risk (+)\nIBD & Epilepsy", ha="center", va="top",
              fontsize=7.2, fontweight="bold", color="#065F46")

    ax_b.set_xlim(-1.48, 1.98)
    ax_b.set_ylim(1.1, 20.3)
    ax_b.set_xlabel(r"Signed Primary MAP Parameter ($\hat{\alpha}_g$ or $\hat{\beta}_k$)")
    ax_b.set_ylabel(r"Combined Omnibus $\log_{10}(\mathrm{BF}_{\mathrm{joint}})$")
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.48, -0.17), ncol=2, frameon=False, fontsize=6.6)
    ax_b.set_title("b   Signed MAP Separates Risk from Somatic CHIP", loc="left", fontsize=9.2, fontweight="bold", color=NAVY, pad=10)

    # ------------------------------------------------------------------
    # Panel c: IGLL5 Somatic Hypermutation / Paralog Audit (All 7 Cohorts)
    # ------------------------------------------------------------------
    ax_c = fig.add_subplot(gs[0, 2])
    ig = {r["cohort"]: r for r in cal["igll5_audit"]}
    order = ["UC", "EPI", "CD", "IBD", "NAFE", "GGE", "DEE"]
    y = np.arange(len(order))
    bf_a = [ig[k]["bf_intercept"] for k in order]
    bf_b = [ig[k]["bf_beta"] for k in order]

    h = 0.36
    ax_c.barh(y + h / 2, bf_a, height=h, color="#E11D48", alpha=0.88, label=r"Baseline Intercept ($\log_{10}\mathrm{BF}_\alpha$)")
    ax_c.barh(y - h / 2, bf_b, height=h, color="#0284C7", alpha=0.90, label=r"Functional Slopes ($\log_{10}\mathrm{BF}_\beta$)")
    ax_c.axvline(0, color="#475569", linewidth=0.7)
    ax_c.axvline(2.0, color="#94A3B8", linestyle="--", linewidth=0.8)

    for i, (ba, bb) in enumerate(zip(bf_a, bf_b)):
        ax_c.text(ba + 0.28, i + h / 2, f"+{ba:.2f}", va="center", ha="left",
                  fontsize=6.7, fontweight="bold", color="#9F1239")
        ax_c.text(max(bb, 0) + 0.28, i - h / 2, f"{bb:+.2f}", va="center", ha="left",
                  fontsize=6.5, color="#0369A1")

    ax_c.text(10.6, 5.75, r"$n_{\mathrm{meta}} = 0$ in all 7 cohorts" + "\nZero functional slope:\nAID / IGLL1 artifact",
              ha="center", va="center", fontsize=6.4, color="#881337", fontweight="bold", linespacing=1.25,
              bbox=dict(boxstyle="round,pad=0.32", fc="#FFF1F2", ec="#FDA4AF", lw=0.8))

    ax_c.set_yticks(y)
    ax_c.set_yticklabels(order, fontweight="bold")
    ax_c.invert_yaxis()
    ax_c.set_xlim(-0.8, 15.6)
    ax_c.set_xlabel(r"$\mathit{IGLL5}$ Audited $\log_{10}$ Bayes Factor")
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=1, frameon=False, fontsize=6.9)
    ax_c.set_title(r"c   $\mathit{IGLL5}$ Somatic / Paralog Audit", loc="left", fontsize=9.2, fontweight="bold", color=NAVY, pad=10)

    fig.savefig(FIG_OUT / "fig3_four_axis_driver_landscape.pdf", bbox_inches="tight")
    fig.savefig(FIG_OUT / "fig3_four_axis_driver_landscape.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved fig3_four_axis_driver_landscape.pdf/.png")


def stage_existing_figures():
    pairs = [
        (ROOT / "latex" / "figures" / "combined_BF_joint_af001.png",
         FIG_OUT / "fig2_exome_calibration_7cohorts.png"),
        (ROOT / "latex" / "figures" / "novel_portal_discoveries_4axis_drivers.pdf",
         FIG_OUT / "fig4_novel_portal_discoveries_4axis.pdf"),
        (ROOT / "latex" / "figures" / "pathway_enrichment_2_3_4_af001.png",
         FIG_OUT / "fig5_pathway_enrichment_convergence.png"),
    ]
    for src, dst in pairs:
        shutil.copy2(src, dst)
        print(f"Staged {dst.name} ({dst.stat().st_size:,} bytes)")


if __name__ == "__main__":
    cal, disc = load_data()
    make_fig1(cal)
    make_fig3(cal, disc)
    stage_existing_figures()
    print("ALL_FIGURES_READY")
