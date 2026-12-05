import React from 'react';
import {
  FileText,
  Download,
  ExternalLink,
  ShieldAlert,
  CheckCircle2,
  BookOpen,
  Code2,
} from 'lucide-react';
import { CalibrationData } from '../types';
import { MathTex } from './MathTex';

interface MethodologyPdfSectionProps {
  calibration: CalibrationData | null;
}

const MANUSCRIPT_PDF = './docs/bayesian_betabinom_metaregression_manuscript.pdf';
const MANUSCRIPT_TEX_URL =
  'https://github.com/marivascruz/bayesian-betabinom-metaregression/blob/main/manuscript/bayesian_betabinom_metaregression_manuscript.tex';
const BBMR_REPO_URL = 'https://github.com/marivascruz/betabinom-metaregression';
const LEGACY_REPORT_PDF = './docs/bayesian_betabinom_technical_report.pdf';

export const MethodologyPdfSection: React.FC<MethodologyPdfSectionProps> = ({ calibration }) => {
  return (
    <section id="methodology" className="scroll-mt-20 border-t border-slate-800/80 py-14">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-purple-400/30 bg-purple-500/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-purple-300">
              <BookOpen className="h-3.5 w-3.5" />
              Research Article Manuscript (11 Pages, 5 Figures)
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Research Article Manuscript, Exact Mathematics &amp; Calibration
            </h2>
            <p className="mt-1.5 max-w-3xl text-sm text-slate-400">
              Full two-column research article manuscript presenting the Two-Equation Bayesian
              Beta-Binomial Meta-Regression (<code className="text-slate-300">BBMR</code>)
              framework, exome-wide giant-gene elimination, IBD vs. epilepsy four-axis driver
              architecture, five publication figures, and four tables.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <a
              href={MANUSCRIPT_PDF}
              download="bayesian_betabinom_metaregression_manuscript.pdf"
              className="inline-flex items-center gap-2 rounded-xl bg-sky-500 px-4 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-sky-400"
            >
              <Download className="h-4 w-4" />
              Download Manuscript PDF (11 pp.)
            </a>
            <a
              href={MANUSCRIPT_PDF}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-4 py-2.5 text-xs font-bold text-slate-200 transition hover:border-slate-500 hover:text-white"
            >
              <ExternalLink className="h-4 w-4" />
              Open Fullscreen PDF
            </a>
          </div>
        </div>

        {/* Research Article Manuscript Title & Abstract Card */}
        <article className="mb-8 space-y-4 rounded-2xl border border-slate-800 bg-gradient-to-br from-slate-950 via-[#0b1324] to-slate-950 p-6 shadow-xl">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/90 pb-4">
            <div className="space-y-1.5">
              <div className="text-[11px] font-bold uppercase tracking-widest text-sky-400">
                Article &nbsp;|&nbsp; Statistical Genetics &amp; Rare-Variant Exome Genomics
              </div>
              <h3 className="text-lg font-extrabold leading-snug tracking-tight text-white sm:text-xl">
                Covariate-Informed Bayesian Beta-Binomial Meta-Regression Eliminates Giant-Gene
                Drift and Uncovers Missed Rare-Variant Disease Genes
              </h3>
              <p className="text-xs text-slate-400">
                <strong className="text-slate-200">Manuel A. Rivas</strong> · Department of
                Biomedical Data Science, Stanford University, Stanford, CA
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
              <a
                href={MANUSCRIPT_TEX_URL}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-purple-400/30 bg-purple-500/10 px-3 py-1.5 text-purple-200 transition hover:bg-purple-500/20"
              >
                <FileText className="h-3.5 w-3.5" /> LaTeX Source (.tex)
              </a>
              <a
                href={BBMR_REPO_URL}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-400/30 bg-emerald-500/10 px-3 py-1.5 text-emerald-200 transition hover:bg-emerald-500/20"
              >
                <Code2 className="h-3.5 w-3.5" /> bbmr Package &amp; Claude Skills
              </a>
            </div>
          </div>

          <div className="space-y-2 rounded-xl border border-slate-800/90 bg-slate-900/75 p-4 sm:p-5">
            <div className="text-xs font-bold uppercase tracking-wider text-sky-300">Abstract</div>
            <p className="text-xs leading-relaxed text-slate-200 sm:text-[13px]">
              Large-scale case–control exome sequencing consortia frequently compare affected
              individuals against heavily outnumbered controls (
              <span className="font-mono text-white">N_case ≪ N_ctrl</span>). Under such sampling
              imbalance, conventional inverse-variance and Firth-penalized rare-variant
              meta-regressions suffer severe false-positive inflation in long coding genes (
              <span className="font-mono text-white">n_g ≥ 1,500</span> variants, such as{' '}
              <em>TTN</em> and <em>MUC16</em>) owing to{' '}
              <span className="font-mono text-slate-100">O(√n_g)</span> singleton pseudocount drift
              and unmodeled within-gene linkage disequilibrium (LD), whereas discrete gene-burden
              tests discard continuous variant pathogenicity gradients and dilute signals across
              heterogeneous masks. Here we introduce a{' '}
              <strong className="text-white">
                Two-Equation Covariate-Informed Bayesian Beta-Binomial Meta-Regression (BBMR)
              </strong>{' '}
              applied at a unified rare allele frequency cutoff (
              <code className="text-sky-300">AF ≤ 10⁻³</code>) across 19.5 million ephemerally
              LD-pruned (<code className="text-sky-300">|r| ≤ 0.05</code>) protein-altering
              germline coding variants in seven landmark inflammatory bowel disease (
              <code className="text-slate-200">IBD</code>, <code className="text-slate-200">CD</code>
              , <code className="text-slate-200">UC</code>) and epilepsy (
              <code className="text-slate-200">EPI</code>, <code className="text-slate-200">DEE</code>
              , <code className="text-slate-200">GGE</code>,{' '}
              <code className="text-slate-200">NAFE</code>) exome cohorts, with explicit audit and
              exclusion of the B-cell somatic hypermutation and paralog locus <em>IGLL5</em>. Across
              all seven cohorts,{' '}
              <strong className="text-emerald-300">0 of 71 giant coding genes survive</strong> at{' '}
              <code className="text-emerald-300">log₁₀ BF_joint ≥ 2.0</code> (<em>TTN</em> collapses
              from <span className="font-mono">−log₁₀p = 9.6–45.0</span> to{' '}
              <span className="font-mono">[−1.23, +0.54]</span>), while{' '}
              <strong className="text-white">116 gene–cohort discoveries</strong> (82 clean positive
              germline hits; <strong className="text-sky-300">59 missed by official ibdseq or epi25 gene-burden thresholds</strong>) expose a fundamental architectural contrast:
              clean IBD risk is <strong className="text-sky-300">66.7% intercept-led</strong>—rescuing{' '}
              <em>RBCK1</em> (LUBAC), <em>EPN2</em> (Notch goblet-cell fate), <em>IL10</em>,{' '}
              <em>CSF2RB</em>, <em>TRIM4</em>, and <em>TESK2</em> while cleanly separating
              negative-slope somatic clonal hematopoiesis (<em>DNMT3A</em>, <em>TET2</em>,{' '}
              <em>ASXL1</em>, <em>RUNX1</em>, <em>TAL1</em>)—whereas clean epilepsy risk is{' '}
              <strong className="text-amber-300">69.4% functional-slope-led</strong> (42.9%
              AlphaMissense), rescuing essential neuronal channels and transporters lacking adult
              truncations (<em>SLC6A1</em>, <em>SLC2A1</em>, <em>CACNA1A</em>, <em>STXBP1</em>,{' '}
              <em>GRIK5</em>, <em>KCNQ2</em>, <em>TBL1XR1</em>, <em>KCNA2</em>, <em>GABRA1</em>,{' '}
              <em>LGI1</em>, <em>SCN8A</em>, <em>NCAN</em>, and <em>NPY5R</em>), including a
              syndrome-specific driver switch in <em>CACNA1A</em> from AlphaMissense in{' '}
              <code className="text-slate-200">DEE</code> to constraint in{' '}
              <code className="text-slate-200">GGE</code>. Exact-universe pathway enrichments
              sharpen monotonically across <code className="text-purple-300">log₁₀ BF_joint ≥ 2, 3, 4</code>,
              peaking at <strong className="text-purple-300">367.2×</strong> for negative mTORC1
              regulation in <code className="text-slate-200">NAFE</code>,{' '}
              <strong className="text-purple-300">271.1×</strong> for synaptic vesicle cycling in{' '}
              <code className="text-slate-200">DEE</code>, and{' '}
              <strong className="text-purple-300">177.3×</strong> for GABA receptor signaling in{' '}
              <code className="text-slate-200">GGE</code>.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-slate-400">
            <span className="rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-slate-300">
              11 Pages
            </span>
            <span className="rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-slate-300">
              5 Figures
            </span>
            <span className="rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-slate-300">
              4 Publication Tables
            </span>
            <span className="rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-slate-300">
              25 References
            </span>
            <span className="rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-slate-300">
              AI-Agent / Neon Workflow Disclosure
            </span>
          </div>
        </article>

        {/* Mathematical Formulation Cards (KaTeX) */}
        <div className="mb-8 grid gap-5 lg:grid-cols-2">
          <div className="rounded-2xl border border-slate-800 bg-slate-950/90 p-5">
            <div className="text-xs font-bold uppercase tracking-wider text-sky-400">
              Equation 1 · Covariate-Adjusted Meta-Analysis Variants (I_meta)
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Converged single-variant estimates adjusted for age, sex, ancestry PCs, and study strata:
            </p>
            <MathTex
              display
              tex="\hat{\beta}_{i,\mathrm{meta}} - \mu_{0,\mathrm{meta}} \;\sim\; \mathcal{N}\!\left(\theta_i,\; \lambda_{\mathrm{meta}}\,\hat{v}_{i,\mathrm{meta}}\right)"
            />
            <p className="text-xs leading-relaxed text-slate-400">
              Where <MathTex tex="\lambda_{\mathrm{meta}} = \max(1, [1.4826\,\mathrm{MAD}(z_{\mathrm{meta}})]^2)" /> and{' '}
              <MathTex tex="\mu_{0,\mathrm{meta}}" /> enforces exact cohort-wide IVW bulk score centering.
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-950/90 p-5">
            <div className="text-xs font-bold uppercase tracking-wider text-emerald-400">
              Equation 2 · Pseudocount-Free Beta-Binomial Ultra-Rare Counts (I_count)
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Exact discrete case/control allele counts without Firth or Jeffreys (+0.5) penalization:
            </p>
            <MathTex
              display
              tex="y_i \mid m_i \;\sim\; \mathrm{BetaBinomial}\!\left(m_i,\; \mathrm{logit}^{-1}(\eta_{0,s(i)} + \theta_i),\; \phi_c\right)"
            />
            <p className="text-xs leading-relaxed text-slate-400">
              Singletons (<MathTex tex="m_i = 1" />) reduce identically to exact Bernoulli trials independent of{' '}
              <MathTex tex="\phi_c" />; discrete <MathTex tex="(\mathrm{AN}_{1,i},\mathrm{AN}_{0,i})" /> ridge strata
              calibrate multi-biobank exposure.
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-950/90 p-5">
            <div className="text-xs font-bold uppercase tracking-wider text-purple-400">
              Exact Laplace Marginal Likelihoods &amp; Omnibus BF_joint
            </div>
            <MathTex
              display
              tex="\ln p(\mathbf{D}_g \mid m, \sigma) = \mathcal{L}_g(\hat{\bm{\vartheta}}) - \tfrac{1}{2}\hat{\bm{\vartheta}}^\top\bm{\Sigma}_0^{-1}\hat{\bm{\vartheta}} - \tfrac{1}{2}\ln\det(\bm{\Sigma}_0\mathbf{H})"
            />
            <MathTex
              display
              tex="\mathrm{BF}_{\mathrm{joint}} = \frac{1}{3}\,\mathrm{BF}_{\mathrm{intercept}} + \frac{1}{3}\,\mathrm{BF}_{\beta\text{-only}} + \frac{1}{3}\,\mathrm{BF}_{\mathrm{full}}"
            />
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-950/90 p-5">
            <div className="text-xs font-bold uppercase tracking-wider text-amber-300">
              Four-Axis Atomic Driver Decomposition
            </div>
            <MathTex
              display
              tex="\mathbf{b}_g = \Big(\;\textcolor{#38bdf8}{\log_{10}\mathrm{BF}_\alpha},\;\; \textcolor{#fb7185}{\log_{10}\mathrm{BF}_{M_1}},\;\; \textcolor{#facc15}{\log_{10}\mathrm{BF}_{M_2}},\;\; \textcolor{#c084fc}{\log_{10}\mathrm{BF}_{M_3}}\;\Big)"
            />
            <p className="text-xs leading-relaxed text-slate-400">
              Primary driver = <MathTex tex="\arg\max_k b_{g,k}" />; axes with <MathTex tex="b_{g,k} \ge 1.0" /> or
              joint multi-slope gain <MathTex tex="\ge +0.50" /> are flagged as synergistic co-drivers. Sign of the
              primary MAP estimate separates germline risk (<MathTex tex=">0" />) from control somatic CHIP (<MathTex tex="<0" />).
            </p>
          </div>
        </div>

        {/* Calibration & IGLL5 Audit Tables */}
        {calibration && (
          <div className="mb-8 grid gap-5 lg:grid-cols-12">
            <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950/90 lg:col-span-8">
              <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900/50 px-4 py-3">
                <span className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-300">
                  <CheckCircle2 className="h-4 w-4" />
                  Unified AF ≤ 0.001 Cohort Calibration (0 Surviving Giant Genes)
                </span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-[11px] text-slate-400">
                      <th className="px-3 py-2.5">Cohort</th>
                      <th className="px-3 py-2.5 text-right">Pruned Coding</th>
                      <th className="px-3 py-2.5 text-right">Eq. 1 Meta</th>
                      <th className="px-3 py-2.5 text-right">λ_meta</th>
                      <th className="px-3 py-2.5 text-right">φ_c</th>
                      <th className="px-3 py-2.5 text-right">TTN Orig → log₁₀BF</th>
                      <th className="px-3 py-2.5 text-right">Giants</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70 font-mono">
                    {calibration.cohorts.map((c) => (
                      <tr key={c.cohort} className="hover:bg-slate-900/40">
                        <td className="px-3 py-2 font-bold text-white">
                          {c.cohort}{' '}
                          <span className="font-sans text-[10px] font-normal text-slate-500">
                            ({c.dataset})
                          </span>
                        </td>
                        <td className="px-3 py-2 text-right text-slate-300">
                          {c.n_variants_total.toLocaleString()}
                        </td>
                        <td className="px-3 py-2 text-right text-sky-300">
                          {c.n_cov_meta.toLocaleString()}
                        </td>
                        <td className="px-3 py-2 text-right text-slate-300">{c.lam_meta.toFixed(3)}</td>
                        <td className="px-3 py-2 text-right text-slate-300">{c.phi_c.toFixed(2)}</td>
                        <td className="px-3 py-2 text-right">
                          <span className="text-rose-300">{c.ttn_orig.toFixed(1)}</span> →{' '}
                          <span className="text-emerald-300">
                            {c.ttn_bf >= 0 ? '+' : ''}
                            {c.ttn_bf.toFixed(2)}
                          </span>
                        </td>
                        <td className="px-3 py-2 text-right">
                          <span className="text-rose-400">{c.giants_orig}</span> →{' '}
                          <strong className="text-emerald-400">{c.giants_bf}</strong>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* IGLL5 Audit */}
            <div className="overflow-hidden rounded-2xl border border-rose-500/30 bg-slate-950/90 lg:col-span-4">
              <div className="border-b border-rose-500/20 bg-rose-500/10 px-4 py-3">
                <span className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-rose-300">
                  <ShieldAlert className="h-4 w-4" />
                  Excluded Locus Audit: IGLL5 (chr22q11.22)
                </span>
              </div>
              <div className="p-3.5 text-xs text-slate-300">
                <p className="mb-3 leading-relaxed text-slate-400">
                  Excluded for B-cell AID somatic hypermutation &amp; &gt;99% <code className="text-rose-200">IGLL1</code>{' '}
                  paralog identity. Zero Eq. 1 variants and zero functional slope (BF_β ≈ 0) across unrelated
                  immune &amp; neurological cohorts:
                </p>
                <table className="w-full text-left font-mono text-[11px]">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400">
                      <th className="py-1">Cohort</th>
                      <th className="py-1 text-right">n_meta</th>
                      <th className="py-1 text-right">log₁₀BF_α</th>
                      <th className="py-1 text-right">log₁₀BF_β</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {calibration.igll5_audit.map((r) => (
                      <tr key={r.cohort}>
                        <td className="py-1 font-bold text-slate-200">{r.cohort}</td>
                        <td className="py-1 text-right text-slate-400">{r.n_cov_meta}</td>
                        <td className="py-1 text-right text-rose-300">+{r.bf_intercept.toFixed(2)}</td>
                        <td className="py-1 text-right text-slate-400">
                          {r.bf_beta >= 0 ? '+' : ''}
                          {r.bf_beta.toFixed(2)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* Embedded Research Article Manuscript PDF Preview */}
        <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950 shadow-2xl">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 bg-slate-900/70 px-4 py-3 text-xs">
            <span className="font-bold text-white">
              Embedded Research Article Manuscript PDF (bayesian_betabinom_metaregression_manuscript.pdf · 11 pages)
            </span>
            <div className="flex flex-wrap items-center gap-4">
              <a
                href={MANUSCRIPT_TEX_URL}
                target="_blank"
                rel="noreferrer"
                className="font-semibold text-purple-300 hover:underline"
              >
                View LaTeX Source (.tex)
              </a>
              <a
                href={LEGACY_REPORT_PDF}
                target="_blank"
                rel="noreferrer"
                className="font-semibold text-slate-400 hover:text-slate-200 hover:underline"
              >
                Archived Technical Report (7 pp.)
              </a>
              <a
                href={MANUSCRIPT_PDF}
                target="_blank"
                rel="noreferrer"
                className="font-semibold text-sky-300 hover:underline"
              >
                Open in New Tab
              </a>
            </div>
          </div>
          <object
            data={`${MANUSCRIPT_PDF}#view=FitH`}
            type="application/pdf"
            className="h-[820px] w-full bg-slate-900"
          >
            <div className="flex h-full flex-col items-center justify-center gap-4 p-8 text-center">
              <FileText className="h-12 w-12 text-sky-400" />
              <div>
                <div className="text-base font-bold text-white">
                  Inline PDF Preview Unavailable in This Browser
                </div>
                <p className="mt-1 max-w-md text-xs text-slate-400">
                  Open or download the compiled 11-page two-column research manuscript directly below.
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-3">
                <a
                  href={MANUSCRIPT_PDF}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-xl bg-sky-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
                >
                  <ExternalLink className="h-4 w-4" />
                  Open Fullscreen PDF
                </a>
                <a
                  href={MANUSCRIPT_PDF}
                  download="bayesian_betabinom_metaregression_manuscript.pdf"
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-4 py-2 text-xs font-bold text-slate-200 hover:text-white"
                >
                  <Download className="h-4 w-4" />
                  Download Manuscript PDF (2.3 MB)
                </a>
              </div>
            </div>
          </object>
        </div>
      </div>
    </section>
  );
};
