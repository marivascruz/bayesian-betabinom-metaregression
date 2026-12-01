#!/usr/bin/env python3
"""
3Blue1Brown-Style Mathematical Animation & Neural Voiceover Generator:
"Covariate-Informed Bayesian Beta-Binomial Meta-Regression for Rare Coding Variants"

Renders an 8-scene 1920x1080 (Full HD), 24 fps H.264 MP4 video with sample-accurate sub-beat
synchronization to natural neural narration (`edge-tts` `en-US-AndrewNeural`), avoiding
spoken alphanumeric gene symbols while displaying exact live gene symbols, portal p-values,
Bayes factors, and four-axis meta-regression driver attributions (Baseline Intercept, Slope
of pLoF, Slope of AlphaMissense, Slope of Constraint) visually on screen.
"""
import os
import sys
import json
import subprocess
import tempfile
import shutil
import math
import asyncio
import time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
import edge_tts
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["mathtext.fontset"] = "cm"
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Helvetica"]

IBD_DIR = "/Users/bonanza/.gemini/antigravity/scratch/ibd-unified-metaregression"
EPI_DIR = "/Users/bonanza/.gemini/antigravity/scratch/epi25-unified-metaregression"
REPO_DIR = "/Users/bonanza/.gemini/antigravity/scratch/bayesian-betabinom-metaregression"
ART_DIR = "/Users/bonanza/.gemini/antigravity/brain/2469b714-7d0e-430c-8918-b79c0c957ef5"
OUT_MP4 = f"{ART_DIR}/bayesian_betabinom_3b1b_explainer.mp4"
SITE_MP4 = f"{REPO_DIR}/public/video/bayesian_betabinom_3b1b_explainer.mp4"
CHAPTERS_JSON = f"{REPO_DIR}/public/data/video_chapters.json"

FPS = 24
W_PX, H_PX, DPI = 1920, 1080, 120
VOICE = "en-US-AndrewNeural"
VOICE_RATE = "+3%"

BG_DARK   = "#0b0f19"
BG_PANEL  = "#111827"
BG_CARD   = "#0f172a"
GRID_COL  = "#1e293b"
FG_WHITE  = "#f8fafc"
FG_MUTED  = "#94a3b8"
C_CYAN    = "#58C4DD"   # Baseline Intercept (alpha_g)
C_CORAL   = "#FC6255"   # Slope of pLoF (M1)
C_GOLD    = "#FACC15"   # Slope of AlphaMissense (M2)
C_PURPLE  = "#c084fc"   # Slope of Constraint (M3)
C_EMERALD = "#83C167"


def smooth(t: float) -> float:
    x = max(0.0, min(1.0, t))
    return x * x * (3.0 - 2.0 * x)


def ramp(t: float, t0: float, t1: float) -> float:
    if t1 <= t0:
        return 1.0 if t >= t0 else 0.0
    return smooth((t - t0) / (t1 - t0))


def probe_duration(path: str) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ], text=True).strip()
    return float(out)


def fmt_mmss(sec: float) -> str:
    s = int(round(sec))
    return f"{s // 60}:{s % 60:02d}"


def synth_subbeat(text: str, out_wav: str, pad_after: float = 0.30) -> float:
    raw_mp3 = out_wav + ".mp3"
    async def _run():
        comm = edge_tts.Communicate(text, VOICE, rate=VOICE_RATE)
        await comm.save(raw_mp3)

    last_err = None
    for attempt in range(5):
        try:
            asyncio.run(_run())
            if os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 100:
                break
        except Exception as e:
            last_err = e
            time.sleep(1.0 + attempt * 0.8)
    else:
        raise RuntimeError(f"edge_tts failed after 5 attempts: {last_err}")

    subprocess.check_call([
        "ffmpeg", "-y", "-i", raw_mp3,
        "-af", f"apad=pad_dur={pad_after:.3f}",
        "-ar", "44100", "-ac", "2", out_wav
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(raw_mp3)
    return probe_duration(out_wav)


def concat_wavs(wav_list: list[str], out_wav: str, lead_in: float = 0.20, tail_out: float = 0.45) -> float:
    lead_wav = out_wav + ".lead.wav"
    tail_wav = out_wav + ".tail.wav"
    subprocess.check_call([
        "ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={lead_in:.3f}", lead_wav
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.check_call([
        "ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={tail_out:.3f}", tail_wav
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    lst_txt = out_wav + ".txt"
    all_parts = [lead_wav] + wav_list + [tail_wav]
    with open(lst_txt, "w") as f:
        for p in all_parts:
            f.write(f"file '{p}'\n")
    subprocess.check_call([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst_txt, "-c", "copy", out_wav
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for p in [lead_wav, tail_wav, lst_txt]:
        if os.path.exists(p):
            os.remove(p)
    return probe_duration(out_wav)


def load_live_summary_stats() -> dict:
    ibd = pd.read_csv(f"{IBD_DIR}/results/bayesian_betabinom_r005/ibd_bayesian_betabinom_vs_freq_r005.tsv", sep="\t")
    epi = pd.read_csv(f"{EPI_DIR}/results/bayesian_betabinom_r005/epi25_bayesian_betabinom_vs_freq_r005.tsv", sep="\t")
    pw  = pd.read_csv(f"{IBD_DIR}/results/bayesian_betabinom_r005/bf_joint_pathway_enrichment_summary_all_diseases.tsv", sep="\t")

    ibd1 = ibd[ibd["af_tag"] == "af001"].copy()
    epi1 = epi[epi["af_tag"] == "af001"].copy()

    def get_gene(df, grp, gname):
        r = df[(df["group"] == grp) & (df["gene_name"] == gname)]
        if len(r) == 0:
            return {"xp": 0.0, "bfj": -0.5, "bfb": -0.3, "bfi": -0.3, "n": 100}
        row = r.iloc[0]
        xp = float(row.get("nl10_best4_post", np.nan))
        if not np.isfinite(xp):
            xp = float(row.get("nl10_best4_pre", 0.0))
        return {
            "xp": min(max(xp, 0.0), 30.0),
            "bfj": float(row["log10_BF_joint"]),
            "bfb": float(row["log10_BF_beta_BMA"]),
            "bfi": float(row["log10_BF_intercept"]),
            "n": int(row["n_variants"]),
        }

    cd_sub = ibd1[ibd1["group"] == "CD"].copy()
    epi_sub = epi1[epi1["group"] == "EPI"].copy()

    def pack_cloud(sub, keep_names):
        sub = sub.copy()
        sub["xp"] = np.clip(sub["nl10_best4_post"].fillna(sub["nl10_best4_pre"]).fillna(0.0), 0.0, 30.0)
        sub["bfj"] = np.clip(sub["log10_BF_joint"], -2.5, 22.0)
        sub["giant"] = sub["n_variants"] >= 1500
        hl = sub[sub["gene_name"].isin(keep_names) | sub["giant"] | (sub["xp"] >= 5.6) | (sub["bfj"] >= 2.0)].copy()
        bg = sub[~sub.index.isin(hl.index)].iloc[::12].copy()
        pts_df = pd.concat([bg, hl], ignore_index=True)
        return [
            (str(r.gene_name), float(r.xp), float(r.bfj), bool(r.giant))
            for r in pts_df.itertuples()
        ]

    cd_pts = pack_cloud(cd_sub, {"NOD2", "TNFRSF6B", "SBNO2", "CSF2RB", "RBCK1", "DNMT3A", "ATG4C", "IL10RA", "TTN", "MUC16", "SYNE1", "OBSCN"})
    ep_pts = pack_cloud(epi_sub, {"SCN1A", "DEPDC5", "SLC2A1", "SLC6A1", "STXBP1", "GABRA1", "KCNA2", "NPRL3", "SCN8A", "TTN", "MUC16", "OBSCN", "SYNE1"})

    return {
        "ttn_uc": get_gene(ibd1, "UC", "TTN"),
        "ttn_cd": get_gene(ibd1, "CD", "TTN"),
        "ttn_ibd": get_gene(ibd1, "IBD", "TTN"),
        "ttn_epi": get_gene(epi1, "EPI", "TTN"),
        "cd_pts": cd_pts,
        "ep_pts": ep_pts,
        "pw": pw.to_dict("records"),
    }


def new_canvas():
    fig = plt.figure(figsize=(16, 9), dpi=DPI, facecolor=BG_DARK)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG_DARK)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis("off")
    for gx in range(1, 16):
        ax.plot([gx, gx], [0, 9], color=GRID_COL, lw=0.6, alpha=0.32, zorder=0)
    for gy in range(1, 9):
        ax.plot([0, 16], [gy, gy], color=GRID_COL, lw=0.6, alpha=0.32, zorder=0)
    return fig, ax


def draw_card(ax, x, y, w, h, edge=C_CYAN, fill=BG_PANEL, alpha=0.92, lw=1.8, z=2):
    p = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.16",
        facecolor=fill, edgecolor=edge, linewidth=lw, alpha=alpha, zorder=z
    )
    ax.add_patch(p)
    return p


def draw_pill(ax, x, y, txt, edge_col, fill_col="#1e293b", fs=8.8, alpha=1.0, ha="right", z=6):
    ax.text(
        x, y, txt, fontsize=fs, fontweight="bold", color=edge_col,
        ha=ha, va="center", alpha=alpha, zorder=z,
        bbox=dict(boxstyle="round,pad=0.22,rounding_size=0.25", facecolor=fill_col,
                  edgecolor=edge_col, linewidth=1.0, alpha=0.92 * alpha)
    )


def draw_header(ax, step_tag: str, title: str, a: float = 1.0):
    if a <= 0.01:
        return
    fs = 19.2 if len(title) > 70 else (20.8 if len(title) > 62 else 23.2)
    ax.text(0.65, 8.44, step_tag, fontsize=12.6, fontweight="bold", color=C_CYAN, alpha=a, va="center")
    ax.text(0.65, 7.97, title, fontsize=fs, fontweight="bold", color=FG_WHITE, alpha=a, va="center")
    ax.plot([0.65, 15.35], [7.60, 7.60], color=GRID_COL, lw=1.4, alpha=a)


def fig_to_rgb(fig) -> bytes:
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba(), dtype=np.uint8)
    rgb = np.ascontiguousarray(buf[:, :, :3]).tobytes()
    plt.close(fig)
    return rgb


def render_scene_1(t: float, beats: list[float], S: dict) -> bytes:
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    a0 = ramp(t, 0.0, 0.8)
    draw_header(ax, "PART 1  •  THE GIANT GENE PARADOX", "Why Did Titin Appear Significant Across Both IBD & Epilepsy?", a0)

    a1 = ramp(t, 0.3, 1.4)
    if a1 > 0.01:
        draw_card(ax, 0.65, 4.35, 6.9, 2.85, edge="#334155", alpha=0.88 * a1)
        ax.text(1.0, 6.82, "Coding Mutational Target Size (AF ≤ 0.001)", fontsize=15, fontweight="bold", color=FG_WHITE, alpha=a1)
        bars = [
            ("TTN  (Titin, 363 exons)", 8105, C_CORAL, 6.12),
            ("MUC16  (Mucin-16)",       4499, "#fb7185", 5.48),
            ("NOD2  (Innate sensor)",    444, C_GOLD, 4.84),
        ]
        for lbl, n_v, col, yy in bars:
            bw = 3.75 * (n_v / 8105.0) * ramp(t, 0.6, 2.2)
            ax.text(1.0, yy + 0.19, lbl, fontsize=12.5, color=FG_MUTED, alpha=a1)
            ax.add_patch(FancyBboxPatch((1.0, yy - 0.12), max(bw, 0.06), 0.22, boxstyle="round,pad=0.01,rounding_size=0.06", facecolor=col, edgecolor="none", alpha=0.9 * a1, zorder=4))
            ax.text(1.08 + max(bw, 0.06), yy - 0.01, f"{n_v:,} coding variants", fontsize=12.0, fontweight="bold", color=col, va="center", alpha=a1)

    a2 = ramp(t, t1, t1 + 1.1)
    if a2 > 0.01:
        draw_card(ax, 8.05, 4.35, 7.30, 2.85, edge=C_CORAL, alpha=0.88 * a2)
        ax.text(8.40, 6.82, "Trap 1: Unbalanced Singleton Pseudocount Drift", fontsize=15, fontweight="bold", color=C_CORAL, alpha=a2)
        ax.text(8.40, 6.26, r"1:5 Case:Control Imbalance  ($N_{\mathrm{case}} \ll N_{\mathrm{ctrl}}$)", fontsize=14, color=FG_WHITE, alpha=a2)
        ax.text(8.40, 5.58, r"$Z_{\mathrm{gene}} = \frac{\sum_{i=1}^{n} w_i \hat{\beta}_i}{\sqrt{\sum_{i=1}^{n} w_i}} \;\propto\; \sqrt{n}\,\mathbb{E}[\epsilon_{\mathrm{Firth}}]$", fontsize=19, color=C_GOLD, alpha=a2)
        ax.text(8.40, 4.72, "Tiny singleton bias × 8,000 variants  →  −log₁₀(p) = 14 to 45!", fontsize=13, fontweight="bold", color=FG_MUTED, alpha=a2)

    a3 = ramp(t, t2, t2 + 1.1)
    if a3 > 0.01:
        draw_card(ax, 0.65, 0.75, 14.70, 3.15, edge=C_GOLD, alpha=0.90 * a3)
        ax.text(1.05, 3.45, "Trap 2: Within-Gene Linkage Disequilibrium (|r| > 0.05) Double-Counts Shared Haplotypes", fontsize=15.5, fontweight="bold", color=C_GOLD, alpha=a3)
        for row_i, yy in enumerate([2.65, 2.15, 1.65]):
            ax.plot([1.1, 7.4], [yy, yy], color="#475569", lw=2.2, alpha=a3, zorder=3)
            for vx in [2.1, 3.5, 5.2, 6.6]:
                c_dot = C_CORAL if row_i < 2 else "#64748b"
                ax.scatter([vx], [yy], s=110 if row_i < 2 else 55, color=c_dot, alpha=a3, zorder=5)
        ax.text(7.75, 2.45, r"$\mathrm{Var}\!\left(\sum_{i=1}^{n} S_i\right) = \sum_{i} \mathrm{Var}(S_i) + 2\sum_{i<j} \mathrm{Cov}(S_i, S_j)$", fontsize=18.5, color=FG_WHITE, alpha=a3)
        ax.text(7.75, 1.48, "Ignoring within-gene |r| > 0.05 understates null variance in coupled blocks.", fontsize=12.5, color=C_CYAN, alpha=a3)

    return fig_to_rgb(fig)


def render_scene_2(t: float, beats: list[float], S: dict) -> bytes:
    t1 = beats[0]
    fig, ax = new_canvas()
    draw_header(ax, "PART 2  •  GERMLINE CODING QC & GREEDY LD PRUNING", "Coding Variant Selection, Somatic Hypermutation Filtering & |r| > 0.05 Pruning", ramp(t, 0.0, 0.7))

    a1 = ramp(t, 0.3, 1.2)
    draw_card(ax, 0.65, 0.95, 5.65, 6.15, edge=C_CYAN, alpha=0.90 * a1)
    ax.text(1.0, 6.62, "Clean Germline Coding Universe (AF ≤ 0.001)", fontsize=14.8, fontweight="bold", color=C_CYAN, alpha=a1)
    items = [
        ("✓  pLoF (stop, frameshift, splice)",    C_EMERALD, 6.00),
        ("✓  Missense (AlphaMissense + MPC)",     C_EMERALD, 5.46),
        ("✓  Inframe indels",                     C_EMERALD, 4.92),
        ("✕  Synonymous variants (Excluded)",     C_CORAL,   4.28),
        ("✕  Immunoglobulin SHM / paralog locus", C_CORAL,   3.74),
    ]
    for txt, col, yy in items:
        ax.text(1.02, yy, txt, fontsize=13.2, fontweight="bold", color=col, alpha=a1)
    ax.text(1.32, 3.38, "(IGLL5 on 22q11.22: B-cell AID hypermutation & IGLL1 homology)", fontsize=10.8, color=FG_MUTED, alpha=a1)
    ax.plot([1.0, 5.95], [3.05, 3.05], color=GRID_COL, lw=1.2, alpha=a1)
    ax.text(1.02, 2.58, "Greedy Pruning Order:", fontsize=13.8, fontweight="bold", color=C_GOLD, alpha=a1)
    ax.text(1.02, 2.06, "1. Rank coding variants by descending MAC = y + c", fontsize=12.3, color=FG_WHITE, alpha=a1)
    ax.text(1.02, 1.50, "2. Keep anchor; prune correlated neighbors\n    with |r| > 0.05 inside the gene", fontsize=12.3, color=FG_MUTED, alpha=a1)

    draw_card(ax, 6.65, 0.95, 8.70, 6.15, edge="#334155", alpha=0.90 * a1)
    ax.text(7.05, 6.62, "Within-Gene Genotype Correlation Graph  (|r| > 0.05)", fontsize=15.5, fontweight="bold", color=FG_WHITE, alpha=a1)

    nodes = [
        (8.35, 4.8, 360, "MAC=42\n(Anchor 1)", True,  0),
        (7.45, 3.3, 150, "MAC=7",              False, 1),
        (9.35, 3.4, 170, "MAC=11",             False, 1),
        (11.65, 5.0, 300, "MAC=19\n(Anchor 2)", True, 2),
        (10.85, 3.1, 140, "MAC=4",              False, 3),
        (12.75, 3.3, 130, "MAC=3",              False, 3),
        (14.15, 4.7, 230, "MAC=9\n(Singleton LD=0)", True, 0),
    ]
    edges = [(0, 1, 1), (0, 2, 1), (1, 2, 1), (3, 4, 3), (3, 5, 3)]

    p_prune1 = ramp(t, t1 + 0.4, t1 + 1.8)
    p_prune2 = ramp(t, t1 + 2.2, t1 + 3.6)

    for u, v, grp_id in edges:
        fade = p_prune1 if grp_id == 1 else p_prune2
        ed_alpha = max(0.08, (1.0 - 0.88 * fade)) * a1
        ax.plot([nodes[u][0], nodes[v][0]], [nodes[u][1], nodes[v][1]], color=C_CORAL, lw=2.4, ls="--" if fade > 0.5 else "-", alpha=ed_alpha, zorder=3)
        mx, my = 0.5 * (nodes[u][0] + nodes[v][0]), 0.5 * (nodes[u][1] + nodes[v][1])
        if ed_alpha > 0.35:
            ax.text(mx, my + 0.16, "|r|>0.05", fontsize=10.5, color=C_CORAL, ha="center", alpha=ed_alpha)

    for nx, ny, sz, lbl, keep, grp_id in nodes:
        fade = 0.0
        if not keep:
            fade = p_prune1 if grp_id == 1 else p_prune2
        na = max(0.16, 1.0 - 0.80 * fade) * a1
        col = C_CYAN if (keep and (t >= t1)) else (FG_WHITE if keep else C_CORAL)
        if keep and t >= t1:
            ax.scatter([nx], [ny], s=sz * 2.1, color=C_CYAN, alpha=0.18 * a1, edgecolors="none", zorder=4)
        ax.scatter([nx], [ny], s=sz, color=col, alpha=na, edgecolors=FG_WHITE, linewidths=1.5, zorder=5)
        ax.text(nx, ny - 0.55, lbl, fontsize=11.5, fontweight="bold", color=col if keep else FG_MUTED, ha="center", va="top", alpha=na)

    if t >= t1 + 2.8:
        a_done = ramp(t, t1 + 2.8, t1 + 3.8)
        ax.text(11.00, 1.50, "Independent Germline Coding Anchors Retained  •  0 Bytes of LD Files Kept on Disk",
                fontsize=11.8, fontweight="bold", color=C_EMERALD, ha="center", alpha=a_done)

    return fig_to_rgb(fig)


def render_scene_3(t: float, beats: list[float], S: dict) -> bytes:
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    draw_header(ax, "PART 3  •  TWO-EQUATION BAYESIAN META-REGRESSION", "Four Linear Predictor Axes, Two Exact Non-Overlapping Likelihoods", ramp(t, 0.0, 0.7))

    a1 = ramp(t, 0.25, 1.2)
    draw_card(ax, 0.65, 5.82, 14.70, 1.48, edge=C_GOLD, alpha=0.92 * a1)
    ax.text(8.0, 6.76, r"$\theta_i \;=\; \alpha_g \;+\; \beta_{\mathrm{LoF}}\,\mathrm{I}_{\mathrm{pLoF},i} \;+\; \beta_{\mathrm{AM}}\,x_{\mathrm{AM},i} \;+\; \beta_{\mathrm{con}}\,x_{\mathrm{con},i}$",
            fontsize=24, color=FG_WHITE, ha="center", va="center", alpha=a1)
    # 4 color-coded driver axis badges right underneath the predictor equation
    axis_badges = [
        (2.45, "Baseline Intercept (α_g)", C_CYAN),
        (6.05, "Slope of pLoF (β_LoF)", C_CORAL),
        (9.75, "Slope of AlphaMissense (β_AM)", C_GOLD),
        (13.55, "Slope of Constraint (β_con)", C_PURPLE),
    ]
    for bx, blbl, bcol in axis_badges:
        draw_pill(ax, bx, 6.12, blbl, bcol, fill_col=BG_CARD, fs=10.0, alpha=a1, ha="center", z=5)

    a2 = ramp(t, t1, t1 + 1.1)
    if a2 > 0.01:
        draw_card(ax, 0.65, 0.80, 7.10, 4.70, edge=C_CYAN, alpha=0.92 * a2)
        ax.text(1.05, 5.04, "Equation 1: Covariate-Adjusted Variants", fontsize=16, fontweight="bold", color=C_CYAN, alpha=a2)
        ax.text(1.05, 4.64, "Meta-Analyzed with Age, Sex & Ancestry PCs (!used_firth_fallback)", fontsize=12.2, color=FG_MUTED, alpha=a2)
        ax.text(4.20, 3.78, r"$\hat{\beta}_{i,\mathrm{meta}} - \mu_{0,\mathrm{meta}} \;\sim\; \mathcal{N}\!\left(\theta_i,\; \lambda_{\mathrm{meta}}\,\hat{v}_{i,\mathrm{meta}}\right)$",
                fontsize=20, color=FG_WHITE, ha="center", va="center", alpha=a2)
        xg = np.linspace(1.6, 6.8, 160)
        yg = 1.40 + 1.50 * np.exp(-0.5 * ((xg - 4.2) / 0.72) ** 2)
        ax.plot(xg, yg, color=C_CYAN, lw=3.0, alpha=a2, zorder=4)
        ax.fill_between(xg, 1.40, yg, color=C_CYAN, alpha=0.16 * a2, zorder=3)
        ax.text(4.20, 1.06, "Centered at cohort IVW mean μ₀  •  Robust MAD² dispersion floor λ_meta", fontsize=11.6, fontweight="bold", color=C_CYAN, ha="center", alpha=a2)

    a3 = ramp(t, t2, t2 + 1.1)
    if a3 > 0.01:
        draw_card(ax, 8.25, 0.80, 7.10, 4.70, edge=C_EMERALD, alpha=0.92 * a3)
        ax.text(8.65, 5.04, "Equation 2: Ultra-Rare Count-Only Variants", fontsize=16, fontweight="bold", color=C_EMERALD, alpha=a3)
        ax.text(8.65, 4.64, "Exact Discrete Allele Counts — Zero Pseudocounts (used_firth_fallback)", fontsize=12.2, color=FG_MUTED, alpha=a3)
        ax.text(11.80, 3.82, r"$y_i \mid m_i \;\sim\; \mathrm{BetaBinomial}\!\left(m_i,\; \mathrm{logit}^{-1}(\eta_{0,s(i)} + \theta_i),\; \phi_c\right)$",
                fontsize=18.2, color=FG_WHITE, ha="center", va="center", alpha=a3)
        ax.text(11.80, 3.06, r"$\eta_{0,s(i)} = \ln\!\left(\frac{\mathrm{AN}_{1,i}}{\mathrm{AN}_{0,i}}\right) + d_0 + d_{\mathrm{strat}(i)}$",
                fontsize=17.2, color=C_GOLD, ha="center", va="center", alpha=a3)
        ax.text(8.65, 2.12, "•  Singletons (m = 1): Exact Bernoulli — zero Firth bias", fontsize=12.8, color=FG_WHITE, alpha=a3)
        ax.text(8.65, 1.62, "•  Multi-carrier (m ≥ 2): Cohort ϕ_c absorbs overdispersion", fontsize=12.8, color=FG_WHITE, alpha=a3)
        ax.text(8.65, 1.12, "•  Discrete (AN₁, AN₀) strata calibrate sub-study sample sizes", fontsize=12.8, color=C_EMERALD, fontweight="bold", alpha=a3)

    return fig_to_rgb(fig)


def render_scene_4(t: float, beats: list[float], S: dict) -> bytes:
    t1 = beats[0]
    fig, ax = new_canvas()
    draw_header(ax, "PART 4  •  LAPLACE MARGINAL LIKELIHOODS & FOUR-AXIS ATTRIBUTION", "Combined Omnibus BF_joint and Exact Four-Axis Driver Decomposition", ramp(t, 0.0, 0.7))

    a1 = ramp(t, 0.3, 1.2)
    draw_card(ax, 0.65, 4.25, 14.70, 3.00, edge=C_PURPLE, alpha=0.90 * a1)
    ax.text(1.05, 6.80, "Exact Laplace Marginal Likelihoods Across 7 Nested Moderator Subsets  (Prior Scales σ ∈ {0.25, 0.50, 1.0})",
            fontsize=14.6, fontweight="bold", color=C_PURPLE, alpha=a1)

    mods = [
        ("M1: pLoF", C_CORAL), ("M2: AM", C_GOLD), ("M3: Con", C_PURPLE),
        ("M4: LoF+Con", "#94a3b8"), ("M5: AM+LoF", "#fb923c"), ("M6: AM+Con", "#a78bfa"), ("M7: All 3", C_EMERALD),
    ]
    for idx, (m_lbl, m_col) in enumerate(mods):
        mx = 1.05 + idx * 2.02
        ma = ramp(t, 0.45 + idx * 0.13, 1.05 + idx * 0.13)
        draw_card(ax, mx, 5.58, 1.86, 0.84, edge=m_col, fill="#111827", alpha=0.90 * ma, lw=1.4, z=3)
        ax.text(mx + 0.93, 6.00, m_lbl, fontsize=11.2, fontweight="bold", color=m_col, ha="center", va="center", alpha=ma)

    ax.text(8.0, 4.78, r"$\mathrm{Null}\;\mathcal{M}_{00}:\;\alpha_g \sim \mathcal{N}(0,\,\hat{\tau}_0^2),\;\boldsymbol{\beta}_g = \mathbf{0} \qquad\text{(Empirical-Bayes }\hat{\tau}_0\text{ across central 99\% of genes)}$",
            fontsize=16.8, color=FG_WHITE, ha="center", va="center", alpha=a1)

    a2 = ramp(t, t1, t1 + 1.1)
    if a2 > 0.01:
        draw_card(ax, 0.65, 0.72, 14.70, 3.20, edge=C_GOLD, alpha=0.92 * a2)
        ax.text(8.0, 3.48, "Combined Omnibus BF_joint  &  Explicit Four-Axis Driver Attribution", fontsize=16.5, fontweight="bold", color=C_GOLD, ha="center", alpha=a2)
        ax.text(8.0, 2.66, r"$\mathrm{BF}_{\mathrm{joint}} \;=\; \frac{1}{3}\,\mathrm{BF}_{\mathrm{intercept}} \;+\; \frac{1}{3}\,\mathrm{BF}_{\beta\text{-only}} \;+\; \frac{1}{3}\,\mathrm{BF}_{\mathrm{full}}$",
                fontsize=19.0, color=FG_WHITE, ha="center", va="center", alpha=a2)
        # 4 atomic driver boxes
        axes_4 = [
            (0.95,  "1. Baseline Intercept", "log₁₀ BF_α  (α_g)", C_CYAN),
            (4.55,  "2. Slope of pLoF",     "log₁₀ BF_M1  (β_LoF)", C_CORAL),
            (8.15,  "3. Slope of AlphaMissense", "log₁₀ BF_M2  (β_AM)", C_GOLD),
            (11.75, "4. Slope of Constraint", "log₁₀ BF_M3  (β_con)", C_PURPLE),
        ]
        for bx, t_top, t_sub, bcol in axes_4:
            draw_card(ax, bx, 1.02, 3.30, 1.05, edge=bcol, fill=BG_CARD, alpha=0.94 * a2, lw=1.4, z=3)
            ax.text(bx + 1.65, 1.72, t_top, fontsize=11.4, fontweight="bold", color=bcol, ha="center", va="center", alpha=a2)
            ax.text(bx + 1.65, 1.30, t_sub, fontsize=10.5, color=FG_MUTED, ha="center", va="center", alpha=a2)

    return fig_to_rgb(fig)


def _draw_morph_scatter(ax, x0, y0, w, h, title, pts, morph_p, show_lbls_p, hl_labels):
    draw_card(ax, x0, y0, w, h, edge="#334155", alpha=0.92)
    ax.text(x0 + 0.35, y0 + h - 0.42, title, fontsize=15, fontweight="bold", color=FG_WHITE)

    px0, py0 = x0 + 0.85, y0 + 0.72
    pw, ph = w - 1.20, h - 1.40
    x_max = 30.0
    y_min, y_max = -2.8, 22.5

    def sx(v): return px0 + (min(max(v, 0.0), x_max) / x_max) * pw
    def sy(v): return py0 + ((min(max(v, y_min), y_max) - y_min) / (y_max - y_min)) * ph

    if morph_p > 0.05:
        y_bf2 = sy(2.0)
        x_p56 = sx(5.602)
        ax.add_patch(FancyBboxPatch((px0, y_bf2), pw, py0 + ph - y_bf2, boxstyle="square,pad=0", facecolor=C_EMERALD, edgecolor="none", alpha=0.09 * morph_p, zorder=2))
        ax.add_patch(FancyBboxPatch((x_p56, py0), px0 + pw - x_p56, y_bf2 - py0, boxstyle="square,pad=0", facecolor=C_CORAL, edgecolor="none", alpha=0.09 * morph_p, zorder=2))
        ax.plot([px0, px0 + pw], [y_bf2, y_bf2], color=C_EMERALD, ls="--", lw=1.2, alpha=0.75 * morph_p, zorder=3)

    ax.plot([sx(5.602), sx(5.602)], [py0, py0 + ph], color="#64748b", ls="--", lw=1.1, alpha=0.7, zorder=3)
    ax.plot([px0, px0 + pw], [sy(0.0), sy(0.0)], color="#475569", ls=":", lw=1.0, alpha=0.8, zorder=3)
    ax.plot([px0, px0 + pw], [py0, py0], color="#64748b", lw=1.2, zorder=3)
    ax.plot([px0, px0], [py0, py0 + ph], color="#64748b", lw=1.2, zorder=3)

    for tk in [0, 10, 20, 30]:
        ax.text(sx(tk), py0 - 0.24, str(tk), fontsize=10.5, color=FG_MUTED, ha="center")
    for yk in [0, 2, 10, 20]:
        ax.text(px0 - 0.14, sy(yk), str(yk), fontsize=10.5, color=FG_MUTED, ha="right", va="center")

    ax.text(px0 + pw * 0.5, py0 - 0.50, "Original Pre-Synonymous  −log₁₀(p)", fontsize=11.5, color=FG_MUTED, ha="center")
    ax.text(x0 + 0.22, py0 + ph * 0.5, "Combined  log₁₀(BF_joint)", fontsize=11.5, color=FG_MUTED, rotation=90, va="center", ha="center")

    bg_x, bg_y = [], []
    fp_x, fp_y = [], []
    gg_x, gg_y = [], []
    sg_x, sg_y = [], []
    ttn_pt = None
    lbl_pts = []

    for gname, xp, bfj, is_g in pts:
        y_start = min(xp * 0.70, 20.5)
        yv = y_start * (1.0 - morph_p) + bfj * morph_p
        xx, yy = sx(xp), sy(yv)
        if gname == "TTN":
            ttn_pt = (xx, yy, bfj)
        elif is_g:
            gg_x.append(xx); gg_y.append(yy)
        elif bfj >= 2.0:
            sg_x.append(xx); sg_y.append(yy)
        elif xp >= 5.602:
            fp_x.append(xx); fp_y.append(yy)
        else:
            bg_x.append(xx); bg_y.append(yy)
        if gname in hl_labels:
            lbl_pts.append((gname, xx, yy, bfj, is_g or gname == "TTN"))

    if bg_x: ax.scatter(bg_x, bg_y, s=14, color="#475569", alpha=0.45, zorder=3)
    if fp_x: ax.scatter(fp_x, fp_y, s=28, color=C_CORAL, alpha=0.65, zorder=4)
    if gg_x: ax.scatter(gg_x, gg_y, s=46, color=C_CORAL, marker="D", edgecolors=FG_WHITE, linewidths=0.5, alpha=0.90, zorder=5)
    if sg_x: ax.scatter(sg_x, sg_y, s=54, color=C_EMERALD, edgecolors=FG_WHITE, linewidths=0.6, alpha=0.95, zorder=6)
    if ttn_pt:
        ax.scatter([ttn_pt[0]], [ttn_pt[1]], s=210, color=C_CORAL, marker="*", edgecolors=C_GOLD, linewidths=1.2, zorder=8)

    if show_lbls_p > 0.02:
        placed_boxes = []
        cand_offsets = [
            ( 0.22,  0.22), ( 0.24, -0.22), (-0.22,  0.24), (-0.22, -0.22),
            ( 0.52,  0.10), ( 0.52,  0.42), ( 0.52, -0.40), (-0.50,  0.38),
            ( 0.18,  0.54), ( 0.18, -0.52), ( 0.85,  0.26), ( 0.85, -0.26),
        ]
        ordered_lbls = sorted(lbl_pts, key=lambda r: (0 if r[0] == "TTN" else 1, -r[2], -r[1]))
        for gname, xx, yy, bfj, is_bad in ordered_lbls:
            col = C_CORAL if is_bad else C_GOLD
            txt = f"★ TTN ({bfj:+.2f})" if gname == "TTN" else gname
            tw = 0.105 * len(txt) + 0.08
            th = 0.27
            best_c = None
            best_pen = 1e18
            for dx, dy in cand_offsets:
                lx, ly = xx + dx, yy + dy
                ha = "left" if dx >= 0 else "right"
                bx0 = lx if ha == "left" else lx - tw
                bx1 = lx + tw if ha == "left" else lx
                by0, by1 = ly - th * 0.5, ly + th * 0.5
                pen = 0.0
                if bx0 < px0 + 0.06 or bx1 > px0 + pw - 0.06 or by0 < py0 + 0.06 or by1 > py0 + ph - 0.06:
                    pen += 1e5
                for ox0, ox1, oy0, oy1 in placed_boxes:
                    if not (bx1 < ox0 or bx0 > ox1 or by1 < oy0 or by0 > oy1):
                        pen += 2e4
                for _, qx, qy, _, _ in lbl_pts:
                    if bx0 - 0.05 <= qx <= bx1 + 0.05 and by0 - 0.05 <= qy <= by1 + 0.05:
                        pen += 4e3
                if is_bad and ly > sy(1.8):
                    pen += 50.0
                if gname == "TTN" and dx < 0:
                    pen += 80.0
                if (not is_bad) and ly < sy(2.0):
                    pen += 50.0
                pen += math.hypot(dx, dy)
                if pen < best_pen:
                    best_pen = pen
                    best_c = (lx, ly, ha, bx0, bx1, by0, by1)
            lx, ly, ha, bx0, bx1, by0, by1 = best_c
            placed_boxes.append((bx0, bx1, by0, by1))
            ax.plot([xx, lx], [yy, ly], color=col, lw=0.9, alpha=0.65 * show_lbls_p, zorder=8)
            ax.text(
                lx, ly, txt, fontsize=11.0, fontweight="bold", color=col, ha=ha, va="center", alpha=show_lbls_p,
                bbox=dict(boxstyle="round,pad=0.10", facecolor=BG_PANEL, edgecolor="none", alpha=0.78 * show_lbls_p),
                zorder=9
            )


def render_scene_5(t: float, beats: list[float], S: dict) -> bytes:
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    draw_header(ax, "PART 5  •  FREQUENTIST −log₁₀(p) MORPHING INTO BAYESIAN log₁₀(BF_JOINT)",
                "Zero Giant Genes Survive Across All 7 Cohorts — True Germline Drivers Emerge", ramp(t, 0.0, 0.7))

    morph_p = ramp(t, t1 + 0.2, t1 + 3.6)
    lbl_p   = ramp(t, t2 - 0.5, t2 + 1.0)

    _draw_morph_scatter(
        ax, 0.65, 0.75, 7.10, 6.50,
        "Crohn's Disease (CD, AF ≤ 10⁻³)  •  Giants: 7 → 0",
        S["cd_pts"], morph_p, lbl_p,
        {"TTN", "MUC16", "NOD2", "TNFRSF6B", "SBNO2", "CSF2RB", "RBCK1"}
    )
    _draw_morph_scatter(
        ax, 8.25, 0.75, 7.10, 6.50,
        "All Epilepsy (EPI, AF ≤ 10⁻³)  •  Giants: 10 → 0",
        S["ep_pts"], morph_p, lbl_p,
        {"TTN", "MUC16", "SCN1A", "DEPDC5", "SLC2A1", "SLC6A1", "STXBP1", "KCNA2"}
    )

    return fig_to_rgb(fig)


def _draw_4axis_bars(ax, x, y, w, bf_vals: tuple[float, float, float, float], max_scale: float, prog: float, alpha_a: float):
    """Draws 4 compact side-by-side color-coded meters: Int(α), pLoF(M1), AM(M2), Con(M3)."""
    if alpha_a <= 0.01:
        return
    specs = [
        ("Int α", bf_vals[0], C_CYAN),
        ("pLoF",  bf_vals[1], C_CORAL),
        ("AM",    bf_vals[2], C_GOLD),
        ("Con",   bf_vals[3], C_PURPLE),
    ]
    slot_w = w / 4.0
    max_v = max(bf_vals)
    for idx, (lbl, val, col) in enumerate(specs):
        sx = x + idx * slot_w
        is_top = (val == max_v and val >= 0.8) or (val >= 1.2)
        bar_x = sx + 0.04
        bar_w = slot_w - 0.16
        # Top mini label + signed value
        txt_col = col if is_top else FG_MUTED
        ax.text(bar_x, y + 0.135, lbl, fontsize=8.3, fontweight="bold", color=txt_col, va="center", ha="left", alpha=alpha_a, zorder=5)
        ax.text(bar_x + bar_w, y + 0.135, f"{val:+.2f}", fontsize=8.3, fontweight="bold" if is_top else "normal",
                color=txt_col, va="center", ha="right", alpha=alpha_a, zorder=5)
        # Track background
        ax.add_patch(FancyBboxPatch(
            (bar_x, y - 0.065), bar_w, 0.11, boxstyle="round,pad=0,rounding_size=0.035",
            facecolor="#1e293b", edgecolor=col if is_top else "none", linewidth=0.55 if is_top else 0.0,
            alpha=0.88 * alpha_a, zorder=4
        ))
        # Filled bar
        v_pos = max(0.0, val)
        fw = bar_w * min(v_pos / max_scale, 1.0) * prog
        if fw > 0.025:
            ax.add_patch(FancyBboxPatch(
                (bar_x, y - 0.065), fw, 0.11, boxstyle="round,pad=0,rounding_size=0.035",
                facecolor=col, edgecolor="none", alpha=(0.96 if is_top else 0.55) * alpha_a, zorder=5
            ))


def render_scene_6(t: float, beats: list[float], S: dict) -> bytes:
    """Scene 6: New IBD, Crohn's & UC Discoveries Beyond ibdseq.broadinstitute.org & Exact 4-Axis Drivers."""
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    draw_header(
        ax,
        "PART 6  •  NEW IBD DISCOVERIES BEYOND IBDSEQ.BROADINSTITUTE.ORG  (AF ≤ 10⁻³, log₁₀ BF ≥ 2)",
        "Four-Axis Driver Decomposition: Slopes of pLoF & AlphaMissense vs. Baseline Intercept",
        ramp(t, 0.0, 0.7),
    )

    a_intro = ramp(t, 0.3, 1.1)

    # Left Container: Slope of pLoF & Slope of AlphaMissense
    draw_card(ax, 0.55, 0.56, 7.25, 6.76, edge=C_CORAL if t >= t1 - 0.2 else "#334155", alpha=0.92 * a_intro)
    ax.text(0.86, 6.96, "Slopes of pLoF (β_LoF) & AlphaMissense (β_AM)", fontsize=14.4, fontweight="bold", color=C_GOLD, alpha=a_intro)
    ax.text(0.86, 6.62, "33.3% of clean IBD hits  •  Rescues genes diluted by benign missense in flat ibdseq burden", fontsize=9.8, color=FG_MUTED, alpha=a_intro)

    left_cards = [
        ("CSF2RB* • CD", "ibdseq p = 8.3e-4", "BF = +7.43", "Slope of pLoF", C_CORAL,
         "GM-CSF / IL-5 receptor β-chain  •  β_LoF = +0.68 isolates truncating hits",
         (0.92, 7.21, -0.25, -0.20), 7.5, 4.60, 0.0),
        ("TRIM4 • UC", "ibdseq p = 0.051", "BF = +2.33", "AM + pLoF Slopes", C_GOLD,
         "RING E3 ligase (RIG-I / inflammasome)  •  M5 = +3.30 (β_AM = +0.71, β_LoF = +0.57)",
         (-0.63, 0.88, 2.21, -0.12), 3.5, 2.70, 0.50),
        ("TESK2 • UC", "ibdseq p = 0.129", "BF = +2.11", "Slope of pLoF", C_CORAL,
         "Cofilin actin tight-junction kinase  •  β_LoF = +1.07 (16 pLoF OR = 4.0 vs 155 null)",
         (-0.73, 3.18, -0.84, -0.20), 3.5, 0.80, 1.00),
    ]
    for title_s, port_s, bfj_s, badge_s, badge_col, role_s, vals4, scale_m, yy, dly in left_cards:
        ca = ramp(t, t1 + dly, t1 + dly + 0.85)
        if ca > 0.01:
            draw_card(ax, 0.82, yy, 6.72, 1.72, edge=badge_col, fill=BG_CARD, alpha=0.93 * ca, lw=1.35, z=3)
            ax.text(1.04, yy + 1.40, title_s, fontsize=12.4, fontweight="bold", color=FG_WHITE, va="center", alpha=ca)
            ax.text(3.02, yy + 1.40, port_s, fontsize=9.6, fontweight="bold", color=C_CORAL, va="center", alpha=ca)
            ax.text(5.45, yy + 1.40, bfj_s, fontsize=10.8, fontweight="bold", color=C_EMERALD, ha="right", va="center", alpha=ca)
            draw_pill(ax, 7.34, yy + 1.40, badge_s, badge_col, fill_col="#172033", fs=8.7, alpha=ca, ha="right")
            ax.text(1.04, yy + 0.96, role_s, fontsize=9.6, color=FG_MUTED, va="center", alpha=ca)
            _draw_4axis_bars(ax, 1.04, yy + 0.30, 6.26, vals4, scale_m, ramp(t, t1 + dly + 0.25, t1 + dly + 1.25), ca)

    # Right Container: Baseline Intercept (α_g) — 66.7% of Clean IBD Hits
    draw_card(ax, 8.15, 0.56, 7.30, 6.76, edge=C_CYAN if t >= t2 - 0.2 else "#334155", alpha=0.92 * a_intro)
    ax.text(8.46, 6.96, "Baseline Intercept (α_g — 66.7% of Clean IBD Hits)", fontsize=14.4, fontweight="bold", color=C_CYAN, alpha=a_intro)
    ax.text(8.46, 6.62, "Two-equation pooling: Eq. 1 (age/sex/PC meta-β̂) + Eq. 2 (AN-stratified Beta-Binomial)", fontsize=9.8, color=FG_MUTED, alpha=a_intro)

    right_cards = [
        ("RBCK1 (HOIL-1) • CD", "ibdseq p = 7.7e-4", "BF = +2.63", "Baseline Intercept", C_CYAN,
         "LUBAC catalytic subunit downstream of NOD2–RIPK2  •  α̂ = +0.26 (53 meta + 155 BB)",
         (2.87, -0.17, -0.08, -0.14), 3.5, 4.60, 0.0),
        ("EPN2 (Epsin-2) • UC", "ibdseq p = 1.7e-5", "BF = +2.49", "Baseline Intercept", C_CYAN,
         "Notch clathrin adaptor for colonic goblet-cell mucus fate  •  α̂ = +0.33 (33 meta + 150 BB)",
         (2.82, -0.08, -0.65, -0.31), 3.5, 2.70, 0.50),
        ("IL10 • IBD", "ibdseq p = 2.6e-5", "BF = +2.43", "Baseline Intercept", C_CYAN,
         "Master mucosal anti-inflammatory cytokine  •  α̂ = +0.66 across Broad & UKBB strata",
         (2.59, 0.16, -0.18, -0.14), 3.5, 0.80, 1.00),
    ]
    for title_s, port_s, bfj_s, badge_s, badge_col, role_s, vals4, scale_m, yy, dly in right_cards:
        ca = ramp(t, t2 + dly, t2 + dly + 0.85)
        if ca > 0.01:
            draw_card(ax, 8.42, yy, 6.76, 1.72, edge=badge_col, fill=BG_CARD, alpha=0.93 * ca, lw=1.35, z=3)
            ax.text(8.64, yy + 1.40, title_s, fontsize=12.0, fontweight="bold", color=FG_WHITE, va="center", alpha=ca)
            ax.text(11.12, yy + 1.40, port_s, fontsize=9.4, fontweight="bold", color=C_CORAL, va="center", alpha=ca)
            ax.text(13.38, yy + 1.40, bfj_s, fontsize=10.6, fontweight="bold", color=C_EMERALD, ha="right", va="center", alpha=ca)
            draw_pill(ax, 14.98, yy + 1.40, badge_s, badge_col, fill_col="#172033", fs=8.5, alpha=ca, ha="right")
            ax.text(8.64, yy + 0.96, role_s, fontsize=9.5, color=FG_MUTED, va="center", alpha=ca)
            _draw_4axis_bars(ax, 8.64, yy + 0.30, 6.30, vals4, scale_m, ramp(t, t2 + dly + 0.25, t2 + dly + 1.25), ca)

    return fig_to_rgb(fig)


def render_scene_7(t: float, beats: list[float], S: dict) -> bytes:
    """Scene 7: New Epilepsy Discoveries Beyond epi25.broadinstitute.org (AF <= 0.001) & Exact 4-Axis Drivers."""
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    draw_header(
        ax,
        "PART 7  •  NEW EPILEPSY DISCOVERIES BEYOND EPI25.BROADINSTITUTE.ORG  (AF ≤ 10⁻³, log₁₀ BF ≥ 2)",
        "69.4% Slope-Driven: AlphaMissense, Constraint, pLoF & Syndrome-Specific Driver Shifts",
        ramp(t, 0.0, 0.7),
    )

    a_intro = ramp(t, 0.3, 1.1)

    # Left Container: AlphaMissense & Constraint Slopes (PTV-depleted channels & transporters)
    draw_card(ax, 0.55, 0.56, 7.35, 6.76, edge=C_GOLD if t >= t1 - 0.2 else "#334155", alpha=0.92 * a_intro)
    ax.text(0.86, 6.96, "Slopes of AlphaMissense (β_AM) & Constraint (β_con)", fontsize=14.0, fontweight="bold", color=C_GOLD, alpha=a_intro)
    ax.text(0.86, 6.62, "51.0% of clean Epi25 hits  •  Rescues essential channels & transporters lacking adult PTVs", fontsize=9.7, color=FG_MUTED, alpha=a_intro)

    left_epi = [
        ("SLC6A1 (GAT-1) • GGE", "p = 3.0e-6", "BF = +9.15", "Intercept + AM", C_CYAN,
         "Presynaptic GABA reuptake transporter (0 PTVs; α̂ = +1.03, β_AM = +0.72)",
         (5.12, 0.00, 5.01, 0.31), 5.5, 5.04, 0.0),
        ("SLC2A1 (GLUT1) • GGE", "p = 5.6e-5", "BF = +8.88", "AM + Con Slopes", C_GOLD,
         "Ketogenic-diet BBB glucose transporter (M6 = +8.67; β_AM = +1.23, β_con = +0.62)",
         (1.02, -0.01, 8.00, 2.77), 8.2, 3.58, 0.45),
        ("CACNA1A • GGE (vs DEE)", "p = 7.8e-3", "BF = +2.54", "Constraint Slope", C_PURPLE,
         "Cav2.1 Ca²⁺: Constraint Slope in GGE (M3 = +3.04) vs. AM Slope in DEE (M2 = +4.94, BF = +4.51)",
         (-0.65, 0.38, 0.70, 3.04), 3.5, 2.12, 0.90),
        ("KCNQ2 • DEE", "p = 0.034", "BF = +3.71", "AM + Con Slopes", C_GOLD,
         "Kv7.2 M-current K⁺ channel (M6 = +4.20); also KCNA2 (+3.15) & SCN8A (+2.50, AM+Con)",
         (0.00, -0.01, 3.99, 1.66), 4.5, 0.66, 1.35),
    ]
    for title_s, port_s, bfj_s, badge_s, badge_col, role_s, vals4, scale_m, yy, dly in left_epi:
        ca = ramp(t, t1 + dly, t1 + dly + 0.85)
        if ca > 0.01:
            draw_card(ax, 0.80, yy, 6.84, 1.32, edge=badge_col, fill=BG_CARD, alpha=0.93 * ca, lw=1.3, z=3)
            ax.text(1.00, yy + 1.07, title_s, fontsize=10.6, fontweight="bold", color=FG_WHITE, va="center", alpha=ca)
            ax.text(3.52, yy + 1.07, port_s, fontsize=8.9, fontweight="bold", color=C_CORAL, va="center", alpha=ca)
            ax.text(5.76, yy + 1.07, bfj_s, fontsize=9.6, fontweight="bold", color=C_EMERALD, ha="right", va="center", alpha=ca)
            draw_pill(ax, 7.46, yy + 1.07, badge_s, badge_col, fill_col="#172033", fs=8.0, alpha=ca, ha="right")
            ax.text(1.00, yy + 0.74, role_s, fontsize=8.6, color=FG_MUTED, va="center", alpha=ca)
            _draw_4axis_bars(ax, 1.00, yy + 0.24, 6.42, vals4, scale_m, ramp(t, t1 + dly + 0.25, t1 + dly + 1.2), ca)

    # Right Container: Unified pLoF + AM Synergy & Baseline Intercept Rescues
    draw_card(ax, 8.15, 0.56, 7.30, 6.76, edge=C_EMERALD if t >= t2 - 0.2 else "#334155", alpha=0.92 * a_intro)
    ax.text(8.46, 6.96, "pLoF Slope, Baseline Intercept & Multi-Axis Synergy", fontsize=14.0, fontweight="bold", color=C_EMERALD, alpha=a_intro)
    ax.text(8.46, 6.62, "Shared predictor θ_i unites split PTV & missense masks across synaptic regulators", fontsize=9.7, color=FG_MUTED, alpha=a_intro)

    right_epi = [
        ("STXBP1 • DEE", "p = 2.2e-5", "BF = +4.17", "AM + pLoF Slopes", C_GOLD,
         "Core SNARE vesicle fusion chaperone (M5 = +4.67 unites pLoF & missense; EPI +3.31)",
         (0.46, 0.61, 3.54, 0.41), 4.0, 5.04, 0.0),
        ("GRIK5 • GGE", "p = 1.1e-3", "BF = +3.74", "Baseline Intercept", C_CYAN,
         "High-affinity GluK5 kainate glutamate receptor (α̂ = +0.49 across 201 coding sites)",
         (3.44, 0.73, 0.27, -0.09), 4.0, 3.58, 0.45),
        ("LGI1 • NAFE", "p = 1.4e-5", "BF = +2.90", "pLoF + AM Slopes", C_CORAL,
         "Secreted lateral-temporal focal epilepsy ligand (M5 = +3.63; β_LoF = +1.05)",
         (0.19, 1.81, 1.53, 0.24), 3.0, 2.12, 0.90),
        ("NPY5R • DEE", "p = 0.244", "BF = +2.06", "pLoF + Intercept", C_CORAL,
         "Neuropeptide Y5 seizure-brake GPCR (α̂ = +0.67, β_LoF = +0.94); also NCAN (AM = +2.98)",
         (1.33, 1.57, -0.22, -0.14), 2.5, 0.66, 1.35),
    ]
    for title_s, port_s, bfj_s, badge_s, badge_col, role_s, vals4, scale_m, yy, dly in right_epi:
        ca = ramp(t, t2 + dly, t2 + dly + 0.85)
        if ca > 0.01:
            draw_card(ax, 8.40, yy, 6.80, 1.32, edge=badge_col, fill=BG_CARD, alpha=0.93 * ca, lw=1.3, z=3)
            ax.text(8.60, yy + 1.07, title_s, fontsize=10.8, fontweight="bold", color=FG_WHITE, va="center", alpha=ca)
            ax.text(11.02, yy + 1.07, port_s, fontsize=8.8, fontweight="bold", color=C_CORAL, va="center", alpha=ca)
            ax.text(13.28, yy + 1.07, bfj_s, fontsize=9.6, fontweight="bold", color=C_GOLD, ha="right", va="center", alpha=ca)
            draw_pill(ax, 15.02, yy + 1.07, badge_s, badge_col, fill_col="#172033", fs=8.0, alpha=ca, ha="right")
            ax.text(8.60, yy + 0.74, role_s, fontsize=8.8, color=FG_MUTED, va="center", alpha=ca)
            _draw_4axis_bars(ax, 8.60, yy + 0.24, 6.38, vals4, scale_m, ramp(t, t2 + dly + 0.25, t2 + dly + 1.2), ca)

    return fig_to_rgb(fig)


def render_scene_8(t: float, beats: list[float], S: dict) -> bytes:
    t1 = beats[0]
    fig, ax = new_canvas()
    draw_header(ax, "PART 8  •  BIOLOGICAL CONVERGENCE ACROSS log₁₀(BF_JOINT) ≥ 2, ≥ 3, ≥ 4",
                "Monotonic Pathway Fold-Enrichment Tightening Across IBD & Epilepsy (Unified AF ≤ 10⁻³)", ramp(t, 0.0, 0.7))

    a1 = ramp(t, 0.3, 1.2)
    draw_card(ax, 0.65, 0.85, 7.10, 6.35, edge=C_CYAN, alpha=0.92 * a1)
    ax.text(1.05, 6.70, "IBD, Crohn's & Ulcerative Colitis (AF ≤ 10⁻³)", fontsize=15.5, fontweight="bold", color=C_CYAN, alpha=a1)

    ibd_mods = [
        ("NOD2 – RBCK1 – CARD9 – IL10RA – IL10", "Innate LUBAC / Bacterial & IL-10 Sensing (20.0×–135×, FDR < 0.03)", C_GOLD,    5.82),
        ("CSF2RB – RPS6KA1 – SBNO2",             "GM-CSF / IL-5 & Defense Response Circuits (58.5× → 142× at BF ≥ 10³)", C_CYAN, 4.72),
        ("MST1R – PLCG1 – TESK2 – EPN2",         "MSP Epithelial Repair (40.5×, q = 0.002), Notch & Actin Barrier",    C_EMERALD, 3.62),
        ("DNMT3A – TET2 – ASXL1 – RUNX1",        "Myeloid Differentiation & Control CHIP (β_LoF < 0; 75.6×, q = 0.04)", C_PURPLE,  2.52),
    ]
    for genes_s, desc_s, col, yy in ibd_mods:
        ba = ramp(t, 0.6 + (5.82 - yy) * 0.25, 1.4 + (5.82 - yy) * 0.25)
        draw_card(ax, 1.0, yy - 0.42, 6.40, 0.86, edge=col, fill=BG_CARD, alpha=0.88 * ba, lw=1.4, z=3)
        ax.text(1.25, yy + 0.14, genes_s, fontsize=12.2, fontweight="bold", color=col, alpha=ba)
        ax.text(1.25, yy - 0.20, desc_s, fontsize=11.0, color=FG_WHITE, alpha=ba)

    ax.text(4.20, 1.32, "66.7% Baseline Intercept Driven  •  0 Giant Genes  •  IGLL5 Filtered", fontsize=11.8, fontweight="bold", color=C_EMERALD, ha="center", alpha=a1)

    a2 = ramp(t, t1, t1 + 1.1)
    if a2 > 0.01:
        draw_card(ax, 8.25, 0.85, 7.10, 6.35, edge=C_GOLD, alpha=0.92 * a2)
        ax.text(8.65, 6.70, "Epilepsy Syndromes: DEE, GGE, NAFE & EPI (AF ≤ 10⁻³)", fontsize=15.5, fontweight="bold", color=C_GOLD, alpha=a2)

        epi_mods = [
            ("DEE  •  Synaptic Vesicle & Dravet Channels", "SCN1A, STX1B, CACNA1A, STXBP1, KCNQ2  (271× at BF ≥ 10⁴, q = 6e-5)", C_CORAL,   5.82),
            ("GGE  •  GABAergic & Kainate Thalamocortical", "SLC6A1, GABRA1, GRIK5, CACNA1A  (177× GABA at BF ≥ 10³, q = 0.04)", C_CYAN,    4.72),
            ("EPI  •  Dravet, GABA Reuptake & BBB Fuel",   "SCN1A, SLC2A1, SLC6A1, STXBP1, KCNA2, SCN8A  (206×, q = 3e-4)",      C_EMERALD, 3.62),
            ("NAFE  •  mTORC1 & Focal Synaptic Ligand",    "DEPDC5, NPRL3, LGI1 (+2.90)  (367× TORC1 regulation at BF ≥ 10³)",   C_GOLD,    2.52),
        ]
        for title_s, desc_s, col, yy in epi_mods:
            ba = ramp(t, t1 + 0.4 + (5.82 - yy) * 0.25, t1 + 1.2 + (5.82 - yy) * 0.25)
            draw_card(ax, 8.60, yy - 0.42, 6.40, 0.86, edge=col, fill=BG_CARD, alpha=0.88 * ba, lw=1.4, z=3)
            ax.text(8.85, yy + 0.14, title_s, fontsize=12.2, fontweight="bold", color=col, alpha=ba)
            ax.text(8.85, yy - 0.20, desc_s, fontsize=10.8, color=FG_WHITE, alpha=ba)

        ax.text(11.80, 1.32, "69.4% Functional Slope Driven  •  Unified AF ≤ 10⁻³  •  Exact Biology", fontsize=11.8, fontweight="bold", color=C_GOLD, ha="center", alpha=a2)

    return fig_to_rgb(fig)


SCENE_RENDERERS = {
    1: render_scene_1,
    2: render_scene_2,
    3: render_scene_3,
    4: render_scene_4,
    5: render_scene_5,
    6: render_scene_6,
    7: render_scene_7,
    8: render_scene_8,
}

SCENE_CHAPTER_META = {
    1: ("Giant-Gene Paradox", "Singleton Firth drift & within-gene LD inflation"),
    2: ("Germline QC & LD Pruning", "Unified AF ≤ 0.001, IGLL5 filter & greedy |r| ≤ 0.05"),
    3: ("Two-Equation Likelihood", "4-axis linear predictor + Gaussian & Beta-Binomial"),
    4: ("Laplace BMA & 4-Axis Drivers", "Combined BF_joint & atomic driver decomposition"),
    5: ("Exome-Wide Calibration Morph", "All giant genes drop to null across all 7 cohorts"),
    6: ("IBD 4-Axis Discoveries", "pLoF/AM slopes vs. Baseline Intercept rescues"),
    7: ("Epilepsy 4-Axis Discoveries", "AM & Constraint slopes, syndrome shift & synergy"),
    8: ("Pathway Convergence", "Monotonic fold-enrichment across BF ≥ 2, 3, 4"),
}


def _render_frame_worker(args):
    sc_id, f_indices, fps, beats, stats_dict, mp4_part_path = args
    fn = SCENE_RENDERERS[sc_id]
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W_PX}x{H_PX}", "-r", str(fps), "-i", "-",
            "-an",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-video_track_timescale", "24000",
            "-threads", "1",
            mp4_part_path,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        for fi in f_indices:
            proc.stdin.write(fn(fi / float(fps), beats, stats_dict))
        proc.stdin.close()
    except Exception:
        proc.kill()
        raise
    stderr_out = proc.stderr.read()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg worker failed ({rc}): {stderr_out.decode('utf-8', 'replace')}")
    return mp4_part_path


def render_preview_frames(out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    S = load_live_summary_stats()
    # End-of-scene previews for scenes 3, 4, 6, 7, 8
    from PIL import Image
    for sc_id in [3, 4, 6, 7, 8]:
        beats = [8.0, 8.0, 8.0]
        raw = SCENE_RENDERERS[sc_id](22.0, beats, S)
        img = Image.frombytes("RGB", (W_PX, H_PX), raw)
        p = os.path.join(out_dir, f"preview_scene_{sc_id:02d}.png")
        img.save(p)
        print(f"Wrote preview {p}", flush=True)


def build_video():
    S = load_live_summary_stats()
    tmp = tempfile.mkdtemp(prefix="3b1b_vid_")
    n_scenes = len(SCENE_RENDERERS)
    print(f"Building {n_scenes}-scene 3Blue1Brown 4-Axis video in {tmp} ...", flush=True)

    ttn_uc_bf = S["ttn_uc"]["bfj"]
    ttn_ibd_bf = S["ttn_ibd"]["bfj"]
    ttn_epi_bf = S["ttn_epi"]["bfj"]

    # Spoken narration strictly avoids reading alphanumeric gene symbols out loud!
    scenes_script = [
        (1, [
            "Why does Titin, a giant muscle protein spanning three hundred and sixty-three exons and over eight thousand rare coding variants, appear highly significant in standard rare-variant association tests for both inflammatory bowel disease and epilepsy?",
            "Two statistical traps compound in large genes. First, in unbalanced case-control studies, small-sample Firth and pseudocount biases on ultra-rare singletons do not cancel out; summed across thousands of variants, tiny per-variant biases scale with the square root of gene length.",
            "Second, correlated coding variants in linkage disequilibrium above absolute r equals point zero five travel together on shared haplotypes, double-counting background noise and inflating false positives."
        ]),
        (2, [
            "To ensure clean germline inputs across both inflammatory bowel disease and epilepsy at a unified allele frequency cutoff of point zero zero one, we restrict one hundred percent of the analysis to protein-altering coding variants: predicted loss-of-function, missense, and inframe indels. Synonymous variants are excluded, and we explicitly filter out the immunoglobulin lambda-like locus on chromosome twenty-two due to B-cell somatic hypermutation and paralogous sequence misalignment.",
            "Next, within every gene, we construct the genotype correlation graph at absolute r above point zero five, rank coding variants by descending minor allele count, retain each independent anchor variant, and prune its correlated neighbors."
        ]),
        (3, [
            "Every independent coding variant i in gene g shares a single four-axis linear predictor, theta i, decomposing risk into a baseline gene intercept alpha g, plus three functional slopes: the slope of loss-of-function, the slope of AlphaMissense pathogenicity, and the slope of evolutionary constraint.",
            "First, for variants with single-variant meta-analysis estimates already adjusted for age, sex, and ancestry principal components, we model beta-hat directly with an exact Gaussian likelihood centered at the cohort inverse-variance mean.",
            "Second, for ultra-rare count-only variants, we model allele counts directly with a pseudocount-free Beta-Binomial likelihood. Singletons reduce identically to exact Bernoulli trials, cohort concentration phi captures multi-carrier overdispersion, and discrete sample-size strata calibrate sub-study exposure."
        ]),
        (4, [
            "To weigh evidence for each gene, we compute exact Laplace marginal likelihoods across all seven nested functional moderator subsets and three prior effect-size scales, while estimating the null between-gene intercept dispersion tau-zero by Empirical Bayes across the exome.",
            "Averaging equally across baseline-only, slope-only, and full models yields our combined omnibus Bayes factor—and decomposing each discovery across four atomic Bayes factors tells us explicitly whether each association is driven by the baseline intercept, the slope of loss-of-function, the slope of AlphaMissense, or the slope of evolutionary constraint."
        ]),
        (5, [
            "Now watch what happens across the entire exome when we transition from original minus log base ten p-values on the horizontal axis to our combined log base ten Bayes factor on the vertical axis.",
            f"Every single giant gene with fifteen hundred or more coding variants, including Titin and giant mucin proteins, drops straight into the null zone, with Titin at {ttn_uc_bf:+.2f} in ulcerative colitis, {ttn_ibd_bf:+.2f} in inflammatory bowel disease, and {ttn_epi_bf:+.2f} in epilepsy: zero giant genes survive across any cohort.",
            "Meanwhile, true germline drivers stand out clearly above the threshold across both inflammatory bowel disease and the epilepsies."
        ]),
        (6, [
            "Across inflammatory bowel disease at log base ten Bayes factor two or higher, our four-axis decomposition uncovers mucosal susceptibility genes missed by the Broad inflammatory bowel disease portal and pinpoints which parameter drives every single signal.",
            "On the left, one-third of clean germline discoveries are driven by functional slopes that overcome benign missense dilution. Both the granulocyte-macrophage colony-stimulating receptor beta-chain in Crohn's disease and a cofilin actin tight-junction kinase in ulcerative colitis are driven purely by the slope of loss-of-function, while a RING-finger E-three ubiquitin ligase that regulates innate viral and inflammasome signaling is powered jointly by the slope of AlphaMissense and the slope of loss-of-function.",
            "On the right, two-thirds of clean inflammatory bowel disease hits are driven primarily by the baseline intercept pooling our two likelihood equations: the linear ubiquitin catalytic subunit downstream of intracellular bacterial sensing in Crohn's disease, a clathrin Notch adaptor guiding colonic goblet-cell mucus fate in ulcerative colitis, and the master anti-inflammatory cytokine interleukin-ten itself."
        ]),
        (7, [
            "Across the epilepsies at unified allele frequency below point zero zero one, the four-axis architecture flips dramatically: nearly seventy percent of clean germline discoveries are driven by functional pathogenicity and constraint slopes rather than flat baseline burden.",
            "On the left, continuous slopes of AlphaMissense and evolutionary constraint rescue essential membrane proteins that lack adult truncating alleles. The presynaptic G-A-B-A reuptake transporter combines baseline intercept with an AlphaMissense slope, while the ketogenic-diet-responsive blood-brain barrier glucose transporter, alongside voltage-gated potassium and sodium channels, are powered jointly by AlphaMissense and constraint slopes. Remarkably, the presynaptic P-Q-type calcium channel switches primary driver by syndrome—from the slope of AlphaMissense in severe developmental encephalopathy to the slope of evolutionary constraint in generalized epilepsy.",
            "On the right, multi-axis synergy and baseline intercept pooling rescue synaptic regulators missed by split portal masks: the core vesicle fusion chaperone unites AlphaMissense and loss-of-function slopes, a high-affinity kainate glutamate receptor emerges through the baseline intercept, the secreted lateral-temporal focal epilepsy ligand combines loss-of-function and AlphaMissense slopes, alongside a perineuronal-net proteoglycan and an inhibitory neuropeptide receptor."
        ]),
        (8, [
            "Finally, stratifying pathway enrichment at combined log base ten Bayes factors above two, three, and four under our unified point zero zero one frequency cutoff reveals sharp monotonic fold-enrichment tightening. In inflammatory bowel disease, enrichments converge on macrophage-stimulating epithelial signaling at forty-fold, linear-ubiquitin antibacterial and interleukin-ten sensing, and actin barrier repair, while negative loss-of-function slopes cleanly separate age-related clonal hematopoiesis in controls.",
            "Across epilepsy syndromes, enrichments separate cleanly into synaptic vesicle cycling at two hundred and seventy-one fold and Dravet channelopathies in developmental encephalopathy, G-A-B-A receptor signaling at one hundred and seventy-seven fold plus blood-brain barrier transport in generalized epilepsy, and three hundred and sixty-seven fold enrichment of negative m-TORC one regulation alongside focal synaptic ligands in non-acquired focal epilepsy."
        ]),
    ]

    try:
        all_vid_parts = []
        all_scene_wavs = []
        scene_render_specs = []
        chapters = []
        cum_sec = 0.0

        for sc_id, subtexts in scenes_script:
            sub_wavs = []
            beat_durs = []
            for bi, txt in enumerate(subtexts):
                w_path = os.path.join(tmp, f"sc{sc_id}_b{bi}.wav")
                dur = synth_subbeat(txt, w_path, pad_after=0.32)
                sub_wavs.append(w_path)
                beat_durs.append(dur)

            sc_wav_raw = os.path.join(tmp, f"scene_{sc_id:02d}_raw.wav")
            lead_in = 0.22
            tot_dur = concat_wavs(sub_wavs, sc_wav_raw, lead_in=lead_in, tail_out=0.50)
            for sw in sub_wavs:
                if os.path.exists(sw):
                    os.remove(sw)

            beats_aligned = [lead_in + beat_durs[0]] + beat_durs[1:]
            n_frames = int(round(tot_dur * FPS))
            exact_dur = n_frames / float(FPS)
            sc_wav = os.path.join(tmp, f"scene_{sc_id:02d}.wav")
            subprocess.check_call([
                "ffmpeg", "-y", "-i", sc_wav_raw,
                "-af", f"apad,atrim=0:{exact_dur:.6f}",
                "-ar", "48000", "-ac", "2", sc_wav
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.remove(sc_wav_raw)
            all_scene_wavs.append(sc_wav)
            scene_render_specs.append((sc_id, n_frames, exact_dur, beats_aligned))
            t_start, t_end = cum_sec, cum_sec + exact_dur
            cum_sec = t_end
            ch_title, ch_sub = SCENE_CHAPTER_META[sc_id]
            chapters.append({
                "id": sc_id,
                "title": ch_title,
                "subtitle": ch_sub,
                "start_sec": round(t_start, 2),
                "end_sec": round(t_end, 2),
                "start_label": fmt_mmss(t_start),
                "end_label": fmt_mmss(t_end),
            })
            print(f"  [Audio {sc_id}/{n_scenes}] {fmt_mmss(t_start)} – {fmt_mmss(t_end)} ({exact_dur:.2f}s, {n_frames} frames)", flush=True)

        for sc_id, n_frames, exact_dur, beats_aligned in scene_render_specs:
            print(f"  [Video {sc_id}/{n_scenes}] streaming {n_frames} HD frames (1920x1080 @ {FPS}fps) to H.264...", flush=True)
            n_workers = 8
            chunks = np.array_split(np.arange(n_frames, dtype=int), n_workers)
            tasks = []
            for wi, ch in enumerate(chunks):
                if len(ch) == 0:
                    continue
                mp4_part = os.path.join(tmp, f"sc{sc_id:02d}_part{wi:02d}.mp4")
                all_vid_parts.append(mp4_part)
                tasks.append((sc_id, ch.tolist(), FPS, beats_aligned, S, mp4_part))

            with ProcessPoolExecutor(max_workers=n_workers) as pool:
                for _ in pool.map(_render_frame_worker, tasks):
                    pass

        vid_concat_txt = os.path.join(tmp, "vid_parts.txt")
        with open(vid_concat_txt, "w") as f:
            for mp in all_vid_parts:
                f.write(f"file '{mp}'\n")

        wav_concat_txt = os.path.join(tmp, "wav_parts.txt")
        with open(wav_concat_txt, "w") as f:
            for wp in all_scene_wavs:
                f.write(f"file '{wp}'\n")

        full_vid_mp4 = os.path.join(tmp, "full_vid.mp4")
        subprocess.check_call([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", vid_concat_txt,
            "-c", "copy", full_vid_mp4
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        full_aud_wav = os.path.join(tmp, "full_aud.wav")
        subprocess.check_call([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", wav_concat_txt,
            "-c", "copy", full_aud_wav
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        subprocess.check_call([
            "ffmpeg", "-y",
            "-i", full_vid_mp4,
            "-i", full_aud_wav,
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            OUT_MP4
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        os.makedirs(os.path.dirname(SITE_MP4), exist_ok=True)
        shutil.copy2(OUT_MP4, SITE_MP4)
        os.makedirs(os.path.dirname(CHAPTERS_JSON), exist_ok=True)
        with open(CHAPTERS_JSON, "w") as f:
            json.dump({"total_duration_sec": round(cum_sec, 2), "total_label": fmt_mmss(cum_sec), "chapters": chapters}, f, indent=2)

        final_dur = probe_duration(OUT_MP4)
        sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
        print(f"\nSUCCESS! Wrote {OUT_MP4} & {SITE_MP4} ({final_dur:.1f}s [{fmt_mmss(final_dur)}], {sz_mb:.2f} MB, 1920x1080 H.264 + AAC)", flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if "--preview" in sys.argv:
        render_preview_frames(f"{REPO_DIR}/_vid_preview")
    else:
        build_video()
