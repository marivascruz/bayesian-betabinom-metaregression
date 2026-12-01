#!/usr/bin/env python3
"""
3Blue1Brown-Style Mathematical Animation & Neural Voiceover Generator:
"Covariate-Informed Bayesian Beta-Binomial Meta-Regression for Rare Coding Variants"

Narrative arc:
  Part 1: The Meta-Regression Intuition — continuous functional severity vs. flat burden masks
  Part 2: Frequentist vs. Bayesian Meta-Regression — why Bayesian methodology is essential
  Part 3: The Two-Equation Framework — germline QC, greedy |r| <= 0.05 LD pruning, Gaussian + Beta-Binomial
  Part 4: Exact Laplace Evidence & Four-Axis Attribution — Occam's razor, BMA & atomic drivers
  Part 5: Frequentist vs. Bayesian Exome Calibration — live morph across real IBD & Epilepsy cohorts
  Part 6: IBD 4-Axis Discoveries Beyond ibdseq.broadinstitute.org
  Part 7: Epilepsy 4-Axis Discoveries Beyond epi25.broadinstitute.org (AF <= 0.001)
  Part 8: Biological Convergence Across log10(BF_joint) >= 2, >= 3, >= 4

Renders 1920x1080 (Full HD), 24 fps H.264 + AAC MP4 with sample-accurate sub-beat sync
to natural neural narration (`edge-tts` `en-US-AndrewNeural`), never speaking alphanumeric
gene symbols out loud while rendering exact symbols, parameters, and 4-axis meters visually.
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
C_CORAL   = "#FC6255"   # Slope of pLoF (M1) / Frequentist warnings
C_GOLD    = "#FACC15"   # Slope of AlphaMissense (M2)
C_PURPLE  = "#c084fc"   # Slope of Constraint (M3)
C_EMERALD = "#83C167"   # Bayesian calibration & discovery pass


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

    ibd1 = ibd[ibd["af_tag"] == "af001"].copy()
    epi1 = epi[epi["af_tag"] == "af001"].copy()

    # Load 4-axis JSON to color exome morph discoveries by primary driver!
    with open(f"{REPO_DIR}/public/data/discoveries_4axis.json") as f:
        disc_list = json.load(f)
    drv_lut = {(d["cohort"], d["gene"]): d["primary_key"] for d in disc_list}

    cd_sub = ibd1[ibd1["group"] == "CD"].copy()
    epi_sub = epi1[epi1["group"] == "EPI"].copy()

    def pack_cloud(sub, grp_tag, keep_names):
        sub = sub.copy()
        sub["xp"] = np.clip(sub["nl10_best4_post"].fillna(sub["nl10_best4_pre"]).fillna(0.0), 0.0, 30.0)
        sub["bfj"] = np.clip(sub["log10_BF_joint"], -2.5, 22.0)
        sub["giant"] = sub["n_variants"] >= 1500
        hl = sub[sub["gene_name"].isin(keep_names) | sub["giant"] | (sub["xp"] >= 5.6) | (sub["bfj"] >= 2.0)].copy()
        bg = sub[~sub.index.isin(hl.index)].iloc[::12].copy()
        pts_df = pd.concat([bg, hl], ignore_index=True)
        return [
            (
                str(r.gene_name),
                float(r.xp),
                float(r.bfj),
                bool(r.giant),
                drv_lut.get((grp_tag, str(r.gene_name)), "none"),
            )
            for r in pts_df.itertuples()
        ]

    cd_pts = pack_cloud(cd_sub, "CD", {"NOD2", "TNFRSF6B", "SBNO2", "CSF2RB", "RBCK1", "ATG4C", "DNMT3A"})
    ep_pts = pack_cloud(epi_sub, "EPI", {"SCN1A", "DEPDC5", "SLC2A1", "SLC6A1", "STXBP1", "GABRA1", "KCNA2", "NPRL3", "SCN8A"})

    return {
        "cd_pts": cd_pts,
        "ep_pts": ep_pts,
        "cd_orig_sig": int((cd_sub["nl10_best4_post"].fillna(cd_sub["nl10_best4_pre"]).fillna(0.0) >= 5.602).sum()),
        "cd_bf2": int((cd_sub["log10_BF_joint"] >= 2.0).sum()),
        "ep_orig_sig": int((epi_sub["nl10_best4_post"].fillna(epi_sub["nl10_best4_pre"]).fillna(0.0) >= 5.602).sum()),
        "ep_bf2": int((epi_sub["log10_BF_joint"] >= 2.0).sum()),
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
    fs = 19.2 if len(title) > 70 else (20.8 if len(title) > 62 else 23.0)
    ax.text(0.65, 8.44, step_tag, fontsize=12.6, fontweight="bold", color=C_CYAN, alpha=a, va="center")
    ax.text(0.65, 7.97, title, fontsize=fs, fontweight="bold", color=FG_WHITE, alpha=a, va="center")
    ax.plot([0.65, 15.35], [7.60, 7.60], color=GRID_COL, lw=1.4, alpha=a)


def fig_to_rgb(fig) -> bytes:
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba(), dtype=np.uint8)
    rgb = np.ascontiguousarray(buf[:, :, :3]).tobytes()
    plt.close(fig)
    return rgb


# =========================================================================
# SCENE 1: THE META-REGRESSION INTUITION (Continuous Severity vs Flat Burden)
# =========================================================================
def render_scene_1(t: float, beats: list[float], S: dict) -> bytes:
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    a0 = ramp(t, 0.0, 0.75)
    draw_header(
        ax,
        "PART 1  •  THE GENE-LEVEL META-REGRESSION INTUITION",
        "From Split Burden Masks to a Continuous Functional Dose-Response Model",
        a0,
    )

    # Deterministic illustrative variant cloud inside a single disease gene
    rng = np.random.default_rng(42)
    n_miss = 38
    x_miss = np.sort(rng.uniform(0.05, 4.45, n_miss))
    y_miss = 0.22 + 0.58 * x_miss + rng.normal(0.0, 0.36, n_miss)
    x_lof = np.array([4.78, 4.92, 5.05, 5.16])
    y_lof = np.array([2.55, 3.05, 2.82, 3.25])

    # LEFT CARD: Traditional Flat Burden Masks (Beat 1)
    a1 = ramp(t, 0.25, 1.25)
    if a1 > 0.01:
        draw_card(ax, 0.60, 2.30, 7.05, 5.02, edge="#475569", alpha=0.92 * a1)
        ax.text(0.95, 6.92, "Traditional Burden Tests: Hard Mask Splits", fontsize=15.0, fontweight="bold", color=C_CORAL, alpha=a1)
        ax.text(0.95, 6.54, "Collapses heterogeneous coding variants into flat binary buckets", fontsize=11.0, color=FG_MUTED, alpha=a1)

        px0, py0, pw, ph = 1.25, 3.18, 6.05, 3.05
        def sx1(v): return px0 + (v / 5.45) * pw
        def sy1(v): return py0 + ((v + 0.8) / 4.6) * ph

        ax.plot([px0, px0 + pw], [sy1(0.0), sy1(0.0)], color="#475569", ls=":", lw=1.1, alpha=a1)
        ax.plot([px0, px0 + pw], [py0, py0], color="#64748b", lw=1.2, alpha=a1)
        ax.plot([px0, px0], [py0, py0 + ph], color="#64748b", lw=1.2, alpha=a1)

        # Shaded arbitrary split buckets
        cut_x = sx1(2.2)
        lof_cut = sx1(4.60)
        ax.add_patch(FancyBboxPatch((px0, py0), lof_cut - px0, ph, boxstyle="square,pad=0", facecolor="#334155", edgecolor="none", alpha=0.14 * a1, zorder=2))
        ax.plot([cut_x, cut_x], [py0, py0 + ph], color=C_CORAL, ls="--", lw=1.4, alpha=0.8 * a1, zorder=3)
        ax.plot([lof_cut, lof_cut], [py0, py0 + ph], color=C_CORAL, ls="--", lw=1.4, alpha=0.8 * a1, zorder=3)

        # Flat mean line across all missense (diluted!)
        flat_mean = float(np.mean(y_miss))
        ax.plot([px0 + 0.05, lof_cut - 0.05], [sy1(flat_mean), sy1(flat_mean)], color=C_CORAL, lw=2.6, ls="-", alpha=0.9 * a1, zorder=5)
        ax.text(px0 + 0.15, sy1(flat_mean) + 0.22, "Flat missense average (diluted by benign sites)", fontsize=9.8, fontweight="bold", color=C_CORAL, alpha=a1)

        # Scatter points
        ax.scatter([sx1(v) for v in x_miss], [sy1(v) for v in y_miss], s=42, color="#94a3b8", alpha=0.72 * a1, edgecolors=BG_DARK, linewidths=0.5, zorder=4)
        ax.scatter([sx1(v) for v in x_lof], [sy1(v) for v in y_lof], s=58, color=C_CORAL, marker="s", alpha=0.88 * a1, edgecolors=FG_WHITE, linewidths=0.5, zorder=5)

        ax.text(px0 + (lof_cut - px0) * 0.5, py0 - 0.28, "Benign + Damaging Missense (Hard Cutoff)", fontsize=10.0, color=FG_MUTED, ha="center", va="center", alpha=a1)
        ax.text(lof_cut + (px0 + pw - lof_cut) * 0.5, py0 - 0.28, "pLoF", fontsize=10.0, fontweight="bold", color=C_CORAL, ha="center", va="center", alpha=a1)
        ax.text(0.88, py0 + ph * 0.5, "Variant Log-Odds", fontsize=10.5, color=FG_MUTED, rotation=90, va="center", ha="center", alpha=a1)

        ax.text(4.12, 2.50, "✕  Splits power across masks   •   Benign variants wash out signal", fontsize=10.4, fontweight="bold", color=C_CORAL, ha="center", alpha=a1)

    # RIGHT CARD: Continuous 4-Axis Meta-Regression (Beat 2)
    a2 = ramp(t, t1, t1 + 1.1)
    if a2 > 0.01:
        draw_card(ax, 8.05, 2.30, 7.35, 5.02, edge=C_GOLD, alpha=0.92 * a2)
        ax.text(8.40, 6.92, "Gene-Level Meta-Regression: Continuous Severity", fontsize=15.0, fontweight="bold", color=C_GOLD, alpha=a2)
        ax.text(8.40, 6.54, "Every coding variant informs one shared dose-response surface", fontsize=11.0, color=FG_MUTED, alpha=a2)

        px0, py0, pw, ph = 8.70, 3.18, 6.35, 3.05
        def sx2(v): return px0 + (v / 5.45) * pw
        def sy2(v): return py0 + ((v + 0.8) / 4.6) * ph

        ax.plot([px0, px0 + pw], [sy2(0.0), sy2(0.0)], color="#475569", ls=":", lw=1.1, alpha=a2)
        ax.plot([px0, px0 + pw], [py0, py0], color="#64748b", lw=1.2, alpha=a2)
        ax.plot([px0, px0], [py0, py0 + ph], color="#64748b", lw=1.2, alpha=a2)

        # Color-coded missense points by severity
        p_line = ramp(t, t1 + 0.4, t1 + 1.9)
        cols_m = [C_GOLD if xv > 2.2 else C_CYAN for xv in x_miss]
        ax.scatter([sx2(v) for v in x_miss], [sy2(v) for v in y_miss], s=48, c=cols_m, alpha=0.88 * a2, edgecolors=BG_DARK, linewidths=0.5, zorder=4)
        ax.scatter([sx2(v) for v in x_lof], [sy2(v) for v in y_lof], s=64, color=C_CORAL, marker="s", alpha=0.95 * a2, edgecolors=FG_WHITE, linewidths=0.6, zorder=5)

        # Animated baseline intercept α_g & rising slope β_AM / β_con
        x_end = 4.50 * p_line
        if x_end > 0.05:
            xs_l = np.linspace(0.0, x_end, 60)
            ys_l = 0.22 + 0.58 * xs_l
            ax.plot([sx2(v) for v in xs_l], [sy2(v) for v in ys_l], color=C_GOLD, lw=3.2, alpha=a2, zorder=6)
            ax.plot([sx2(0.0), sx2(x_end)], [sy2(0.22), sy2(0.22)], color=C_CYAN, ls="--", lw=1.5, alpha=0.75 * a2, zorder=5)
        ax.scatter([sx2(0.0)], [sy2(0.22)], s=70, color=C_CYAN, edgecolors=FG_WHITE, lw=1.0, alpha=a2, zorder=7)
        ax.text(sx2(0.14), sy2(0.22) - 0.26, "Baseline α_g", fontsize=10.2, fontweight="bold", color=C_CYAN, alpha=a2)

        if p_line > 0.7:
            a_lbl = ramp(t, t1 + 1.3, t1 + 2.0)
            ax.text(sx2(2.65), sy2(2.25), "Slope β_AM / β_con", fontsize=10.8, fontweight="bold", color=C_GOLD, rotation=24, alpha=a_lbl)
            # pLoF step indicator
            ax.plot([sx2(4.96), sx2(4.96)], [sy2(0.22), sy2(2.92)], color=C_CORAL, lw=2.4, alpha=a_lbl, zorder=6)
            ax.text(sx2(4.96), sy2(3.45), "+ β_LoF", fontsize=10.8, fontweight="bold", color=C_CORAL, ha="center", alpha=a_lbl)

        ax.text(px0 + pw * 0.44, py0 - 0.28, "Functional Severity  x_AM, x_con = −ln(1 − p)", fontsize=10.0, color=FG_MUTED, ha="center", va="center", alpha=a2)
        ax.text(sx2(4.96), py0 - 0.28, "pLoF", fontsize=10.0, fontweight="bold", color=C_CORAL, ha="center", va="center", alpha=a2)
        ax.text(11.72, 2.50, "✓  Jointly pools pLoF + continuous missense + constraint", fontsize=10.4, fontweight="bold", color=C_EMERALD, ha="center", alpha=a2)

    # BOTTOM SHARED EQUATION BAR (Beat 3)
    a3 = ramp(t, t2, t2 + 1.0)
    if a3 > 0.01:
        draw_card(ax, 0.60, 0.62, 14.80, 1.38, edge=C_CYAN, fill=BG_CARD, alpha=0.95 * a3)
        ax.text(
            8.0, 1.50,
            r"$\theta_i \;=\; \alpha_g \;+\; \beta_{\mathrm{LoF}}\,\mathrm{I}_{\mathrm{pLoF},i} \;+\; \beta_{\mathrm{AM}}\,x_{\mathrm{AM},i} \;+\; \beta_{\mathrm{con}}\,x_{\mathrm{con},i}$",
            fontsize=23.5, color=FG_WHITE, ha="center", va="center", alpha=a3,
        )
        pills = [
            (2.45, "Baseline Intercept (α_g)", C_CYAN),
            (6.00, "Slope of pLoF (β_LoF)", C_CORAL),
            (9.75, "Slope of AlphaMissense (β_AM)", C_GOLD),
            (13.55, "Slope of Constraint (β_con)", C_PURPLE),
        ]
        for bx, blbl, bcol in pills:
            draw_pill(ax, bx, 0.90, blbl, bcol, fill_col=BG_PANEL, fs=9.8, alpha=a3, ha="center", z=5)

    return fig_to_rgb(fig)


# =========================================================================
# SCENE 2: FREQUENTIST vs. BAYESIAN META-REGRESSION (Why Bayesian Is Essential)
# =========================================================================
def render_scene_2(t: float, beats: list[float], S: dict) -> bytes:
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    a0 = ramp(t, 0.0, 0.75)
    draw_header(
        ax,
        "PART 2  •  WHY BAYESIAN METHODOLOGY IS ESSENTIAL",
        "Frequentist vs. Bayesian Rare-Variant Meta-Regression: Three Structural Divides",
        a0,
    )

    # Left Column Header: Frequentist Meta-Regression
    a_f = ramp(t, 0.25, 1.1)
    draw_card(ax, 0.55, 0.62, 7.20, 6.70, edge=C_CORAL, alpha=0.92 * a_f)
    ax.text(0.90, 6.94, "Frequentist IVW / Firth Meta-Regression", fontsize=15.5, fontweight="bold", color=C_CORAL, alpha=a_f)
    ax.text(0.90, 6.58, "Summary-statistic point estimates & asymptotic Wald / score p-values", fontsize=10.6, color=FG_MUTED, alpha=a_f)

    # Right Column Header: Bayesian Beta-Binomial Meta-Regression
    a_b = ramp(t, t1, t1 + 1.0)
    draw_card(ax, 8.25, 0.62, 7.20, 6.70, edge=C_EMERALD if t >= t1 - 0.1 else "#334155", alpha=0.92 * a_f)
    ax.text(8.60, 6.94, "Bayesian Beta-Binomial Meta-Regression", fontsize=15.5, fontweight="bold", color=C_EMERALD, alpha=max(0.25, a_b))
    ax.text(8.60, 6.58, "Exact discrete counts, prior regularization & Laplace marginal likelihoods", fontsize=10.6, color=FG_MUTED, alpha=max(0.25, a_b))

    freq_rows = [
        (4.65, "1. Singleton Pseudocount Drift (+0.5 / Firth)",
         "Ultra-rare singletons (m = 1) have 0 case or 0 control alleles; adding\n"
         "pseudocounts under 1:5–1:12 imbalance creates directional bias E[ε] ≠ 0.",
         r"$Z_g \propto \sqrt{n_g}\,\mathbb{E}[\epsilon_{\mathrm{Firth}}]$   →   inflated false positives in large genes",
         0.35),
        (2.74, "2. Sparse-Class Separation & Model Selection",
         "When a gene has 0–3 pLoFs or collinear annotations, frequentist MLEs\n"
         "explode (β̂ → ±∞), and testing 7 subsets forces harsh Bonferroni penalties.",
         "Unstable Wald p-values  •  No principled averaging over M1–M7",
         0.95),
        (0.84, "3. Rigid Point Null (α_g = 0) & Ignored Dispersion",
         "Assumes zero background gene-to-gene heterogeneity and treats coupled\n"
         "coding haplotypes (|r| > 0.05) and sub-cohort clustering as pure binomial noise.",
         "Anti-conservative tail p-values across unrelated diseases",
         1.55),
    ]

    for yy, h_txt, desc_txt, math_txt, dly in freq_rows:
        ca = ramp(t, dly, dly + 0.85)
        if ca > 0.01:
            draw_card(ax, 0.84, yy, 6.62, 1.72, edge="#7f1d1d", fill=BG_CARD, alpha=0.93 * ca, lw=1.35, z=3)
            ax.text(1.08, yy + 1.40, h_txt, fontsize=12.0, fontweight="bold", color=C_CORAL, va="center", alpha=ca)
            ax.text(1.08, yy + 0.86, desc_txt, fontsize=9.8, color=FG_WHITE, va="center", alpha=ca)
            ax.text(1.08, yy + 0.28, math_txt, fontsize=10.4, fontweight="bold", color=C_GOLD, va="center", alpha=ca)

    bayes_rows = [
        (4.65, "1. Pseudocount-Free Exact Bernoulli Singletons",
         "Ultra-rare allele counts enter a Beta-Binomial likelihood directly.\n"
         "For m = 1, Beta-Binomial reduces identically to exact Bernoulli trials.",
         "Zero Firth drift  •  Calibrated across discrete (AN₁, AN₀) strata",
         0.0),
        (2.74, "2. Prior Shrinkage & Bayesian Model Averaging",
         "Gaussian priors β ~ N(0, σ²) guarantee a strictly concave posterior and\n"
         "finite MAP even with 0 pLoFs; Laplace BMA averages smoothly over M1–M7.",
         "Automatic Occam penalty  •  Direct 4-axis driver attribution",
         0.55),
        (0.84, "3. Empirical-Bayes Null τ₀² & Cohort Overdispersion φ_c",
         "Estimates background intercept variance τ₀² across the central 99% of\n"
         "genes, absorbs multi-carrier clustering via φ_c, and prunes |r| > 0.05.",
         "Calibrated null across all 7 IBD & Epilepsy exome cohorts",
         1.10),
    ]

    for yy, h_txt, desc_txt, math_txt, dly in bayes_rows:
        ca = ramp(t, t1 + dly, t1 + dly + 0.85)
        if ca > 0.01:
            draw_card(ax, 8.54, yy, 6.62, 1.72, edge="#14532d", fill=BG_CARD, alpha=0.93 * ca, lw=1.35, z=3)
            ax.text(8.78, yy + 1.40, h_txt, fontsize=12.0, fontweight="bold", color=C_EMERALD, va="center", alpha=ca)
            ax.text(8.78, yy + 0.86, desc_txt, fontsize=9.8, color=FG_WHITE, va="center", alpha=ca)
            ax.text(8.78, yy + 0.28, math_txt, fontsize=10.4, fontweight="bold", color=C_CYAN, va="center", alpha=ca)

    # Center VS badge arrows connecting rows on Beat 3
    a_vs = ramp(t, t2, t2 + 0.8)
    if a_vs > 0.01:
        for yy in [5.51, 3.60, 1.70]:
            ax.annotate(
                "", xy=(8.22, yy), xytext=(7.78, yy),
                arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.45", color=C_GOLD, lw=2.2, alpha=a_vs),
                zorder=6,
            )

    return fig_to_rgb(fig)


# =========================================================================
# SCENE 3: FRAMEWORK — GERMLINE QC, GREEDY LD PRUNING & TWO EQUATIONS
# =========================================================================
def render_scene_3(t: float, beats: list[float], S: dict) -> bytes:
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    draw_header(
        ax,
        "PART 3  •  THE TWO-EQUATION STATISTICAL FRAMEWORK",
        "Unified AF ≤ 0.001 Germline QC, Greedy |r| ≤ 0.05 Pruning & Two Exact Likelihoods",
        ramp(t, 0.0, 0.7),
    )

    # Top Architecture Strip: Germline QC + Greedy LD Pruning (Beat 1)
    a1 = ramp(t, 0.25, 1.1)
    draw_card(ax, 0.60, 5.20, 14.80, 2.15, edge=C_GOLD, alpha=0.92 * a1)
    ax.text(0.95, 6.96, "Stage 1: Clean Germline Coding QC (AF ≤ 0.001)",
            fontsize=14.0, fontweight="bold", color=C_GOLD, alpha=a1)

    # Left half of top strip: QC checklist
    qc_lines = [
        ("✓  Keep 100% protein-altering coding: pLoF, missense, inframe indels", C_EMERALD, 6.46),
        ("✕  Exclude synonymous & non-coding splice variants before calibration", C_CORAL, 6.02),
        ("✕  Filter IGLL5 (chr22q11.22): B-cell AID hypermutation & IGLL1 paralog", C_CORAL, 5.58),
    ]
    for txt, col, yy in qc_lines:
        ax.text(0.95, yy, txt, fontsize=10.8, fontweight="bold", color=col, alpha=a1)

    # Right half of top strip: Compact animated LD pruning diagram
    ax.plot([8.85, 8.85], [5.38, 7.15], color=GRID_COL, lw=1.2, alpha=a1)
    ax.text(9.18, 6.96, "MAC-Ordered Greedy |r| > 0.05 Pruning", fontsize=13.0, fontweight="bold", color=C_CYAN, alpha=a1)
    p_pr = ramp(t, 1.8, 3.8)
    nodes = [
        (10.05, 6.38, 190, "MAC 42", True),
        (9.45,  5.72,  90, "MAC 7",  False),
        (10.75, 5.72, 100, "MAC 11", False),
        (12.35, 6.40, 170, "MAC 19", True),
        (11.85, 5.72,  85, "MAC 4",  False),
        (13.05, 5.72,  80, "MAC 3",  False),
        (14.45, 6.18, 140, "MAC 9",  True),
    ]
    edges = [(0, 1), (0, 2), (1, 2), (3, 4), (3, 5)]
    for u, v in edges:
        ea = max(0.08, 1.0 - 0.88 * p_pr) * a1
        ax.plot([nodes[u][0], nodes[v][0]], [nodes[u][1], nodes[v][1]], color=C_CORAL, lw=2.0, ls="--" if p_pr > 0.5 else "-", alpha=ea, zorder=3)
    for nx, ny, sz, lbl, keep in nodes:
        na = (1.0 if keep else max(0.16, 1.0 - 0.82 * p_pr)) * a1
        col = C_CYAN if (keep and p_pr > 0.2) else (FG_WHITE if keep else C_CORAL)
        ax.scatter([nx], [ny], s=sz, color=col, alpha=na, edgecolors=FG_WHITE, lw=1.2, zorder=5)
        ax.text(nx, ny - 0.24, lbl, fontsize=8.4, fontweight="bold", color=col if keep else FG_MUTED, ha="center", va="top", alpha=na)

    # Bottom Left: Equation 1 (Beat 2)
    a2 = ramp(t, t1, t1 + 1.0)
    if a2 > 0.01:
        draw_card(ax, 0.60, 0.68, 7.15, 4.18, edge=C_CYAN, alpha=0.92 * a2)
        ax.text(0.98, 4.44, "Equation 1: Covariate-Adjusted Variants  (I_meta)", fontsize=14.8, fontweight="bold", color=C_CYAN, alpha=a2)
        ax.text(0.98, 4.06, "Converged single-variant meta-analysis adjusted for age, sex & ancestry PCs", fontsize=10.6, color=FG_MUTED, alpha=a2)
        ax.text(4.18, 3.24, r"$\hat{\beta}_{i,\mathrm{meta}} - \mu_{0,\mathrm{meta}} \;\sim\; \mathcal{N}\!\left(\theta_i,\; \lambda_{\mathrm{meta}}\,\hat{v}_{i,\mathrm{meta}}\right)$",
                fontsize=19.2, color=FG_WHITE, ha="center", va="center", alpha=a2)
        xg = np.linspace(1.6, 6.75, 160)
        yg = 1.32 + 1.25 * np.exp(-0.5 * ((xg - 4.18) / 0.72) ** 2)
        ax.plot(xg, yg, color=C_CYAN, lw=2.8, alpha=a2, zorder=4)
        ax.fill_between(xg, 1.32, yg, color=C_CYAN, alpha=0.16 * a2, zorder=3)
        ax.text(4.18, 0.96, "Centered at cohort IVW bulk mean μ₀  •  Robust MAD² dispersion floor λ_meta", fontsize=10.6, fontweight="bold", color=C_CYAN, ha="center", alpha=a2)

    # Bottom Right: Equation 2 (Beat 3)
    a3 = ramp(t, t2, t2 + 1.0)
    if a3 > 0.01:
        draw_card(ax, 8.25, 0.68, 7.15, 4.18, edge=C_EMERALD, alpha=0.92 * a3)
        ax.text(8.63, 4.44, "Equation 2: Ultra-Rare Allele Counts  (I_count)", fontsize=14.8, fontweight="bold", color=C_EMERALD, alpha=a3)
        ax.text(8.63, 4.06, "Exact discrete case/control counts — zero Firth or Jeffreys pseudocounts", fontsize=10.6, color=FG_MUTED, alpha=a3)
        ax.text(11.82, 3.30, r"$y_i \mid m_i \;\sim\; \mathrm{BetaBinomial}\!\left(m_i,\; \mathrm{logit}^{-1}(\eta_{0,s(i)} + \theta_i),\; \phi_c\right)$",
                fontsize=17.4, color=FG_WHITE, ha="center", va="center", alpha=a3)
        ax.text(11.82, 2.58, r"$\eta_{0,s(i)} = \ln\!\left(\frac{\mathrm{AN}_{1,i}}{\mathrm{AN}_{0,i}}\right) + d_0 + d_{\mathrm{strat}(i)}$",
                fontsize=16.4, color=C_GOLD, ha="center", va="center", alpha=a3)
        ax.text(8.63, 1.84, "•  Singletons (m = 1): Exact Bernoulli trial — zero pseudocount drift", fontsize=11.4, color=FG_WHITE, alpha=a3)
        ax.text(8.63, 1.40, "•  Multi-carrier (m ≥ 2): Concentration ϕ_c absorbs sub-cohort clustering", fontsize=11.4, color=FG_WHITE, alpha=a3)
        ax.text(8.63, 0.96, "•  Discrete (AN₁, AN₀) ridge strata calibrate multi-biobank sample sizes", fontsize=11.4, fontweight="bold", color=C_EMERALD, alpha=a3)

    return fig_to_rgb(fig)


# =========================================================================
# SCENE 4: BAYESIAN EVIDENCE — LAPLACE INTEGRAL, BMA & 4-AXIS ATTRIBUTION
# =========================================================================
def render_scene_4(t: float, beats: list[float], S: dict) -> bytes:
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    draw_header(
        ax,
        "PART 4  •  LAPLACE MARGINAL LIKELIHOODS & FOUR-AXIS ATTRIBUTION",
        "Bayesian Model Averaging, Occam Regularization & Exact Driver Decomposition",
        ramp(t, 0.0, 0.7),
    )

    # Top Left: Geometric Laplace Approximation Curve (Beat 1)
    a1 = ramp(t, 0.25, 1.1)
    if a1 > 0.01:
        draw_card(ax, 0.60, 4.18, 6.75, 3.16, edge=C_CYAN, alpha=0.92 * a1)
        ax.text(0.95, 6.96, "Exact Laplace Evidence Integral (Automatic Occam's Razor)", fontsize=13.2, fontweight="bold", color=C_CYAN, alpha=a1)

        px0, py0, pw, ph = 1.05, 5.15, 5.85, 1.50
        xs = np.linspace(-3.0, 3.0, 180)
        # Concave posterior density exp(-0.5*(x-0.6)^2/0.55^2) vs broader prior
        post_y = np.exp(-0.5 * ((xs - 0.55) / 0.52) ** 2)
        prior_y = 0.42 * np.exp(-0.5 * (xs / 1.45) ** 2)
        def sx(v): return px0 + ((v + 3.0) / 6.0) * pw
        def sy(v): return py0 + v * ph

        ax.plot([px0, px0 + pw], [py0, py0], color="#475569", lw=1.2, alpha=a1)
        ax.plot([sx(v) for v in xs], [sy(v) for v in prior_y], color=FG_MUTED, ls="--", lw=1.6, alpha=0.8 * a1)
        ax.fill_between([sx(v) for v in xs], py0, [sy(v) for v in post_y], color=C_CYAN, alpha=0.22 * a1)
        ax.plot([sx(v) for v in xs], [sy(v) for v in post_y], color=C_CYAN, lw=2.6, alpha=a1)
        ax.plot([sx(0.55), sx(0.55)], [py0, sy(1.0)], color=C_GOLD, ls=":", lw=1.6, alpha=a1)
        ax.scatter([sx(0.55)], [sy(1.0)], s=55, color=C_GOLD, zorder=6, alpha=a1)
        ax.text(sx(0.95), sy(0.88), "Unique MAP θ̂", fontsize=9.8, fontweight="bold", color=C_GOLD, alpha=a1)
        ax.text(sx(-2.70), sy(0.44), "Prior N(0, Σ₀)", fontsize=9.4, color=FG_MUTED, alpha=a1)
        ax.text(sx(1.25), sy(0.40), "H = −∇²L + Σ₀⁻¹", fontsize=9.4, color=C_CYAN, alpha=a1)

        ax.text(3.98, 4.58, r"$\ln p(\mathbf{D}_g \mid m, \sigma) = \mathcal{L}_g(\hat{\boldsymbol{\vartheta}}) - \frac{1}{2}\hat{\boldsymbol{\vartheta}}^\top\boldsymbol{\Sigma}_0^{-1}\hat{\boldsymbol{\vartheta}} - \frac{1}{2}\ln\det(\boldsymbol{\Sigma}_0\mathbf{H})$",
                fontsize=12.6, color=FG_WHITE, ha="center", va="center", alpha=a1)

    # Top Right: 7 Nested Moderator Subsets + Empirical-Bayes Null (Beat 2)
    a2 = ramp(t, t1, t1 + 1.0)
    if a2 > 0.01:
        draw_card(ax, 7.65, 4.18, 7.75, 3.16, edge=C_PURPLE, alpha=0.92 * a2)
        ax.text(8.00, 6.96, "7 Nested Moderator Subsets × 3 Prior Scales σ ∈ {0.25, 0.5, 1.0}", fontsize=13.2, fontweight="bold", color=C_PURPLE, alpha=a2)

        mods_r1 = [("M1: pLoF", C_CORAL), ("M2: AM", C_GOLD), ("M3: Constraint", C_PURPLE)]
        for idx, (lbl, col) in enumerate(mods_r1):
            mx = 8.00 + idx * 2.40
            draw_card(ax, mx, 5.95, 2.22, 0.70, edge=col, fill=BG_CARD, alpha=0.92 * a2, lw=1.4, z=3)
            ax.text(mx + 1.11, 6.30, lbl, fontsize=10.8, fontweight="bold", color=col, ha="center", va="center", alpha=a2)

        mods_r2 = [("M4: LoF+Con", "#94a3b8"), ("M5: AM+LoF", "#fb923c"), ("M6: AM+Con", "#a78bfa"), ("M7: All 3", C_EMERALD)]
        for idx, (lbl, col) in enumerate(mods_r2):
            mx = 8.00 + idx * 1.80
            draw_card(ax, mx, 5.10, 1.66, 0.64, edge=col, fill=BG_CARD, alpha=0.90 * a2, lw=1.3, z=3)
            ax.text(mx + 0.83, 5.42, lbl, fontsize=9.8, fontweight="bold", color=col, ha="center", va="center", alpha=a2)

        ax.text(11.52, 4.58, r"$\mathrm{Null}\;\mathcal{M}_{00}:\;\alpha_g \sim \mathcal{N}(0,\hat{\tau}_0^2),\;\boldsymbol{\beta}_g=\mathbf{0}\;\;\text{(EB }\hat{\tau}_0\text{ across central 99\%)}$",
                fontsize=12.6, color=FG_WHITE, ha="center", va="center", alpha=a2)

    # Bottom Full Card: Omnibus BF_joint + 4 Atomic Driver Boxes (Beat 3)
    a3 = ramp(t, t2, t2 + 1.0)
    if a3 > 0.01:
        draw_card(ax, 0.60, 0.62, 14.80, 3.24, edge=C_GOLD, alpha=0.93 * a3)
        ax.text(8.0, 3.46, "Combined Omnibus BF_joint  &  Explicit Four-Axis Driver Attribution", fontsize=16.0, fontweight="bold", color=C_GOLD, ha="center", alpha=a3)
        ax.text(8.0, 2.66, r"$\mathrm{BF}_{\mathrm{joint}} \;=\; \frac{1}{3}\,\mathrm{BF}_{\mathrm{intercept}} \;+\; \frac{1}{3}\,\mathrm{BF}_{\beta\text{-only}} \;+\; \frac{1}{3}\,\mathrm{BF}_{\mathrm{full}}$",
                fontsize=19.2, color=FG_WHITE, ha="center", va="center", alpha=a3)

        axes_4 = [
            (0.95,  "1. Baseline Intercept",     "log₁₀ BF_α   (α_g)",    C_CYAN),
            (4.55,  "2. Slope of pLoF",          "log₁₀ BF_M1  (β_LoF)",  C_CORAL),
            (8.15,  "3. Slope of AlphaMissense", "log₁₀ BF_M2  (β_AM)",   C_GOLD),
            (11.75, "4. Slope of Constraint",    "log₁₀ BF_M3  (β_con)",  C_PURPLE),
        ]
        for bx, t_top, t_sub, bcol in axes_4:
            draw_card(ax, bx, 0.94, 3.30, 1.12, edge=bcol, fill=BG_CARD, alpha=0.95 * a3, lw=1.4, z=3)
            ax.text(bx + 1.65, 1.70, t_top, fontsize=11.4, fontweight="bold", color=bcol, ha="center", va="center", alpha=a3)
            ax.text(bx + 1.65, 1.24, t_sub, fontsize=10.5, color=FG_MUTED, ha="center", va="center", alpha=a3)

    return fig_to_rgb(fig)


# =========================================================================
# SCENE 5: FREQUENTIST vs. BAYESIAN EXOME-WIDE CALIBRATION MORPH
# =========================================================================
def _draw_morph_scatter(ax, x0, y0, w, h, title, pts, morph_p, show_lbls_p, hl_labels, summary_pill):
    draw_card(ax, x0, y0, w, h, edge="#334155", alpha=0.92)
    ax.text(x0 + 0.32, y0 + h - 0.40, title, fontsize=14.4, fontweight="bold", color=FG_WHITE)
    if morph_p > 0.55:
        draw_pill(ax, x0 + w - 0.25, y0 + h - 0.40, summary_pill, C_EMERALD, fill_col=BG_CARD, fs=8.8, alpha=ramp(morph_p, 0.55, 0.95), ha="right")

    px0, py0 = x0 + 0.85, y0 + 0.72
    pw, ph = w - 1.18, h - 1.42
    x_max = 30.0
    y_min, y_max = -2.8, 22.5

    def sx(v): return px0 + (min(max(v, 0.0), x_max) / x_max) * pw
    def sy(v): return py0 + ((min(max(v, y_min), y_max) - y_min) / (y_max - y_min)) * ph

    if morph_p > 0.05:
        y_bf2 = sy(2.0)
        x_p56 = sx(5.602)
        ax.add_patch(FancyBboxPatch((px0, y_bf2), pw, py0 + ph - y_bf2, boxstyle="square,pad=0", facecolor=C_EMERALD, edgecolor="none", alpha=0.085 * morph_p, zorder=2))
        ax.add_patch(FancyBboxPatch((x_p56, py0), px0 + pw - x_p56, y_bf2 - py0, boxstyle="square,pad=0", facecolor=C_CORAL, edgecolor="none", alpha=0.085 * morph_p, zorder=2))
        ax.plot([px0, px0 + pw], [y_bf2, y_bf2], color=C_EMERALD, ls="--", lw=1.2, alpha=0.75 * morph_p, zorder=3)

    ax.plot([sx(5.602), sx(5.602)], [py0, py0 + ph], color="#64748b", ls="--", lw=1.1, alpha=0.7, zorder=3)
    ax.plot([px0, px0 + pw], [sy(0.0), sy(0.0)], color="#475569", ls=":", lw=1.0, alpha=0.8, zorder=3)
    ax.plot([px0, px0 + pw], [py0, py0], color="#64748b", lw=1.2, zorder=3)
    ax.plot([px0, px0], [py0, py0 + ph], color="#64748b", lw=1.2, zorder=3)

    for tk in [0, 10, 20, 30]:
        ax.text(sx(tk), py0 - 0.24, str(tk), fontsize=10.2, color=FG_MUTED, ha="center")
    for yk in [0, 2, 10, 20]:
        ax.text(px0 - 0.14, sy(yk), str(yk), fontsize=10.2, color=FG_MUTED, ha="right", va="center")

    ax.text(px0 + pw * 0.5, py0 - 0.50, "Frequentist Meta-Regression  −log₁₀(p)", fontsize=11.0, color=FG_MUTED, ha="center")
    ax.text(x0 + 0.22, py0 + ph * 0.5, "Bayesian  log₁₀(BF_joint)", fontsize=11.0, color=FG_MUTED, rotation=90, va="center", ha="center")

    drv_col_map = {"intercept": C_CYAN, "lof": C_CORAL, "am": C_GOLD, "con": C_PURPLE}

    bg_x, bg_y = [], []
    fp_x, fp_y = [], []
    gg_x, gg_y = [], []
    sg_x, sg_y, sg_c = [], [], []
    lbl_pts = []

    for gname, xp, bfj, is_g, pkey in pts:
        y_start = min(xp * 0.70, 20.5)
        yv = y_start * (1.0 - morph_p) + bfj * morph_p
        xx, yy = sx(xp), sy(yv)
        if is_g:
            gg_x.append(xx); gg_y.append(yy)
        elif bfj >= 2.0:
            sg_x.append(xx); sg_y.append(yy); sg_c.append(drv_col_map.get(pkey, C_EMERALD))
        elif xp >= 5.602:
            fp_x.append(xx); fp_y.append(yy)
        else:
            bg_x.append(xx); bg_y.append(yy)
        if gname in hl_labels:
            lbl_pts.append((gname, xx, yy, bfj, drv_col_map.get(pkey, C_GOLD)))

    if bg_x: ax.scatter(bg_x, bg_y, s=14, color="#475569", alpha=0.45, zorder=3)
    if fp_x: ax.scatter(fp_x, fp_y, s=28, color=C_CORAL, alpha=0.60, zorder=4)
    if gg_x: ax.scatter(gg_x, gg_y, s=46, color=C_CORAL, marker="D", edgecolors=FG_WHITE, linewidths=0.5, alpha=0.88, zorder=5)
    if sg_x: ax.scatter(sg_x, sg_y, s=60, c=sg_c, edgecolors=FG_WHITE, linewidths=0.65, alpha=0.96, zorder=6)

    if show_lbls_p > 0.02:
        placed_boxes = []
        cand_offsets = [
            ( 0.22,  0.22), ( 0.24, -0.22), (-0.22,  0.24), (-0.22, -0.22),
            ( 0.52,  0.10), ( 0.52,  0.42), ( 0.52, -0.40), (-0.50,  0.38),
            ( 0.18,  0.54), ( 0.18, -0.52), ( 0.85,  0.26), ( 0.85, -0.26),
        ]
        ordered_lbls = sorted(lbl_pts, key=lambda r: (-r[2], -r[1]))
        for gname, xx, yy, bfj, col in ordered_lbls:
            tw = 0.105 * len(gname) + 0.08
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
                if ly < sy(2.2):
                    pen += 8e3
                pen += math.hypot(dx, dy)
                if pen < best_pen:
                    best_pen = pen
                    best_c = (lx, ly, ha, bx0, bx1, by0, by1)
            lx, ly, ha, bx0, bx1, by0, by1 = best_c
            placed_boxes.append((bx0, bx1, by0, by1))
            ax.plot([xx, lx], [yy, ly], color=col, lw=0.9, alpha=0.65 * show_lbls_p, zorder=8)
            ax.text(
                lx, ly, gname, fontsize=10.8, fontweight="bold", color=col, ha=ha, va="center", alpha=show_lbls_p,
                bbox=dict(boxstyle="round,pad=0.10", facecolor=BG_PANEL, edgecolor="none", alpha=0.80 * show_lbls_p),
                zorder=9
            )

    if morph_p > 0.65:
        a_zn = ramp(morph_p, 0.65, 1.0)
        ax.text(px0 + pw - 0.12, sy(-2.15), "Frequentist FP & large-gene inflation → collapsed to null",
                fontsize=9.2, fontweight="bold", color=C_CORAL, ha="right", alpha=a_zn,
                bbox=dict(boxstyle="round,pad=0.12", facecolor=BG_PANEL, edgecolor="none", alpha=0.72 * a_zn),
                zorder=10)


def render_scene_5(t: float, beats: list[float], S: dict) -> bytes:
    t1, t2 = beats[0], beats[0] + beats[1]
    fig, ax = new_canvas()
    draw_header(
        ax,
        "PART 5  •  FREQUENTIST vs. BAYESIAN EXOME-WIDE CALIBRATION  (AF ≤ 10⁻³)",
        "Empirical Comparison: Collapsing Frequentist Inflation While Isolating True Drivers",
        ramp(t, 0.0, 0.7),
    )

    morph_p = ramp(t, t1 + 0.2, t1 + 3.4)
    lbl_p   = ramp(t, t2 - 0.5, t2 + 1.0)

    _draw_morph_scatter(
        ax, 0.60, 1.08, 7.15, 6.22,
        "Crohn's Disease (CD)",
        S["cd_pts"], morph_p, lbl_p,
        {"NOD2", "TNFRSF6B", "SBNO2", "CSF2RB", "RBCK1", "ATG4C"},
        f"Freq {S['cd_orig_sig']} → Bayes {S['cd_bf2']}  |  0 Giants",
    )
    _draw_morph_scatter(
        ax, 8.25, 1.08, 7.15, 6.22,
        "All Epilepsy (EPI)",
        S["ep_pts"], morph_p, lbl_p,
        {"SCN1A", "DEPDC5", "SLC2A1", "SLC6A1", "STXBP1", "KCNA2", "GABRA1"},
        f"Freq {S['ep_orig_sig']} → Bayes {S['ep_bf2']}  |  0 Giants",
    )

    # Clean bottom 4-axis legend strip
    a_leg = ramp(t, 0.4, 1.2)
    legend_items = [
        (1.65, "● Baseline Intercept (α_g)", C_CYAN),
        (4.80, "● Slope of pLoF (β_LoF)", C_CORAL),
        (7.70, "● Slope of AM (β_AM)", C_GOLD),
        (10.55, "● Slope of Constraint (β_con)", C_PURPLE),
        (13.95, "◆ Large Coding Genes (0 / 71 Survive)", "#fb7185"),
    ]
    for lx, ltxt, lcol in legend_items:
        ax.text(lx, 0.65, ltxt, fontsize=10.6, fontweight="bold", color=lcol, ha="center", va="center", alpha=a_leg)

    return fig_to_rgb(fig)


# =========================================================================
# SCENES 6–8: FOUR-AXIS DISCOVERIES & PATHWAY CONVERGENCE
# =========================================================================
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
        txt_col = col if is_top else FG_MUTED
        ax.text(bar_x, y + 0.135, lbl, fontsize=8.3, fontweight="bold", color=txt_col, va="center", ha="left", alpha=alpha_a, zorder=5)
        ax.text(bar_x + bar_w, y + 0.135, f"{val:+.2f}", fontsize=8.3, fontweight="bold" if is_top else "normal",
                color=txt_col, va="center", ha="right", alpha=alpha_a, zorder=5)
        ax.add_patch(FancyBboxPatch(
            (bar_x, y - 0.065), bar_w, 0.11, boxstyle="round,pad=0,rounding_size=0.035",
            facecolor="#1e293b", edgecolor=col if is_top else "none", linewidth=0.55 if is_top else 0.0,
            alpha=0.88 * alpha_a, zorder=4
        ))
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
    draw_header(
        ax,
        "PART 8  •  BIOLOGICAL CONVERGENCE ACROSS log₁₀(BF_JOINT) ≥ 2, ≥ 3, ≥ 4",
        "Monotonic Pathway Fold-Enrichment Tightening Across IBD & Epilepsy (Unified AF ≤ 10⁻³)",
        ramp(t, 0.0, 0.7),
    )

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
    1: ("Meta-Regression Intuition", "Continuous functional severity vs. split burden masks"),
    2: ("Why Bayesian > Frequentist", "Pseudocount drift, sparse MLEs & null heterogeneity"),
    3: ("Two-Equation Framework", "AF ≤ 0.001 QC, greedy |r| ≤ 0.05 & Gaussian + Beta-Binomial"),
    4: ("Laplace BMA & 4-Axis Drivers", "Occam regularization, BF_joint & atomic driver axes"),
    5: ("Frequentist vs. Bayesian Calibration", "Live exome-wide morph across IBD & Epilepsy"),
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
    from PIL import Image
    for sc_id in [1, 2, 3, 4, 5]:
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
    print(f"Building {n_scenes}-scene 3Blue1Brown Bayesian Meta-Regression video in {tmp} ...", flush=True)

    # Spoken narration strictly avoids reading alphanumeric gene symbols out loud!
    scenes_script = [
        (1, [
            "In rare-variant exome sequencing, every protein-coding gene carries dozens to thousands of rare alleles—most benign, a few severely damaging. Standard gene-burden tests force hard binary cutoffs, splitting truncating alleles from missense variants and averaging pathogenic mutations together with neutral background noise.",
            "Gene-level meta-regression offers a far cleaner geometry. Instead of collapsing variants into separate flat buckets, we model each coding variant's log-odds effect as a smooth function of its biological severity—rising along AlphaMissense pathogenicity and evolutionary constraint, while adding a shared step for predicted loss-of-function.",
            "That puts every rare variant in a gene onto a single four-axis linear predictor: a baseline gene intercept alpha g, plus three functional slopes for loss-of-function, AlphaMissense severity, and evolutionary constraint."
        ]),
        (2, [
            "So why not just fit that meta-regression with standard frequentist inverse-variance weighting? Because rare-variant exomes break frequentist meta-regression in three fundamental ways. First, ultra-rare singletons have zero case or control counts, so frequentist pipelines rely on Firth or half-count pseudocounts; under heavy case-control imbalance, tiny per-singleton biases fail to cancel and grow with the square root of gene length. Second, when a gene has zero or only a few truncating carriers, unconstrained frequentist maximum-likelihood slopes can diverge, while testing seven combinations of moderators forces conservative multiple-testing penalties. Third, asymptotic null tests ignore real exome-wide background variance and correlated haplotypes.",
            "Bayesian methodology solves all three structural flaws in one coherent framework. Ultra-rare allele counts enter an exact, pseudocount-free Beta-Binomial likelihood where singletons reduce identically to Bernoulli trials. Gaussian priors regularize every slope so sparse variant classes never diverge, while Empirical Bayes learns the true exome-wide null intercept dispersion directly from the data.",
            "Instead of picking one fragile frequentist model or paying a harsh Bonferroni tax, Bayesian model averaging integrates smoothly across every moderator subset—delivering calibrated evidence and clean driver attribution."
        ]),
        (3, [
            "Here is the complete framework operating at a unified allele frequency cutoff of point zero zero one across both inflammatory bowel disease and epilepsy. We restrict one hundred percent of variants to protein-altering coding consequences—loss-of-function, missense, and inframe indels—exclude synonymous sites, filter out the immunoglobulin lambda-like locus on chromosome twenty-two for B-cell somatic hypermutation and paralogous misalignment, and greedily prune correlated coding variants above absolute r equals point zero five within each gene.",
            "Independent variants then partition disjointly into two exact likelihood equations sharing the same four-axis predictor. Equation one models variants with converged single-variant meta-analysis estimates—preserving full adjustments for age, sex, and ancestry principal components—using a centered Gaussian likelihood with a robust dispersion floor.",
            "Equation two models ultra-rare count-only variants directly with a pseudocount-free Beta-Binomial likelihood calibrated across discrete sample-size exposure strata. Singletons have zero Firth bias, while a cohort concentration parameter phi absorbs subtle multi-carrier overdispersion."
        ]),
        (4, [
            "To turn this two-equation likelihood into gene-level evidence, we compute exact Laplace marginal likelihoods. Because Gaussian priors make the composite log-posterior strictly concave, damped Newton-Raphson finds the unique maximum a posteriori estimate and its local curvature matrix, automatically applying Occam's razor to penalize unsupported slopes.",
            "We evaluate all seven nested subsets of loss-of-function, AlphaMissense, and constraint across three prior effect-size scales, comparing each model against an Empirical-Bayes background null whose intercept dispersion tau-zero is estimated across the central ninety-nine percent of the exome.",
            "Averaging equally across baseline-only, slope-only, and full models yields our combined omnibus Bayes factor—and decomposing each discovery into four atomic Bayes factors tells us explicitly whether the signal is driven by the baseline intercept, the slope of loss-of-function, the slope of AlphaMissense, or the slope of evolutionary constraint."
        ]),
        (5, [
            "Now compare frequentist meta-regression on the horizontal axis directly against our Bayesian Beta-Binomial meta-regression on the vertical axis across real Crohn's disease and epilepsy exomes.",
            "Watch what happens as we morph from frequentist minus log-ten p-values into Bayesian log-ten joint Bayes factors. Hundreds of frequentist false positives—including every single giant coding gene across all seven cohorts—collapse straight into the null zone.",
            "Meanwhile, one hundred and sixteen calibrated gene-cohort discoveries emerge cleanly above the threshold, color-coded right here by whether they are driven by baseline intercept, loss-of-function slope, AlphaMissense slope, or constraint slope."
        ]),
        (6, [
            "Diving into the inflammatory bowel disease findings at log base ten Bayes factor two or higher, our four-axis decomposition uncovers mucosal susceptibility genes missed by the Broad inflammatory bowel disease portal and pinpoints which parameter drives every single signal.",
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
