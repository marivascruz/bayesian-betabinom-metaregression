import React, { useEffect, useState } from 'react';
import {
  FileText,
  Film,
  Github,
  Sparkles,
  Download,
  ArrowDown,
  Layers,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import {
  CalibrationData,
  DiscoveryRow,
  ExomeCloudsData,
  PathwaysData,
  VideoChaptersData,
} from './types';
import { Studio3B1B } from './components/Studio3B1B';
import { DriverExplorer } from './components/DriverExplorer';
import { PathwayExplorer } from './components/PathwayExplorer';
import { MethodologyPdfSection } from './components/MethodologyPdfSection';
import { MathTex } from './components/MathTex';

const REPO_URL = 'https://github.com/marivascruz/bayesian-betabinom-metaregression';

export default function App() {
  const [discoveries, setDiscoveries] = useState<DiscoveryRow[]>([]);
  const [calibration, setCalibration] = useState<CalibrationData | null>(null);
  const [pathways, setPathways] = useState<PathwaysData | null>(null);
  const [clouds, setClouds] = useState<ExomeCloudsData | null>(null);
  const [chapters, setChapters] = useState<VideoChaptersData | null>(null);
  const [loading, setLoading] = useState(true);
  const [studioInitialMode, setStudioInitialMode] = useState<'interactive' | 'video'>('interactive');
  const [studioKey, setStudioKey] = useState(0);

  useEffect(() => {
    let alive = true;
    async function loadAll() {
      try {
        const [discRes, calRes, pwRes, cldRes, chRes] = await Promise.all([
          fetch('./data/discoveries_4axis.json'),
          fetch('./data/calibration.json'),
          fetch('./data/pathways.json'),
          fetch('./data/exome_clouds.json'),
          fetch('./data/video_chapters.json').catch(() => null),
        ]);
        const [disc, cal, pw, cld] = await Promise.all([
          discRes.json(),
          calRes.json(),
          pwRes.json(),
          cldRes.json(),
        ]);
        let ch: VideoChaptersData | null = null;
        if (chRes && chRes.ok) {
          ch = await chRes.json();
        }
        if (!alive) return;
        setDiscoveries(disc);
        setCalibration(cal);
        setPathways(pw);
        setClouds(cld);
        setChapters(ch);
      } catch (err) {
        console.error('Failed to load site data:', err);
      } finally {
        if (alive) setLoading(false);
      }
    }
    loadAll();
    return () => {
      alive = false;
    };
  }, []);

  const jumpToVideo = () => {
    setStudioInitialMode('video');
    setStudioKey((k) => k + 1);
    document.getElementById('studio')?.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <div className="min-h-screen bg-[#060913] text-slate-100">
      {/* Sticky Top Navigation */}
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#060913]/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <a href="#" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-sky-400/40 bg-sky-500/15 font-mono text-xs font-extrabold text-sky-300">
              BF
            </div>
            <div className="leading-tight">
              <div className="text-sm font-bold text-white">Bayesian Beta-Binomial Meta-Regression</div>
              <div className="font-mono text-[10px] text-slate-400">
                Unified AF ≤ 0.001 · 4-Axis Driver Attribution
              </div>
            </div>
          </a>

          <nav className="hidden items-center gap-6 text-xs font-semibold text-slate-300 md:flex">
            <a href="#studio" className="transition hover:text-sky-300">
              3B1B Studio
            </a>
            <a href="#drivers" className="transition hover:text-amber-300">
              4-Axis Drivers (116)
            </a>
            <a href="#pathways" className="transition hover:text-emerald-300">
              Pathways
            </a>
            <a href="#methodology" className="transition hover:text-purple-300">
              Manuscript
            </a>
            <a
              href={REPO_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-200 transition hover:border-slate-500 hover:text-white"
            >
              <Github className="h-3.5 w-3.5" />
              GitHub
            </a>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-800/80 bg-blackboard-grid py-14 sm:py-20">
        <div className="pointer-events-none absolute -top-24 left-1/2 h-72 w-[760px] -translate-x-1/2 rounded-full bg-sky-500/10 blur-3xl" />
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="max-w-4xl">
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-400/40 bg-sky-500/15 px-3 py-1 font-mono text-xs font-semibold text-sky-300">
                Unified AF ≤ 0.001 · IBD &amp; Epi25
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/40 bg-emerald-500/15 px-3 py-1 font-mono text-xs font-semibold text-emerald-300">
                Greedy |r| ≤ 0.05 LD Pruning · IGLL5 Filtered
              </span>
            </div>

            <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-5xl">
              Covariate-Informed Bayesian Beta-Binomial Meta-Regression
            </h1>

            <p className="mt-4 max-w-3xl text-base leading-relaxed text-slate-300 sm:text-lg">
              A two-equation statistical framework uniting covariate-adjusted meta-analysis estimates with
              pseudocount-free Beta-Binomial allele counts. Across seven IBD and epilepsy exome cohorts,{' '}
              <strong className="text-emerald-300">zero giant genes survive</strong> while{' '}
              <strong className="text-white">116 gene-cohort discoveries</strong> decompose cleanly into{' '}
              <span className="font-semibold text-sky-300">Baseline Intercept</span>,{' '}
              <span className="font-semibold text-rose-300">Slope of pLoF</span>,{' '}
              <span className="font-semibold text-amber-300">Slope of AlphaMissense</span>, and{' '}
              <span className="font-semibold text-purple-300">Slope of Constraint</span>.
            </p>

            {/* Shared Linear Predictor Highlight */}
            <div className="mt-6 inline-block rounded-xl border border-slate-700/80 bg-slate-950/85 px-4 py-2.5 shadow-lg">
              <MathTex tex="\theta_i \;=\; \textcolor{#38bdf8}{\alpha_g} \;+\; \textcolor{#fb7185}{\beta_{\mathrm{LoF}}\,\mathbb{I}(\mathrm{pLoF}_i)} \;+\; \textcolor{#facc15}{\beta_{\mathrm{AM}}\,x_{\mathrm{AM},i}} \;+\; \textcolor{#c084fc}{\beta_{\mathrm{con}}\,x_{\mathrm{con},i}}" />
            </div>

            {/* Hero Action Buttons */}
            <div className="mt-7 flex flex-wrap items-center gap-3">
              <a
                href="#studio"
                className="inline-flex items-center gap-2 rounded-xl bg-sky-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-lg shadow-sky-500/20 transition hover:bg-sky-400"
              >
                <Sparkles className="h-4 w-4" />
                Explore 3B1B Visualizer
              </a>
              <button
                type="button"
                onClick={jumpToVideo}
                className="inline-flex items-center gap-2 rounded-xl border border-amber-400/50 bg-amber-400/15 px-5 py-3 text-sm font-bold text-amber-200 transition hover:bg-amber-400/25"
              >
                <Film className="h-4 w-4" />
                Watch 1080p 3B1B Video
              </button>
              <a
                href="#methodology"
                className="inline-flex items-center gap-2 rounded-xl border border-purple-400/50 bg-purple-500/15 px-5 py-3 text-sm font-bold text-purple-100 transition hover:border-purple-300/70 hover:bg-purple-500/25 hover:text-white"
              >
                <FileText className="h-4 w-4 text-purple-300" />
                Read Research Manuscript (11 pp.)
              </a>
              <a
                href="./docs/bayesian_betabinom_metaregression_manuscript.pdf"
                download="bayesian_betabinom_metaregression_manuscript.pdf"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/90 px-4 py-3 text-xs font-bold text-slate-200 transition hover:border-sky-400/60 hover:text-white"
              >
                <Download className="h-4 w-4 text-sky-400" />
                Download PDF
              </a>
              <a
                href="./data/discoveries_4axis_af001.tsv"
                download
                className="inline-flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-950/70 px-4 py-3 text-xs font-bold text-slate-300 transition hover:border-slate-600 hover:text-white"
              >
                <Download className="h-4 w-4 text-emerald-400" />
                4-Axis TSV
              </a>
            </div>
          </div>

          {/* 4 Executive KPI Cards */}
          <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-emerald-500/30 bg-slate-950/85 p-5 shadow-lg">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  Giant-Gene Calibration
                </span>
                <ShieldCheck className="h-4 w-4 text-emerald-400" />
              </div>
              <div className="mt-2 font-mono text-3xl font-extrabold text-emerald-400">0 / 71</div>
              <p className="mt-1 text-xs text-slate-400">
                Giant genes (n_g ≥ 1,500) surviving log₁₀BF_joint ≥ 2 across all 7 cohorts; TTN collapses from 45 → −1.23.
              </p>
            </div>

            <div className="rounded-2xl border border-sky-500/30 bg-slate-950/85 p-5 shadow-lg">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  IBD Clean Risk Driver
                </span>
                <Layers className="h-4 w-4 text-sky-400" />
              </div>
              <div className="mt-2 font-mono text-3xl font-extrabold text-sky-300">66.7% α</div>
              <p className="mt-1 text-xs text-slate-400">
                22 / 33 clean IBD germline hits led by Baseline Intercept (RBCK1, EPN2, IL10); 33.3% by pLoF/AM slopes.
              </p>
            </div>

            <div className="rounded-2xl border border-amber-400/30 bg-slate-950/85 p-5 shadow-lg">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  Epilepsy Clean Risk Driver
                </span>
                <TrendingUp className="h-4 w-4 text-amber-300" />
              </div>
              <div className="mt-2 font-mono text-3xl font-extrabold text-amber-300">69.4% β</div>
              <p className="mt-1 text-xs text-slate-400">
                34 / 49 clean Epi25 hits led by functional slopes (42.9% AM, 18.4% pLoF, 8.2% Constraint).
              </p>
            </div>

            <div className="rounded-2xl border border-purple-500/30 bg-slate-950/85 p-5 shadow-lg">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  Stratified Pathway Peak
                </span>
                <ArrowDown className="h-4 w-4 rotate-180 text-purple-300" />
              </div>
              <div className="mt-2 font-mono text-3xl font-extrabold text-purple-300">367×</div>
              <p className="mt-1 text-xs text-slate-400">
                Negative mTORC1 regulation in NAFE (log₁₀BF ≥ 3), 271× Synaptic Vesicle (DEE, log₁₀BF ≥ 4), 177× GABA (GGE).
              </p>
            </div>
          </div>
        </div>
      </section>

      {loading ? (
        <div className="mx-auto max-w-7xl px-4 py-20 text-center text-sm text-slate-400">
          Loading exome-wide 4-axis meta-regression data...
        </div>
      ) : (
        <>
          <Studio3B1B
            key={studioKey}
            discoveries={discoveries}
            clouds={clouds}
            chaptersData={chapters}
            initialMode={studioInitialMode}
          />
          <DriverExplorer discoveries={discoveries} />
          <PathwayExplorer pathways={pathways} />
          <MethodologyPdfSection calibration={calibration} />
        </>
      )}

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-slate-950 py-10">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 text-xs text-slate-400 sm:flex-row sm:px-6 lg:px-8">
          <div>
            <span className="font-bold text-slate-200">
              Covariate-Informed Bayesian Beta-Binomial Meta-Regression
            </span>{' '}
            · Unified AF ≤ 0.001 · IBD &amp; Epi25 Rare Coding Variant Discovery
          </div>
          <div className="flex items-center gap-5">
            <a
              href="./docs/bayesian_betabinom_metaregression_manuscript.pdf"
              target="_blank"
              rel="noreferrer"
              className="hover:text-sky-300"
            >
              Manuscript PDF (11 pp.)
            </a>
            <a href="./data/discoveries_4axis_af001.tsv" download className="hover:text-amber-300">
              4-Axis TSV
            </a>
            <a
              href="https://github.com/marivascruz/betabinom-metaregression"
              target="_blank"
              rel="noreferrer"
              className="hover:text-emerald-300"
            >
              bbmr Package
            </a>
            <a href={REPO_URL} target="_blank" rel="noreferrer" className="hover:text-white">
              GitHub Repository
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
