import React from 'react';
import { FileText, Download, ExternalLink, ShieldAlert, CheckCircle2 } from 'lucide-react';
import { CalibrationData } from '../types';
import { MathTex } from './MathTex';

interface MethodologyPdfSectionProps {
  calibration: CalibrationData | null;
}

export const MethodologyPdfSection: React.FC<MethodologyPdfSectionProps> = ({ calibration }) => {
  return (
    <section id="methodology" className="scroll-mt-20 border-t border-slate-800/80 py-14">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-purple-400/30 bg-purple-500/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-purple-300">
              <FileText className="h-3.5 w-3.5" />
              Mathematical Formulation &amp; LaTeX Technical Report
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Two-Equation Model, Laplace Marginal Likelihoods &amp; Full PDF Writeup
            </h2>
            <p className="mt-1.5 max-w-3xl text-sm text-slate-400">
              Every derivation, empirical calibration parameter, four-axis driver table, and pathway
              figure is compiled in our self-contained 7-page LaTeX technical report below.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <a
              href="./docs/bayesian_betabinom_technical_report.pdf"
              download="bayesian_betabinom_technical_report.pdf"
              className="inline-flex items-center gap-2 rounded-xl bg-sky-500 px-4 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-sky-400"
            >
              <Download className="h-4 w-4" />
              Download LaTeX PDF (7 pages)
            </a>
            <a
              href="./docs/bayesian_betabinom_technical_report.pdf"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-4 py-2.5 text-xs font-bold text-slate-200 transition hover:border-slate-500 hover:text-white"
            >
              <ExternalLink className="h-4 w-4" />
              Open Fullscreen PDF
            </a>
          </div>
        </div>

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

        {/* Embedded LaTeX PDF Preview */}
        <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950 shadow-2xl">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 bg-slate-900/70 px-4 py-3 text-xs">
            <span className="font-bold text-white">
              Embedded LaTeX Technical Report PDF (bayesian_betabinom_technical_report.pdf)
            </span>
            <div className="flex items-center gap-4">
              <a
                href="https://github.com/marivascruz/bayesian-betabinom-metaregression/blob/main/latex/bayesian_betabinom_technical_report.tex"
                target="_blank"
                rel="noreferrer"
                className="font-semibold text-purple-300 hover:underline"
              >
                View LaTeX Source (.tex)
              </a>
              <a
                href="./docs/bayesian_betabinom_technical_report.pdf"
                target="_blank"
                rel="noreferrer"
                className="font-semibold text-sky-300 hover:underline"
              >
                Open in New Tab
              </a>
            </div>
          </div>
          <object
            data="./docs/bayesian_betabinom_technical_report.pdf#view=FitH"
            type="application/pdf"
            className="h-[760px] w-full bg-slate-900"
          >
            <div className="flex h-full flex-col items-center justify-center gap-4 p-8 text-center">
              <FileText className="h-12 w-12 text-sky-400" />
              <div>
                <div className="text-base font-bold text-white">
                  Inline PDF Preview Unavailable in This Browser
                </div>
                <p className="mt-1 max-w-md text-xs text-slate-400">
                  Open or download the compiled 7-page LaTeX technical report directly below.
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-3">
                <a
                  href="./docs/bayesian_betabinom_technical_report.pdf"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-xl bg-sky-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
                >
                  <ExternalLink className="h-4 w-4" />
                  Open Fullscreen PDF
                </a>
                <a
                  href="./docs/bayesian_betabinom_technical_report.pdf"
                  download="bayesian_betabinom_technical_report.pdf"
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-4 py-2 text-xs font-bold text-slate-200 hover:text-white"
                >
                  <Download className="h-4 w-4" />
                  Download PDF (2.1 MB)
                </a>
              </div>
            </div>
          </object>
        </div>
      </div>
    </section>
  );
};
