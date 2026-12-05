# Covariate-Informed Two-Equation Bayesian Beta-Binomial Meta-Regression

Interactive 3Blue1Brown-style visualization studio, four-axis rare coding variant driver explorer, 1080p narrated explainer video, and two-column research article manuscript for rare coding variant discovery across **Inflammatory Bowel Disease (`IBD`, `CD`, `UC`)** and **Epilepsy (`EPI`, `DEE`, `GGE`, `NAFE`)** at unified **`AF <= 0.001`**.

- **Live Website (GitHub Pages):** https://marivascruz.github.io/bayesian-betabinom-metaregression/
- **Research Article Manuscript PDF (11 pages, 5 figures):** [`manuscript/bayesian_betabinom_metaregression_manuscript.pdf`](manuscript/bayesian_betabinom_metaregression_manuscript.pdf) ([LaTeX Source](manuscript/bayesian_betabinom_metaregression_manuscript.tex))
- **Open-Source Python Package & CLI (`bbmr`):** https://github.com/marivascruz/betabinom-metaregression
- **1080p 3Blue1Brown Narrated Video:** [`public/video/bayesian_betabinom_3b1b_explainer.mp4`](public/video/bayesian_betabinom_3b1b_explainer.mp4)
- **Full 4-Axis Discovery Table (116 hits, TSV):** [`public/data/discoveries_4axis_af001.tsv`](public/data/discoveries_4axis_af001.tsv)

---

## Methodological Highlights

1. **Unified Germline Coding Universe (`AF <= 0.001`) & Greedy LD Pruning (`|r| <= 0.05`):**
   - Strictly protein-altering coding consequences (`pLoF`, `missense`, `inframe` indels); synonymous variants excluded.
   - Greedy MAC-ordered within-gene LD pruning (`|r| > 0.05`) streamed ephemerally per chromosome (`0 B` LD matrices retained on disk).
   - Explicit exclusion and cohort-level audit of `IGLL5` (`chr22q11.22`, B-cell AID somatic hypermutation & `IGLL1` paralog misalignment).
2. **Two-Equation Covariate-Informed Likelihood:**
   - Every coding variant $`i`$ in gene $`g`$ shares a four-axis log-odds linear predictor $`\theta_i = \alpha_g + \beta_{\mathrm{LoF}}\,\mathbb{I}(\mathrm{pLoF}_i) + \beta_{\mathrm{AM}}\,x_{\mathrm{AM},i} + \beta_{\mathrm{con}}\,x_{\mathrm{con},i}`$ (displayed below).
   - **Equation 1 ($`\mathcal{I}_{\mathrm{meta}}`$):** Centered Gaussian likelihood on age/sex/PC covariate-adjusted single-variant meta-analysis estimates with robust MAD² dispersion floor $`\lambda_{\mathrm{meta}}`$.
   - **Equation 2 ($`\mathcal{I}_{\mathrm{count}}`$):** Pseudocount-free Beta-Binomial likelihood on ultra-rare fallback allele counts with discrete $`(\mathrm{AN}_{1,i},\mathrm{AN}_{0,i})`$ ridge exposure strata and exact Bernoulli singleton reduction ($`m_i = 1`$), eliminating $`\sqrt{n_g}`$ Firth drift.
3. **Zero Surviving Giant Genes (`n_g >= 1,500`) Across All 7 Cohorts:**
   - `TTN` collapses from $`-\log_{10}(p) = 9.6\text{--}45.0`$ to $`\log_{10}(\mathrm{BF}_{\mathrm{joint}}) \in [-1.23, +0.54]`$ (`0 / 71` giant-gene false positives survive).
4. **Explicit Four-Axis Driver Attribution Across All 116 Discoveries ($`\log_{10}\mathrm{BF}_{\mathrm{joint}} \ge 2`$):**
   - Decomposes every hit into **Baseline Intercept** ($`\mathrm{BF}_\alpha`$), **Slope of pLoF** ($`M_1`$), **Slope of AlphaMissense** ($`M_2`$), and **Slope of Constraint** ($`M_3`$).
   - **IBD Clean Positive Germline Risk (`n = 33`):** `66.7%` Baseline Intercept (`RBCK1`, `EPN2`, `IL10`, `NOD2`, `TNFRSF6B`), `21.2%` Slope of AlphaMissense (`TRIM4`), `12.1%` Slope of pLoF (`CSF2RB`, `TESK2`).
   - **Epilepsy Clean Positive Germline Risk (`n = 49`):** `69.4%` driven by functional slopes — `42.9%` Slope of AlphaMissense (`SLC2A1`, `CACNA1A` in `DEE`, `KCNQ2`, `TBL1XR1`, `NCAN`), `18.4%` Slope of pLoF (`DEPDC5`, `NPRL3`, `LGI1`), `8.2%` Slope of Constraint (`CACNA1A` in `GGE`, `SCN1A` in `NAFE`), and `30.6%` Baseline Intercept (`SLC6A1` co-driven with AM, `GRIK5`).

```math
\theta_i = \alpha_g + \beta_{\mathrm{LoF}}\,\mathbb{I}(\mathrm{pLoF}_i) + \beta_{\mathrm{AM}}\,x_{\mathrm{AM},i} + \beta_{\mathrm{con}}\,x_{\mathrm{con},i}
```

---

## Repository Structure

```text
├── docs/                       # Built static website served via GitHub Pages
├── latex/                      # Self-contained LaTeX source, vector figures & compiled PDF
├── public/
│   ├── data/                   # Exported JSON/TSV datasets & video chapter timestamps
│   ├── docs/                   # Compiled LaTeX technical report PDF
│   └── video/                  # 1080p 3Blue1Brown narrated explainer MP4
├── scripts/
│   ├── run_covariate_bayesian_betabinom_r005_pipeline.py
│   ├── export_site_data_and_4axis_drivers.py
│   └── build_3b1b_metaregression_video.py
└── src/                        # React + TypeScript + Tailwind + KaTeX application
```

## Local Development

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # outputs production site to docs/
```
