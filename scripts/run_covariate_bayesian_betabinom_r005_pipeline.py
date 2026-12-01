#!/usr/bin/env python3
"""
Minimal 2-Equation Covariate-Informed Bayesian Beta-Binomial Meta-Regression Pipeline
with Stringent Greedy Within-Gene LD Pruning (|r| > 0.05) Across All 7 Cohorts:
  1. IBD (QC-passed): CD, UC, IBD  [AF <= 0.001 & AF <= 0.0001]
  2. Epilepsy (Epi25): EPI, DEE, GGE, NAFE  [AF <= 0.0001 & AF <= 0.001]

Input QC & Filtering:
  - Strictly coding variants (`pLoF`, `missense`, `inframe`; synonymous variants 100% excluded).
  - Greedy MAC-ranked within-gene LD pruning at `|r| > 0.05` (streaming chr1..chrX LD tarballs
    ephemerally via /tmp with 0 B retained on local disk).
  - Explicit exclusion of `IGLL5` (`SHM_PARALOG_EXCLUSION_GENES = {"IGLL5"}`) due to B-cell
    AID-mediated somatic hypermutation in blood/LCL DNA and >99% exon 2-3 sequence homology
    paralog misalignment with `IGLL1` / `IGL` light-chain segments on chr22q11.22.

Minimal 2-Equation Non-Overlapping Likelihood:
  - Equation 1 (Covariate-Adjusted Meta-Analyzed Variants, `used_firth_fallback == False`):
      Exact Gaussian log-likelihood centered at bulk cohort IVW mean `mu_meta` with variance
      `lam_meta * var_hybrid` (adjusting for age, sex, ancestry PCs, and study strata).
  - Equation 2 (Ultra-Rare Count-Only Fallback Variants, `used_firth_fallback == True`):
      Exact pseudocount-free Beta-Binomial allele-count log-likelihood with global Newton shift
      `d0`, Empirical-Bayes discrete `(round(10 ln AN_case), round(10 ln AN_ctrl))` sub-study
      exposure strata `d_strat`, and cohort overdispersion concentration `phi_c`.
  - Outputs exact Laplace-integrated Bayes Factors (log10 scale) for:
      1. Non-zero moderator slopes (`log10_BF_beta_BMA`, `log10_BF_beta_M1..M7`)
      2. Non-zero gene-level directional intercept (`log10_BF_intercept`, vs. EB null `tau0`)
      3. Combined omnibus model (`log10_BF_joint`)
"""
import os
import sys
import json
import math
import time
import shutil
import tarfile
import subprocess
import collections
import importlib.util
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy.special import gammaln, digamma, polygamma, expit, logsumexp
from scipy.optimize import minimize_scalar

IBD_DIR = "/Users/bonanza/.gemini/antigravity/scratch/ibd-unified-metaregression"
EPI_DIR = "/Users/bonanza/.gemini/antigravity/scratch/epi25-unified-metaregression"

IBD_OUT_DIR = f"{IBD_DIR}/results/bayesian_betabinom_r005"
EPI_OUT_DIR = f"{EPI_DIR}/results/bayesian_betabinom_r005"
os.makedirs(IBD_OUT_DIR, exist_ok=True)
os.makedirs(EPI_OUT_DIR, exist_ok=True)

FOLDER_ID = "1yf1TlzIn61nREJmxS72K4B9QdLHFDdFH"
TMP_DIR = "/tmp/ephemeral_ld_r005_bbb"
R_THRESH = 0.05  # Prune |r| > 0.05
SHM_PARALOG_EXCLUSION_GENES = {"IGLL5"}  # Excluded due to B-cell AID somatic hypermutation & IGLL1 paralog misalignment

MOD_SPECS = [
    ("M1_LoF_only", (2,)),
    ("M2_AM_only", (1,)),
    ("M3_Constraint_only", (0,)),
    ("M4_LoF_Constraint", (0, 2)),
    ("M5_AM_LoF", (1, 2)),
    ("M6_AM_Constraint", (0, 1)),
    ("M7_AM_LoF_Constraint", (0, 1, 2)),
]
PRIOR_SCALES = (0.25, 0.50, 1.00)


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ld_r02 = load_mod("ld_r02", f"{IBD_DIR}/scripts/run_greedy_ld_pruned_ibd_and_epi25.py")


def get_target_variant_universe() -> set:
    """Load strictly non-synonymous coding variants (missense / inframe / pLoF; synonymous 100% excluded)."""
    t0 = time.time()
    ibd_df = pd.read_parquet(
        f"{IBD_DIR}/data/ibd_merged_variants.parquet",
        columns=["variantID", "consequence"],
        filters=[("af_pooled", "<=", 0.001)],
    )
    for c in ["variantID", "consequence"]:
        if hasattr(ibd_df[c], "cat"):
            ibd_df[c] = ibd_df[c].astype(str)
    ibd_v = ibd_df[~ibd_df["consequence"].isin(["synonymous_variant", "splice_region_variant"])]["variantID"].unique()
    del ibd_df

    epi_df = pd.read_parquet(
        f"{EPI_DIR}/data/epi25_merged_variants.parquet",
        columns=["variantID", "consequence"],
        filters=[("af_pooled", "<=", 0.001)],
    )
    for c in ["variantID", "consequence"]:
        if hasattr(epi_df[c], "cat"):
            epi_df[c] = epi_df[c].astype(str)
    epi_v = epi_df[epi_df["consequence"] != "synonymous"]["variantID"].unique()
    del epi_df

    u = set(ibd_v) | set(epi_v)
    print(f"Loaded strictly coding (missense/pLoF, synonymous excluded) universe: {len(u):,} unique variantIDs in {time.time()-t0:.1f}s", flush=True)
    return u


def build_ephemeral_r005_gt_adjacency(target_vids: set) -> dict:
    """Stream chr1..chrX LD tarballs, extract |r| > 0.05 edges on target_vids, delete every tarball immediately."""
    t0 = time.time()
    os.makedirs(TMP_DIR, exist_ok=True)
    adj = collections.defaultdict(set)
    try:
        env = os.environ.copy()
        env["AGY_ACCOUNT"] = "mrivas@stanford.edu"
        out = subprocess.check_output(["gdrive", "readonly", "ls", FOLDER_ID, "--max", "50", "--json"], text=True, env=env)
        tars = [x for x in json.loads(out) if x["name"].endswith(".tar.gz")]
        tars.sort(key=lambda x: int(x.get("size", 0)))

        def dl_one(item):
            p = os.path.join(TMP_DIR, item["name"])
            for _ in range(4):
                try:
                    subprocess.check_call(["gdrive", "readonly", "download", item["id"], "--out", p], env=env)
                    if os.path.exists(p) and os.path.getsize(p) > 0:
                        return p
                except Exception:
                    time.sleep(2)
            raise RuntimeError(f"Download failed for {item['name']}")

        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = {}
            for k in range(min(2, len(tars))):
                futs[k] = pool.submit(dl_one, tars[k])

            for idx, item in enumerate(tars):
                tar_path = futs.pop(idx).result()
                if idx + 2 < len(tars):
                    futs[idx + 2] = pool.submit(dl_one, tars[idx + 2])

                vs, bs = {}, {}
                with np.errstate(invalid="ignore"), tarfile.open(tar_path, "r:gz") as tf:
                    for m in tf:
                        if not m.isfile():
                            continue
                        bn = m.name.split("/")[-1]
                        if bn.endswith(".unphased.vcor1.bin.vars"):
                            gk = bn[: -len(".unphased.vcor1.bin.vars")]
                            vs[gk] = tf.extractfile(m).read().decode("utf-8").splitlines()
                        elif bn.endswith(".unphased.vcor1.bin"):
                            gk = bn[: -len(".unphased.vcor1.bin")]
                            b = tf.extractfile(m).read()
                            if gk in vs:
                                vl = vs.pop(gk)
                                keep_i = [i for i, v in enumerate(vl) if v in target_vids]
                                if len(keep_i) > 1:
                                    n = math.isqrt(len(b) // 4)
                                    rm = np.frombuffer(b, dtype=np.float32).reshape((n, n))
                                    ki = np.asarray(keep_i, dtype=np.int32)
                                    sub_r = rm[np.ix_(ki, ki)]
                                    ri, ci = np.where((sub_r > R_THRESH) | (sub_r < -R_THRESH))
                                    up = ri < ci
                                    for a, c_idx in zip(ri[up], ci[up]):
                                        u, v = vl[ki[a]], vl[ki[c_idx]]
                                        if u != v:
                                            adj[u].add(v)
                                            adj[v].add(u)
                                    del rm, sub_r
                            else:
                                n = math.isqrt(len(b) // 4)
                                if n > 1:
                                    rm = np.frombuffer(b, dtype=np.float32).reshape((n, n))
                                    ri, ci = np.where((rm > R_THRESH) | (rm < -R_THRESH))
                                    up = ri < ci
                                    bs[gk] = (ri[up].astype(np.int32), ci[up].astype(np.int32))
                                    del rm
                                else:
                                    bs[gk] = (np.empty(0, np.int32), np.empty(0, np.int32))
                            del b
                        else:
                            continue

                        if gk in vs and gk in bs:
                            vl = vs.pop(gk)
                            ri, ci = bs.pop(gk)
                            if len(ri) > 0:
                                in_t = np.fromiter((v in target_vids for v in vl), dtype=bool, count=len(vl))
                                if in_t.sum() > 1:
                                    mk = in_t[ri] & in_t[ci]
                                    for a, c_idx in zip(ri[mk], ci[mk]):
                                        u, v = vl[a], vl[c_idx]
                                        if u != v:
                                            adj[u].add(v)
                                            adj[v].add(u)

                if os.path.exists(tar_path):
                    os.remove(tar_path)
                print(f"  [LD |r|>0.05 {idx+1:2d}/23] {item['name']:12s} done ({time.time()-t0:5.1f}s), coupled vars={len(adj):,}", flush=True)
    finally:
        if os.path.exists(TMP_DIR):
            shutil.rmtree(TMP_DIR, ignore_errors=True)
        print(f"Cleaned {TMP_DIR}; 0 LD files remain on disk. Coupled coding variants (|r|>{R_THRESH}): {len(adj):,} in {time.time()-t0:.1f}s!", flush=True)
    return adj


def hybrid_bb_kernel(y, c, is_m, b_m, w_m, m1_fb, ge2_fb, off, theta_vec, phi):
    """
    Exact composite log-likelihood, gradient, and negative Hessian wrt theta_vec:
      - Covariate-adjusted meta-analyzed variants (`is_m`): exact Gaussian log-likelihood N(b_m | theta_i, 1/w_m)
      - Singleton fallback count variants (`m1_fb`): exact Bernoulli(logit^-1(off + theta_i))
      - Multi-carrier fallback count variants (`ge2_fb`): exact Beta-Binomial(y | y+c, phi, logit^-1(off + theta_i))
    """
    ll = np.empty_like(theta_vec)
    g_th = np.empty_like(theta_vec)
    w_neg = np.empty_like(theta_vec)

    if np.any(is_m):
        diff = b_m[is_m] - theta_vec[is_m]
        wm = w_m[is_m]
        ll[is_m] = -0.5 * wm * (diff ** 2)
        g_th[is_m] = wm * diff
        w_neg[is_m] = wm

    if np.any(m1_fb):
        e1 = off[m1_fb] + theta_vec[m1_fb]
        y1 = y[m1_fb]
        mu1 = np.clip(expit(e1), 1e-12, 1.0 - 1e-12)
        ll[m1_fb] = y1 * e1 - np.logaddexp(0.0, e1)
        g_th[m1_fb] = y1 - mu1
        w_neg[m1_fb] = mu1 * (1.0 - mu1)

    if np.any(ge2_fb):
        eg = off[ge2_fb] + theta_vec[ge2_fb]
        yg = y[ge2_fb]
        cg = c[ge2_fb]
        mug = np.clip(expit(eg), 1e-12, 1.0 - 1e-12)
        a = phi * mug
        b = phi * (1.0 - mug)
        ll[ge2_fb] = gammaln(yg + a) - gammaln(a) + gammaln(cg + b) - gammaln(b)
        g_mu = phi * (digamma(yg + a) - digamma(a) - digamma(cg + b) + digamma(b))
        h_mumu = (phi ** 2) * (polygamma(1, yg + a) - polygamma(1, a) + polygamma(1, cg + b) - polygamma(1, b))
        mup = mug * (1.0 - mug)
        mupp = mup * (1.0 - 2.0 * mug)
        g_th[ge2_fb] = g_mu * mup
        w_neg[ge2_fb] = np.maximum(-(h_mumu * (mup ** 2) + g_mu * mupp), 1e-12)

    return ll, g_th, w_neg


def fit_hybrid_laplace(y, c, is_m, b_m, w_m, m1_fb, ge2_fb, off, X, prior_sd, phi, th_init=None):
    d = X.shape[1]
    prior_prec = 1.0 / (prior_sd ** 2)
    theta = np.zeros(d, dtype=np.float64) if th_init is None else th_init.copy()
    P0 = np.diag(prior_prec)
    for _ in range(15):
        th_v = X @ theta
        ll, g_th, w_neg = hybrid_bb_kernel(y, c, is_m, b_m, w_m, m1_fb, ge2_fb, off, th_v, phi)
        grad = X.T @ g_th - prior_prec * theta
        J = (X * w_neg[:, None]).T @ X + P0
        step = np.linalg.solve(J, grad)
        if np.max(np.abs(step)) < 1e-5:
            theta += step
            break
        cur_obj = float(np.sum(ll) - 0.5 * np.sum(prior_prec * (theta ** 2)))
        als = 1.0
        while als > 1e-3:
            th_n = theta + als * step
            if np.max(np.abs(th_n)) < 15.0:
                ll_n, _, _ = hybrid_bb_kernel(y, c, is_m, b_m, w_m, m1_fb, ge2_fb, off, X @ th_n, phi)
                if float(np.sum(ll_n) - 0.5 * np.sum(prior_prec * (th_n ** 2))) >= cur_obj - 1e-9:
                    theta = th_n
                    break
            als *= 0.5

    ll, _, w_neg = hybrid_bb_kernel(y, c, is_m, b_m, w_m, m1_fb, ge2_fb, off, X @ theta, phi)
    H_lik = (X * w_neg[:, None]).T @ X
    M_mat = np.eye(d) + (H_lik * prior_sd[:, None]) * prior_sd[None, :]
    _, logdet = np.linalg.slogdet(M_mat)
    post_cov = np.linalg.inv(H_lik + P0)
    return (
        float(np.sum(ll) - 0.5 * np.sum(prior_prec * (theta ** 2)) - 0.5 * logdet),
        theta,
        np.sqrt(np.maximum(np.diag(post_cov), 0.0)),
    )


def calibrate_cohort_hybrid_bb(sub_df: pd.DataFrame):
    """
    Minimal 2-equation Covariate-Informed Bayesian Beta-Binomial cohort calibration
    (strictly on non-synonymous coding variants):
      1. Covariate-adjusted meta-analyzed variants (`!used_firth_fallback`):
         genomic-control floor `lam_meta` (via MAD^2 on z_meta) and bulk inverse-variance
         mean centering `mu_meta` so E[sum w_m * b_m_adj] = 0 under M_00.
      2. Rare count-only fallback variants (`used_firth_fallback`):
         exact Newton MLE global shift `d0` + Empirical-Bayes discrete `(AN_case, AN_ctrl)`
         study-stratum shift `d_strat`.
      3. Cohort Beta-Binomial concentration `phi_c` on m >= 2 fallback variants + exact
         Beta-Binomial information-weighted null score centering.
      4. Genome-wide Empirical-Bayes marginal-likelihood null intercept SD `tau0`.
    """
    y_all = sub_df["ac_case"].to_numpy(np.float64)
    c_all = sub_df["ac_ctrl"].to_numpy(np.float64)
    m_all = y_all + c_all
    n1 = np.clip(sub_df["an_case"].to_numpy(np.float64), 1.0, None)
    n0 = np.clip(sub_df["an_ctrl"].to_numpy(np.float64), 1.0, None)
    lr = np.log(n1 / n0)

    used_fb = sub_df["used_firth_fallback"].to_numpy(dtype=bool)
    b_hyb = sub_df["beta_hybrid"].to_numpy(np.float64)
    v_hyb = np.clip(sub_df["var_hybrid"].to_numpy(np.float64), 1e-6, None)
    is_meta = (~used_fb) & np.isfinite(b_hyb) & np.isfinite(v_hyb)

    if int(is_meta.sum()) >= 50:
        z_m = b_hyb[is_meta] / np.sqrt(v_hyb[is_meta])
        med_zm = float(np.median(z_m))
        lam_meta = max(1.0, float((np.median(np.abs(z_m - med_zm)) * 1.4826) ** 2))
        w_raw = 1.0 / (lam_meta * v_hyb[is_meta])
        keep_bulk = np.abs(z_m - med_zm) <= 5.0
        if int(keep_bulk.sum()) >= 20:
            mu_meta = float(np.average(b_hyb[is_meta][keep_bulk], weights=w_raw[keep_bulk]))
        else:
            mu_meta = float(np.average(b_hyb[is_meta], weights=w_raw))
        b_meta_adj = np.where(is_meta, b_hyb - mu_meta, 0.0)
    else:
        lam_meta = 1.0
        b_meta_adj = np.where(is_meta, b_hyb, 0.0)
    w_meta_all = np.where(is_meta, 1.0 / (lam_meta * v_hyb), 0.0)

    # 1. Exact Newton global fallback shift `d0` + Empirical-Bayes discrete (AN_case, AN_ctrl) stratum calibration
    fb = ~is_meta
    fb_fit = fb if int(fb.sum()) >= 50 else np.ones(len(y_all), dtype=bool)
    d0 = 0.0
    for _ in range(6):
        p = np.clip(expit(lr[fb_fit] + d0), 1e-9, 1.0 - 1e-9)
        d0 += float((y_all[fb_fit] - m_all[fb_fit] * p).sum() / max((m_all[fb_fit] * p * (1.0 - p)).sum(), 1e-9))

    s1 = np.round(np.log(n1) * 10.0).astype(np.int64)
    s0 = np.round(np.log(n0) * 10.0).astype(np.int64)
    strat_id = s1 * 10000 + s0
    d_strat = pd.Series(0.0, index=np.unique(strat_id[fb_fit]))
    for _ in range(4):
        off_cur = lr[fb_fit] + d0 + pd.Series(strat_id[fb_fit]).map(d_strat).to_numpy(np.float64)
        p = np.clip(expit(off_cur), 1e-9, 1.0 - 1e-9)
        st = pd.DataFrame({
            "strat": strat_id[fb_fit],
            "res": y_all[fb_fit] - m_all[fb_fit] * p,
            "v": m_all[fb_fit] * p * (1.0 - p),
        }).groupby("strat", observed=True).agg(R=("res", "sum"), V=("v", "sum"))
        step_d = (st["R"] - 25.0 * d_strat.reindex(st.index).fillna(0.0)) / (st["V"] + 25.0)
        d_strat = d_strat + step_d.reindex(d_strat.index).fillna(0.0)

    off_fb = lr + d0 + pd.Series(strat_id).map(d_strat).fillna(0.0).to_numpy(np.float64)

    # 2. Cohort Beta-Binomial concentration `phi_c` on m >= 2 fallback variants
    fb_ge2 = fb & (m_all >= 2.0)
    if int(fb_ge2.sum()) >= 50:
        idx_s = np.linspace(0, int(fb_ge2.sum()) - 1, min(150000, int(fb_ge2.sum())), dtype=int)
        y2s, c2s, m2s, o2s = y_all[fb_ge2][idx_s], c_all[fb_ge2][idx_s], m_all[fb_ge2][idx_s], off_fb[fb_ge2][idx_s]
        mu2s = np.clip(expit(o2s), 1e-12, 1.0 - 1e-12)
        def neg_bb(lp):
            pv = np.exp(lp)
            a, b = pv * mu2s, pv * (1.0 - mu2s)
            return -float(np.sum(gammaln(y2s + a) - gammaln(a) + gammaln(c2s + b) - gammaln(b) - gammaln(m2s + pv) + gammaln(pv)))
        phi_c = float(np.exp(minimize_scalar(neg_bb, bounds=(0.5, 9.0), method="bounded").x))
    else:
        phi_c = 80.0

    m1_fb_all = fb & (m_all == 1.0)
    ge2_fb_all = fb & (m_all >= 2.0)

    # 3. Exact 1-step information-weighted Beta-Binomial null score centering on bulk fallback variants
    if int(fb.sum()) >= 200:
        _, g_fb, i_fb = hybrid_bb_kernel(
            y_all[fb], c_all[fb],
            np.zeros(int(fb.sum()), dtype=bool), np.zeros(int(fb.sum())), np.zeros(int(fb.sum())),
            m_all[fb] == 1.0, m_all[fb] >= 2.0, off_fb[fb], np.zeros(int(fb.sum())), phi_c
        )
        gfb_df = pd.DataFrame({"gene_id": sub_df["gene_id"].to_numpy()[fb], "g": g_fb, "I": i_fb}).groupby("gene_id", observed=True).agg(
            S=("g", "sum"), I=("I", "sum")
        )
        gfb_df = gfb_df[gfb_df["I"] > 0.25]
        if len(gfb_df) >= 50:
            z_fb = gfb_df["S"].to_numpy() / np.sqrt(gfb_df["I"].to_numpy())
            ql, qh = np.quantile(z_fb, [0.005, 0.995])
            bk = (z_fb >= ql) & (z_fb <= qh)
            if np.any(bk):
                off_fb += float(gfb_df["S"].to_numpy()[bk].sum() / max(gfb_df["I"].to_numpy()[bk].sum(), 1e-9))

    # 4. Empirical-Bayes marginal-likelihood null between-gene intercept SD `tau0`
    _, g0, i0 = hybrid_bb_kernel(y_all, c_all, is_meta, b_meta_adj, w_meta_all, m1_fb_all, ge2_fb_all, off_fb, np.zeros_like(y_all), phi_c)
    gg = pd.DataFrame({"gene_id": sub_df["gene_id"].to_numpy(), "g": g0, "I": i0}).groupby("gene_id", observed=True).agg(
        n=("I", "size"), S=("g", "sum"), I=("I", "sum")
    )
    gg = gg[(gg["n"] >= 25) & (gg["I"] > 0.5)]
    if len(gg) >= 50:
        z0 = gg["S"].to_numpy() / np.sqrt(gg["I"].to_numpy())
        q_lo, q_hi = np.quantile(z0, [0.005, 0.995])
        sub_eb = gg[(z0 >= q_lo) & (z0 <= q_hi)]
        S_eb = sub_eb["S"].to_numpy(np.float64)
        I_eb = sub_eb["I"].to_numpy(np.float64)
        ahat2_eb = (S_eb / I_eb) ** 2
        invI_eb = 1.0 / I_eb
        def nll_tau(lt):
            v_tot = invI_eb + np.exp(2.0 * lt)
            return 0.5 * float(np.sum(np.log(v_tot) + ahat2_eb / v_tot))
        tau0 = max(float(np.exp(minimize_scalar(nll_tau, bounds=(np.log(0.025), np.log(0.50)), method="bounded").x)), 0.025)
    else:
        tau0 = 0.04

    return is_meta, b_meta_adj, w_meta_all, off_fb, lam_meta, phi_c, tau0


def _fit_gene_chunk(args):
    gene_packets, phi_c, tau0, center_mods = args
    tau_nuis = math.hypot(tau0, 0.50)
    ln10 = math.log(10.0)
    ln3 = math.log(3.0)
    ln7 = math.log(7.0)
    out = []

    for gid, gname, grp, y, c, is_m, b_m, w_m, off, X_raw, n_plof, n_meta in gene_packets:
        n = len(y)
        m = y + c
        fb = ~is_m
        m1_fb = fb & (m == 1.0)
        ge2_fb = fb & (m >= 2.0)

        # 1. 50%-breakdown MAD safeguard on meta-analyzed z-scores if gene has >=10 meta variants (catches broad MHC inflation, preserves sparse causal hits!)
        w_m_eff = w_m
        if n_meta >= 10:
            zm_g = b_m[is_m] * np.sqrt(w_m[is_m])
            mad_zm = float(np.median(np.abs(zm_g - np.median(zm_g))) * 1.4826)
            if mad_zm > 1.25:
                w_m_eff = w_m / (mad_zm ** 2)

        # 2. Extra-binomial safeguard on fallback m>=2 variants
        phi_g = phi_c
        if int(np.sum(ge2_fb)) >= 5:
            mu0 = np.clip(expit(off[ge2_fb]), 1e-9, 1.0 - 1e-9)
            mg = m[ge2_fb]
            chi2_g = float(np.sum(((y[ge2_fb] - mg * mu0) ** 2) / (mg * mu0 * (1.0 - mu0)))) / max(int(np.sum(ge2_fb)) - 1, 1)
            exp_chi2 = 1.0 + float(np.mean(mg - 1.0)) / (phi_c + 1.0)
            if chi2_g > 1.5 * exp_chi2 and float(np.mean(mg - 1.0)) > 0.5:
                rho_g = min(0.25, max(0.0, (chi2_g - 1.0) / float(np.mean(mg - 1.0))))
                if rho_g > 1.0 / (phi_c + 1.0):
                    phi_g = max(2.0, (1.0 - rho_g) / rho_g)

        _, _, w0 = hybrid_bb_kernel(y, c, is_m, b_m, w_m_eff, m1_fb, ge2_fb, off, np.zeros(n, dtype=np.float64), phi_g)
        W0 = float(np.sum(w0))
        if W0 <= 1e-9:
            continue

        ones = np.ones((n, 1), dtype=np.float64)
        lm00, th00, se00 = fit_hybrid_laplace(y, c, is_m, b_m, w_m_eff, m1_fb, ge2_fb, off, ones, np.array([tau0]), phi_g)

        lm10_list = []
        th_int_05, se_int_05 = th00, se00
        th_prev = th00
        for s in PRIOR_SCALES:
            lm_s, th_prev, se_prev = fit_hybrid_laplace(y, c, is_m, b_m, w_m_eff, m1_fb, ge2_fb, off, ones, np.array([math.hypot(tau0, s)]), phi_g, th_prev)
            lm10_list.append(lm_s)
            if s == 0.50:
                th_int_05, se_int_05 = th_prev, se_prev
        lm10 = float(logsumexp(lm10_list) - ln3)
        l10_bf_int = (lm10 - lm00) / ln10

        if center_mods:
            Xc = X_raw - (w0 @ X_raw) / W0
        else:
            Xc = X_raw

        lmb0 = lm10_list[1]
        mod_bf = {}
        mod_lms = []
        m7_map = np.zeros(4, dtype=np.float64)

        for m_name, cols_idx in MOD_SPECS:
            act = [j for j in cols_idx if np.ptp(Xc[:, j]) > 1e-8]
            if not act:
                mod_bf[m_name] = 0.0
                mod_lms.append(lmb0)
                continue
            Xf = np.hstack([ones, Xc[:, act]])
            th_b = np.zeros(1 + len(act), dtype=np.float64)
            th_b[0] = th_int_05[0]
            lms_m = []
            for s in PRIOR_SCALES:
                lm_b, th_b, _ = fit_hybrid_laplace(
                    y, c, is_m, b_m, w_m_eff, m1_fb, ge2_fb, off, Xf, np.array([tau_nuis] + [s] * len(act)), phi_g, th_b
                )
                lms_m.append(lm_b)
                if m_name == "M7_AM_LoF_Constraint" and s == 0.50:
                    m7_map[0] = th_b[0]
                    for k_pos, orig_j in enumerate(act):
                        m7_map[1 + orig_j] = th_b[1 + k_pos]
            lm_m = float(logsumexp(lms_m) - ln3)
            mod_lms.append(lm_m)
            mod_bf[m_name] = (lm_m - lmb0) / ln10

        lm_bma = float(logsumexp(mod_lms) - ln7)
        l10_bf_bma = (lm_bma - lmb0) / ln10

        lm_slope_only = lm00 + (lm_bma - lmb0)
        lm_joint = float(logsumexp([lm10, lm_slope_only, lm_bma]) - ln3)
        l10_bf_joint = (lm_joint - lm00) / ln10

        rec = {
            "gene_id": gid,
            "gene_name": gname,
            "group": grp,
            "n_variants": n,
            "n_pLoF": n_plof,
            "n_cov_meta": n_meta,
            "phi_gene": round(phi_g, 3),
            "alpha_map": round(float(th_int_05[0]), 5),
            "alpha_se": round(float(se_int_05[0]), 5),
            "beta_con_map": round(float(m7_map[1]), 5),
            "beta_am_map": round(float(m7_map[2]), 5),
            "beta_plof_map": round(float(m7_map[3]), 5),
            "log10_BF_intercept": round(l10_bf_int, 5),
            "log10_BF_beta_BMA": round(l10_bf_bma, 5),
            "log10_BF_beta_M7": round(mod_bf["M7_AM_LoF_Constraint"], 5),
            "log10_BF_joint": round(l10_bf_joint, 5),
        }
        for m_name, _ in MOD_SPECS:
            rec[f"log10_BF_beta_{m_name}"] = round(mod_bf[m_name], 5)
        out.append(rec)
    return out


def fit_dataset_bb(df_in: pd.DataFrame, plof_set: set, syn_set: set, include_syn_baseline: bool, min_variants: int = 25, n_workers: int = 8) -> tuple[pd.DataFrame, list[dict]]:
    t0 = time.time()
    df = df_in[(df_in["ac_case"] + df_in["ac_ctrl"]) >= 1].copy().reset_index(drop=True)
    eps = 0.01

    is_syn = df["consequence"].isin(syn_set).to_numpy()
    p_con = np.clip(df["prob_0"].fillna(df.loc[~is_syn, "prob_0"].mean()).to_numpy(np.float64), eps, 1.0 - eps)
    p_am = np.clip(df["am_pathogenicity"].fillna(df.loc[~is_syn, "am_pathogenicity"].mean()).to_numpy(np.float64), eps, 1.0 - eps)

    x_con = -np.log1p(-p_con)
    x_am = -np.log1p(-p_am)
    x_lof = df["consequence"].isin(plof_set).to_numpy(np.float64)
    if include_syn_baseline:
        x_con[is_syn] = 0.0
        x_am[is_syn] = 0.0
        x_lof[is_syn] = 0.0

    df["x_con"] = x_con
    df["x_am"] = x_am
    df["x_lof"] = x_lof

    all_rows = []
    cal_logs = []

    for grp, g_idx in df.groupby("group", observed=True, sort=False).groups.items():
        sub = df.iloc[np.asarray(g_idx, dtype=np.int64)].reset_index(drop=True)
        is_m, b_m, w_m, off_fb, lam_meta, phi_c, tau0 = calibrate_cohort_hybrid_bb(sub)
        cal_logs.append({
            "group": str(grp),
            "mode": "synbase" if include_syn_baseline else "nonsyn",
            "n_variants_total": len(sub),
            "n_cov_meta_variants": int(is_m.sum()),
            "lam_meta": round(lam_meta, 4),
            "phi_fallback": round(phi_c, 3),
            "rho_fallback": round(1.0 / (phi_c + 1.0), 5),
            "tau0_null_sd": round(tau0, 5),
        })

        y_arr = sub["ac_case"].to_numpy(np.float64)
        c_arr = sub["ac_ctrl"].to_numpy(np.float64)
        X_arr = sub[["x_con", "x_am", "x_lof"]].to_numpy(np.float64)
        lof_int = (sub["x_lof"].to_numpy() > 0.5).astype(np.int32)

        packets = []
        for (gid, gname), ii_raw in sub.groupby(["gene_id", "gene_name"], observed=True, sort=False).groups.items():
            ii = np.asarray(ii_raw, dtype=np.int64)
            if len(ii) < min_variants:
                continue
            packets.append((
                str(gid), str(gname), str(grp),
                y_arr[ii], c_arr[ii], is_m[ii], b_m[ii], w_m[ii], off_fb[ii], X_arr[ii],
                int(np.sum(lof_int[ii])), int(np.sum(is_m[ii]))
            ))

        chunk_sz = max(1, (len(packets) + n_workers * 4 - 1) // (n_workers * 4))
        chunks = [(packets[k: k + chunk_sz], phi_c, tau0, not include_syn_baseline) for k in range(0, len(packets), chunk_sz)]
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            for res_chunk in ex.map(_fit_gene_chunk, chunks):
                all_rows.extend(res_chunk)

    res_df = pd.DataFrame(all_rows)
    print(f"    Fitted {len(res_df):,} gene-groups ({'synbase' if include_syn_baseline else 'nonsyn'}) in {time.time()-t0:.1f}s", flush=True)
    return res_df, cal_logs


def main():
    t_all = time.time()
    target_vids = get_target_variant_universe()
    adj = build_ephemeral_r005_gt_adjacency(target_vids)
    del target_vids

    cal_records = []

    # 1. IBD, CD, UC (QC-passed -> Greedy LD-Pruned at |r| > 0.05)
    print("\n================ [1/2] IBD, CD & UC (QC-Passed -> Greedy LD-Pruned |r|<=0.05 -> Covariate Bayesian Beta-Binomial) ================", flush=True)
    ibd_cols = [
        "consequence", "gene_id", "gene_name", "group", "variantID", "pos",
        "ac_case", "an_case", "ac_ctrl", "an_ctrl", "af_pooled",
        "prob_0", "am_pathogenicity", "beta_hybrid", "var_hybrid", "used_firth_fallback"
    ]
    df_raw = pd.read_parquet(f"{IBD_DIR}/data/ibd_merged_variants.parquet", columns=ibd_cols, filters=[("af_pooled", "<=", 0.001)])
    for c in ["variantID", "group", "consequence", "gene_id", "gene_name"]:
        if hasattr(df_raw[c], "cat"):
            df_raw[c] = df_raw[c].astype(str)
    qc = pd.read_parquet(
        f"{IBD_DIR}/data/qc_summary_statistics/ibd_variant_qc_matched.parquet",
        columns=["variantID", "analysis_group", "filter", "filtered_by"],
    )
    qc["group"] = qc["analysis_group"].map({"cd-control": "CD", "uc-control": "UC", "ibd-control": "IBD"})
    qc = qc.drop_duplicates(["variantID", "group"])
    merged_qc = pd.merge(df_raw, qc[["variantID", "group", "filter", "filtered_by"]], on=["variantID", "group"], how="left")
    del df_raw, qc
    df_ibd = merged_qc[
        merged_qc["filtered_by"].isna()
        & (~merged_qc["filter"].isin(["hard-failed", "soft-failed"]))
        & (~merged_qc["consequence"].isin(["synonymous_variant", "splice_region_variant"]))
        & (~merged_qc["gene_name"].isin(SHM_PARALOG_EXCLUSION_GENES))
    ].drop(columns=["filter", "filtered_by"]).copy()
    del merged_qc

    plof_ibd = {"stop_gained", "splice_acceptor_variant", "splice_donor_variant", "frameshift_variant"}
    syn_ibd = set()

    ibd_merged_parts = []
    ibd_freq = pd.read_csv(f"{IBD_DIR}/results/ld_pruned_r005/ibd_ld_pruned_r005_before_vs_after_metaregression.tsv", sep="\t")
    freq_cols = [
        "gene_id", "group", "n_var_pre", "n_var_post",
        "p_M7_pre", "p_M8_pre", "p_M9_pre", "p_Syn_pre", "p_best4_pre",
        "nl10_M7_pre", "nl10_M8_pre", "nl10_M9_pre", "nl10_Syn_pre", "nl10_best4_pre",
        "p_M7_post", "p_M8_post", "p_M9_post", "p_Syn_post", "p_best4_post",
        "nl10_M7_post", "nl10_M8_post", "nl10_M9_post", "nl10_Syn_post", "nl10_best4_post",
    ]

    for af_thresh, af_tag in [(0.001, "af001"), (0.0001, "af0001")]:
        print(f"\n--- IBD {af_tag} (AF <= {af_thresh}, Strictly Coding Missense/pLoF, Greedy LD prune |r| > 0.05) ---", flush=True)
        ns_in = df_ibd[df_ibd["af_pooled"] <= af_thresh].copy()
        ns_pruned, _ = ld_r02.greedy_prune_dataframe(ns_in, adj)
        del ns_in

        res_ns, cal_ns = fit_dataset_bb(ns_pruned, plof_ibd, syn_ibd, include_syn_baseline=False, min_variants=25)
        for rec in cal_ns:
            rec["dataset"] = "IBD"
            rec["af_tag"] = af_tag
            cal_records.append(rec)

        res_ns.to_csv(f"{IBD_OUT_DIR}/ibd_bayesian_betabinom_ldpruned_r005_{af_tag}.tsv.gz", sep="\t", index=False, compression="gzip")

        f_sub = ibd_freq[ibd_freq["af_tag"] == af_tag][[c for c in freq_cols if c in ibd_freq.columns]]
        m_df = pd.merge(res_ns, f_sub, on=["gene_id", "group"], how="left")
        m_df["dataset"] = "IBD"
        m_df["af_tag"] = af_tag
        m_df["log10_BF_beta_best"] = m_df["log10_BF_beta_BMA"]
        ibd_merged_parts.append(m_df)
        del ns_pruned, res_ns

    del df_ibd
    ibd_vs_freq = pd.concat(ibd_merged_parts, ignore_index=True)
    ibd_vs_freq.to_csv(f"{IBD_OUT_DIR}/ibd_bayesian_betabinom_vs_freq_r005.tsv", sep="\t", index=False)

    # 2. Epilepsy Epi25: EPI, DEE, GGE, NAFE (Strictly Coding Missense/pLoF -> Greedy LD-Pruned at |r| > 0.05)
    print("\n================ [2/2] Epilepsy Epi25: EPI, DEE, GGE, NAFE (Strictly Coding -> Greedy LD-Pruned |r|<=0.05 -> Covariate Bayesian Beta-Binomial) ================", flush=True)
    epi_cols = [
        "consequence", "gene_id", "gene_name", "group", "variantID", "pos",
        "ac_case", "an_case", "ac_ctrl", "an_ctrl", "af_pooled",
        "prob_0", "am_pathogenicity", "beta_hybrid", "var_hybrid", "used_firth_fallback"
    ]
    df_epi = pd.read_parquet(f"{EPI_DIR}/data/epi25_merged_variants.parquet", columns=epi_cols, filters=[("af_pooled", "<=", 0.001)])
    for c in ["variantID", "group", "consequence", "gene_id", "gene_name"]:
        if hasattr(df_epi[c], "cat"):
            df_epi[c] = df_epi[c].astype(str)
    df_epi = df_epi[(df_epi["consequence"] != "synonymous") & (~df_epi["gene_name"].isin(SHM_PARALOG_EXCLUSION_GENES))].copy()

    plof_epi = {"pLoF"}
    syn_epi = set()

    epi_merged_parts = []
    epi_freq = pd.read_csv(f"{EPI_DIR}/results/ld_pruned_r005/epi25_ld_pruned_r005_before_vs_after_metaregression.tsv", sep="\t")

    for af_thresh, af_tag in [(0.0001, "af0001"), (0.001, "af001")]:
        print(f"\n--- Epi25 {af_tag} (AF <= {af_thresh}, Strictly Coding Missense/pLoF, Greedy LD prune |r| > 0.05) ---", flush=True)
        ns_in = df_epi[df_epi["af_pooled"] <= af_thresh].copy()
        ns_pruned, _ = ld_r02.greedy_prune_dataframe(ns_in, adj)
        del ns_in

        res_ns, cal_ns = fit_dataset_bb(ns_pruned, plof_epi, syn_epi, include_syn_baseline=False, min_variants=25)
        for rec in cal_ns:
            rec["dataset"] = "Epi25"
            rec["af_tag"] = af_tag
            cal_records.append(rec)

        res_ns.to_csv(f"{EPI_OUT_DIR}/epi25_bayesian_betabinom_ldpruned_r005_{af_tag}.tsv.gz", sep="\t", index=False, compression="gzip")

        f_sub = epi_freq[epi_freq["af_tag"] == af_tag][[c for c in freq_cols if c in epi_freq.columns]]
        m_df = pd.merge(res_ns, f_sub, on=["gene_id", "group"], how="left")
        m_df["dataset"] = "Epi25"
        m_df["af_tag"] = af_tag
        m_df["log10_BF_beta_best"] = m_df["log10_BF_beta_BMA"]
        epi_merged_parts.append(m_df)
        del ns_pruned, res_ns

    del df_epi
    epi_vs_freq = pd.concat(epi_merged_parts, ignore_index=True)
    epi_vs_freq.to_csv(f"{EPI_OUT_DIR}/epi25_bayesian_betabinom_vs_freq_r005.tsv", sep="\t", index=False)

    # Save TTN summary across all cohorts
    ttn_cols = [
        "dataset", "af_tag", "group", "n_variants", "n_cov_meta",
        "nl10_best4_pre", "nl10_best4_post",
        "log10_BF_beta_BMA", "log10_BF_beta_M7", "log10_BF_intercept", "log10_BF_joint"
    ]
    ttn_df = pd.concat([
        ibd_vs_freq[ibd_vs_freq["gene_name"] == "TTN"][ttn_cols],
        epi_vs_freq[epi_vs_freq["gene_name"] == "TTN"][ttn_cols],
    ], ignore_index=True)
    ttn_df.to_csv(f"{IBD_OUT_DIR}/ttn_across_all_cohorts_summary.tsv", sep="\t", index=False)

    cal_df = pd.DataFrame(cal_records)
    cal_df.to_csv(f"{IBD_OUT_DIR}/cohort_calibration_summary.tsv", sep="\t", index=False)
    cal_df.to_csv(f"{EPI_OUT_DIR}/cohort_calibration_summary.tsv", sep="\t", index=False)
    print("\n=== COHORT CALIBRATION SUMMARY ===")
    print(cal_df.to_string(index=False), flush=True)
    print("\n=== TTN SUMMARY ACROSS ALL COHORTS ===")
    print(ttn_df.to_string(index=False), flush=True)
    print(f"\nCOMPLETED ALL |r|<=0.05 STRICTLY CODING COVARIATE BAYESIAN BETA-BINOMIAL RUNS IN {time.time()-t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
