import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Play,
  Pause,
  RotateCcw,
  Film,
  Sparkles,
  Sliders,
  GitBranch,
  Activity,
  AlertTriangle,
  CheckCircle2,
  XCircle,
} from 'lucide-react';
import {
  DiscoveryRow,
  ExomeCloudsData,
  ExomePointTuple,
  VideoChaptersData,
  DRIVER_STYLE,
  fmtP,
} from '../types';
import { MathTex } from './MathTex';

interface Studio3B1BProps {
  discoveries: DiscoveryRow[];
  clouds: ExomeCloudsData | null;
  chaptersData: VideoChaptersData | null;
  initialMode?: 'interactive' | 'video';
}

const PRESET_GENES: Array<{ gene: string; cohort: string; tag: string }> = [
  { gene: 'SLC6A1', cohort: 'GGE', tag: 'Intercept + AM' },
  { gene: 'SLC2A1', cohort: 'GGE', tag: 'AM + Con' },
  { gene: 'CACNA1A', cohort: 'DEE', tag: 'AM Slope (DEE)' },
  { gene: 'CACNA1A', cohort: 'GGE', tag: 'Constraint (GGE)' },
  { gene: 'CSF2RB', cohort: 'CD', tag: 'pLoF Slope' },
  { gene: 'RBCK1', cohort: 'CD', tag: 'Baseline Intercept' },
  { gene: 'TRIM4', cohort: 'UC', tag: 'AM + pLoF' },
  { gene: 'TESK2', cohort: 'UC', tag: 'pLoF Slope' },
  { gene: 'STXBP1', cohort: 'DEE', tag: 'AM + pLoF' },
  { gene: 'GRIK5', cohort: 'GGE', tag: 'Baseline Intercept' },
  { gene: 'LGI1', cohort: 'NAFE', tag: 'pLoF + AM' },
  { gene: 'SCN1A', cohort: 'EPI', tag: 'All 4 Axes' },
];

const COHORT_ORDER = ['CD', 'UC', 'IBD', 'EPI', 'DEE', 'GGE', 'NAFE'] as const;

const COHORT_LABELS: Record<string, string> = {
  CD: "Crohn's Disease (CD)",
  UC: 'Ulcerative Colitis (UC)',
  IBD: 'All IBD',
  EPI: 'All Epilepsy (EPI)',
  DEE: 'Dev. & Epileptic Enceph. (DEE)',
  GGE: 'Genetic Generalized (GGE)',
  NAFE: 'Non-Acquired Focal (NAFE)',
};

export const Studio3B1B: React.FC<Studio3B1BProps> = ({
  discoveries,
  clouds,
  chaptersData,
  initialMode = 'interactive',
}) => {
  const [mode, setMode] = useState<'interactive' | 'video'>(initialMode);
  const [stage, setStage] = useState<1 | 2 | 3 | 4>(3);

  // Stage 1: Giant-Gene Paradox Simulator
  const [simBias, setSimBias] = useState(0.015);
  const [simLd, setSimLd] = useState(0.18);
  const [simN, setSimN] = useState(8105);

  // Stage 2: Greedy LD Pruning Step
  const [pruneStep, setPruneStep] = useState<0 | 1 | 2 | 3>(3);
  const [prunePlaying, setPrunePlaying] = useState(false);

  // Stage 3: 4-Axis Predictor Explorer
  const [selectedPresetIdx, setSelectedPresetIdx] = useState<number>(0);
  const [alphaVal, setAlphaVal] = useState<number>(1.03);
  const [betaLof, setBetaLof] = useState<number>(0.0);
  const [betaAm, setBetaAm] = useState<number>(0.72);
  const [betaCon, setBetaCon] = useState<number>(0.21);
  const [isCustomSlider, setIsCustomSlider] = useState(false);

  // Stage 4: Exome-Wide Calibration Morph
  const [morphCohort, setMorphCohort] = useState<string>('CD');
  const [morphPct, setMorphPct] = useState<number>(100);
  const [morphPlaying, setMorphPlaying] = useState<boolean>(false);
  const [hoveredPt, setHoveredPt] = useState<{
    pt: ExomePointTuple;
    x: number;
    y: number;
  } | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  // Video theater controls
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const [currentSec, setCurrentSec] = useState(0);

  // Sync preset values when discovery data loads or user clicks a preset
  const activePresetRow = useMemo(() => {
    const p = PRESET_GENES[selectedPresetIdx];
    return (
      discoveries.find((d) => d.gene === p.gene && d.cohort === p.cohort) || null
    );
  }, [discoveries, selectedPresetIdx]);

  useEffect(() => {
    if (activePresetRow) {
      setAlphaVal(activePresetRow.alpha_map);
      setBetaLof(activePresetRow.beta_plof_map);
      setBetaAm(activePresetRow.beta_am_map);
      setBetaCon(activePresetRow.beta_con_map);
      setIsCustomSlider(false);
    }
  }, [activePresetRow]);

  // Stage 2 auto-play
  useEffect(() => {
    if (!prunePlaying) return;
    const id = window.setInterval(() => {
      setPruneStep((prev) => {
        if (prev >= 3) {
          setPrunePlaying(false);
          return 3;
        }
        return (prev + 1) as 0 | 1 | 2 | 3;
      });
    }, 1200);
    return () => window.clearInterval(id);
  }, [prunePlaying]);

  // Stage 4 smooth morph animation
  useEffect(() => {
    if (!morphPlaying) return;
    let raf = 0;
    let start: number | null = null;
    const fromVal = morphPct >= 99 ? 0 : morphPct;
    const durMs = 2400 * ((100 - fromVal) / 100);
    const step = (ts: number) => {
      if (start === null) start = ts;
      const elapsed = ts - start;
      const u = Math.min(1, durMs <= 1 ? 1 : elapsed / durMs);
      const eased = u * u * (3 - 2 * u);
      setMorphPct(Math.round(fromVal + (100 - fromVal) * eased));
      if (u < 1) {
        raf = requestAnimationFrame(step);
      } else {
        setMorphPlaying(false);
      }
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [morphPlaying]);

  // Draw Stage 4 HTML5 Canvas
  const activeCloud = clouds ? clouds[morphCohort] : null;
  const screenPointsRef = useRef<Array<{ sx: number; sy: number; pt: ExomePointTuple }>>([]);

  useEffect(() => {
    if (mode !== 'interactive' || stage !== 4 || !activeCloud || !canvasRef.current) return;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const width = 900;
    const height = 430;
    if (canvas.width !== width * dpr || canvas.height !== height * dpr) {
      canvas.width = width * dpr;
      canvas.height = height * dpr;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Background & grid
    ctx.fillStyle = '#070b15';
    ctx.fillRect(0, 0, width, height);

    const padL = 62;
    const padR = 26;
    const padT = 26;
    const padB = 50;
    const plotW = width - padL - padR;
    const plotH = height - padT - padB;

    const xMax = 32;
    const yMin = -2.6;
    const yMax = 21.5;

    const toX = (v: number) => padL + (Math.min(Math.max(v, 0), xMax) / xMax) * plotW;
    const toY = (v: number) =>
      padT + plotH - ((Math.min(Math.max(v, yMin), yMax) - yMin) / (yMax - yMin)) * plotH;

    const m = morphPct / 100;

    // Subtle 3B1B grid
    ctx.strokeStyle = 'rgba(30, 41, 59, 0.55)';
    ctx.lineWidth = 1;
    for (let x = 0; x <= 30; x += 5) {
      const gx = toX(x);
      ctx.beginPath();
      ctx.moveTo(gx, padT);
      ctx.lineTo(gx, padT + plotH);
      ctx.stroke();
    }
    for (let y = 0; y <= 20; y += 5) {
      const gy = toY(y);
      ctx.beginPath();
      ctx.moveTo(padL, gy);
      ctx.lineTo(padL + plotW, gy);
      ctx.stroke();
    }

    // Discovery zone (y >= 2) & False-positive collapse zone (x >= 5.6, y < 2)
    const yBf2 = toY(2.0);
    const xP56 = toX(5.602);
    if (m > 0.04) {
      ctx.fillStyle = `rgba(74, 222, 128, ${0.075 * m})`;
      ctx.fillRect(padL, padT, plotW, yBf2 - padT);
      ctx.fillStyle = `rgba(251, 113, 133, ${0.075 * m})`;
      ctx.fillRect(xP56, yBf2, padL + plotW - xP56, padT + plotH - yBf2);

      ctx.save();
      ctx.setLineDash([6, 5]);
      ctx.strokeStyle = `rgba(74, 222, 128, ${0.75 * m})`;
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.moveTo(padL, yBf2);
      ctx.lineTo(padL + plotW, yBf2);
      ctx.stroke();
      ctx.restore();
    }

    // Frequentist threshold vertical dashed line (x = 5.602)
    ctx.save();
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.55)';
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.moveTo(xP56, padT);
    ctx.lineTo(xP56, padT + plotH);
    ctx.stroke();
    ctx.restore();

    // Zero baseline
    ctx.strokeStyle = 'rgba(100, 116, 139, 0.45)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(padL, toY(0));
    ctx.lineTo(padL + plotW, toY(0));
    ctx.stroke();

    // Axes
    ctx.strokeStyle = '#475569';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(padL, padT);
    ctx.lineTo(padL, padT + plotH);
    ctx.lineTo(padL + plotW, padT + plotH);
    ctx.stroke();

    // Axis ticks & labels
    ctx.fillStyle = '#94a3b8';
    ctx.font = '11px JetBrains Mono, monospace';
    ctx.textAlign = 'center';
    for (const xt of [0, 5, 10, 15, 20, 25, 30]) {
      ctx.fillText(String(xt), toX(xt), padT + plotH + 17);
    }
    ctx.textAlign = 'right';
    for (const yt of [-2, 0, 2, 5, 10, 15, 20]) {
      ctx.fillText(String(yt), padL - 9, toY(yt) + 4);
    }

    ctx.fillStyle = '#cbd5e1';
    ctx.font = '600 12px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('Original Frequentist Pre-Synonymous  −log₁₀(p)', padL + plotW / 2, height - 10);

    ctx.save();
    ctx.translate(18, padT + plotH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(
      m < 0.25 ? 'Unadjusted Frequentist Scale' : 'Combined Bayesian  log₁₀(BF_joint)',
      0,
      0
    );
    ctx.restore();

    // Draw points & store screen positions for hover hit-testing
    const mapped: Array<{ sx: number; sy: number; pt: ExomePointTuple }> = [];
    let ttnDraw: { sx: number; sy: number; pt: ExomePointTuple } | null = null;
    const labelCands: Array<{ sx: number; sy: number; gene: string; bfj: number; color: string; giant: boolean }> = [];

    for (const pt of activeCloud.pts) {
      const [gene, xp, bfj, bfi, , blof, bam, bcon, , isGiant] = pt;
      const yStart = Math.min(xp * 0.65, 20.0);
      const yCur = yStart * (1 - m) + bfj * m;
      const sx = toX(xp);
      const sy = toY(yCur);
      mapped.push({ sx, sy, pt });

      if (gene === 'TTN') {
        ttnDraw = { sx, sy, pt };
        continue;
      }

      if (isGiant) {
        // Red diamond for giant genes
        ctx.fillStyle = 'rgba(251, 113, 133, 0.90)';
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 0.7;
        ctx.beginPath();
        ctx.moveTo(sx, sy - 4.5);
        ctx.lineTo(sx + 4.5, sy);
        ctx.lineTo(sx, sy + 4.5);
        ctx.lineTo(sx - 4.5, sy);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      } else if (bfj >= 2.0) {
        // Color discovery dot by its primary 4-axis driver!
        const mx = Math.max(bfi, blof, bam, bcon);
        let col = '#38bdf8';
        if (mx === blof) col = '#fb7185';
        else if (mx === bam) col = '#facc15';
        else if (mx === bcon) col = '#c084fc';
        ctx.fillStyle = col;
        ctx.strokeStyle = '#0f172a';
        ctx.lineWidth = 1.1;
        ctx.beginPath();
        ctx.arc(sx, sy, 5.1, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        if (m > 0.55) {
          labelCands.push({ sx, sy, gene, bfj, color: col, giant: false });
        }
      } else if (xp >= 5.602) {
        ctx.fillStyle = 'rgba(251, 113, 133, 0.45)';
        ctx.beginPath();
        ctx.arc(sx, sy, 3.0, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillStyle = 'rgba(100, 116, 139, 0.35)';
        ctx.beginPath();
        ctx.arc(sx, sy, 2.2, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Draw TTN star prominently
    if (ttnDraw) {
      const { sx, sy, pt } = ttnDraw;
      ctx.fillStyle = '#fb7185';
      ctx.strokeStyle = '#facc15';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      const spikes = 5;
      const outerR = 9;
      const innerR = 4.2;
      for (let i = 0; i < spikes * 2; i++) {
        const r = i % 2 === 0 ? outerR : innerR;
        const a = (i * Math.PI) / spikes - Math.PI / 2;
        const px = sx + Math.cos(a) * r;
        const py = sy + Math.sin(a) * r;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = '#fda4af';
      ctx.font = '700 11.5px JetBrains Mono, monospace';
      ctx.textAlign = sx > width - 160 ? 'right' : 'left';
      ctx.fillText(
        `★ TTN (${pt[2] >= 0 ? '+' : ''}${pt[2].toFixed(2)})`,
        sx > width - 160 ? sx - 13 : sx + 13,
        sy + 4
      );
    }

    // Label top 8 discovery points without overlap
    labelCands.sort((a, b) => b.bfj - a.bfj);
    const placed: Array<[number, number, number, number]> = [];
    ctx.font = '700 10.5px JetBrains Mono, monospace';
    for (const c of labelCands.slice(0, 10)) {
      const tw = ctx.measureText(c.gene).width + 8;
      const th = 14;
      const lx = c.sx + 9;
      const ly = c.sy - 6;
      const box: [number, number, number, number] = [lx - 2, ly - th + 2, lx + tw, ly + 3];
      const overlaps = placed.some(
        (b) => !(box[2] < b[0] || box[0] > b[2] || box[3] < b[1] || box[1] > b[3])
      );
      if (!overlaps && box[2] < width - 12 && box[1] > padT + 4) {
        placed.push(box);
        ctx.fillStyle = 'rgba(11, 16, 29, 0.82)';
        ctx.fillRect(box[0], box[1], box[2] - box[0], box[3] - box[1]);
        ctx.fillStyle = c.color;
        ctx.textAlign = 'left';
        ctx.fillText(c.gene, lx + 2, ly);
      }
    }

    // Zone callout badges
    if (m > 0.6) {
      ctx.fillStyle = 'rgba(74, 222, 128, 0.9)';
      ctx.font = '600 11px Inter, sans-serif';
      ctx.textAlign = 'right';
      ctx.fillText(
        `Discovery Zone: log₁₀(BF_joint) ≥ 2  (${activeCloud.bf2} genes)`,
        padL + plotW - 10,
        padT + 16
      );
      ctx.fillStyle = 'rgba(251, 113, 133, 0.9)';
      ctx.fillText(
        `Giants (n ≥ 1,500): ${activeCloud.giants_orig} → ${activeCloud.giants_bf}`,
        padL + plotW - 10,
        padT + plotH - 10
      );
    }

    screenPointsRef.current = mapped;
  }, [mode, stage, activeCloud, morphPct]);

  const handleCanvasMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const scaleX = 900 / rect.width;
    const scaleY = 430 / rect.height;
    const mx = (e.clientX - rect.left) * scaleX;
    const my = (e.clientY - rect.top) * scaleY;

    let best: { sx: number; sy: number; pt: ExomePointTuple; dist: number } | null = null;
    for (const item of screenPointsRef.current) {
      const d = Math.hypot(item.sx - mx, item.sy - my);
      if (d < 16 && (!best || d < best.dist)) {
        best = { ...item, dist: d };
      }
    }
    if (best) {
      setHoveredPt({
        pt: best.pt,
        x: e.clientX - rect.left,
        y: e.clientY - rect.top,
      });
    } else {
      setHoveredPt(null);
    }
  };

  // Stage 1 derived drift math
  const driftScore = (n: number) => {
    const ldBoost = Math.sqrt(1 + simLd * 3.8);
    const z = Math.sqrt(n) * 0.42 * simBias * 12 * ldBoost;
    // Approx -log10(p) from two-sided normal Z^2 / (2 ln 10)
    return Math.min(48, (z * z) / (2 * Math.LN10));
  };

  // Stage 3 dose-response SVG path generator
  const doseCurve = useMemo(() => {
    const xs = Array.from({ length: 40 }, (_, i) => (i / 39) * 4.61);
    const ptsAm = xs.map((x) => ({ x, y: alphaVal + betaAm * x }));
    const ptsCon = xs.map((x) => ({ x, y: alphaVal + betaCon * x }));
    const ptsBoth = xs.map((x) => ({ x, y: alphaVal + (betaAm + betaCon) * x }));
    const plofY = alphaVal + betaLof;
    const allY = [
      ...ptsAm.map((p) => p.y),
      ...ptsCon.map((p) => p.y),
      ...ptsBoth.map((p) => p.y),
      plofY,
      0,
      2.5,
      -0.8,
    ];
    const minY = Math.min(-1.0, ...allY);
    const maxY = Math.max(3.0, ...allY) * 1.08;
    const toSvgX = (x: number) => 54 + (x / 4.61) * 356;
    const toSvgY = (y: number) => 222 - ((y - minY) / (maxY - minY)) * 190;
    const toPath = (arr: Array<{ x: number; y: number }>) =>
      arr
        .map((p, idx) => `${idx === 0 ? 'M' : 'L'} ${toSvgX(p.x).toFixed(1)} ${toSvgY(p.y).toFixed(1)}`)
        .join(' ');
    return {
      minY,
      maxY,
      toSvgX,
      toSvgY,
      pathAm: toPath(ptsAm),
      pathCon: toPath(ptsCon),
      pathBoth: toPath(ptsBoth),
      plofY,
    };
  }, [alphaVal, betaLof, betaAm, betaCon]);

  const jumpToChapter = (sec: number) => {
    setMode('video');
    window.setTimeout(() => {
      if (videoRef.current) {
        videoRef.current.currentTime = sec;
        videoRef.current.play().catch(() => {});
      }
    }, 60);
  };

  return (
    <section id="studio" className="scroll-mt-20 py-14">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section header + Mode Toggle */}
        <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-sky-400/30 bg-sky-500/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-sky-300">
              <Sparkles className="h-3.5 w-3.5" />
              3Blue1Brown Mathematical Studio
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Interactive Blackboard &amp; 1080p Narrated Explainer
            </h2>
            <p className="mt-1.5 max-w-2xl text-sm text-slate-400">
              Explore the statistical geometry step by step on the live blackboard, or watch the full
              8-chapter HD animation with four-axis driver narration.
            </p>
          </div>

          <div className="inline-flex rounded-xl border border-slate-700/80 bg-slate-900/90 p-1 shadow-lg">
            <button
              type="button"
              onClick={() => setMode('interactive')}
              className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition ${
                mode === 'interactive'
                  ? 'bg-sky-500 text-slate-950 shadow'
                  : 'text-slate-300 hover:text-white'
              }`}
            >
              <Sliders className="h-4 w-4" />
              Interactive Blackboard
            </button>
            <button
              type="button"
              onClick={() => setMode('video')}
              className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition ${
                mode === 'video'
                  ? 'bg-amber-400 text-slate-950 shadow'
                  : 'text-slate-300 hover:text-white'
              }`}
            >
              <Film className="h-4 w-4" />
              1080p 3B1B Video
              {chaptersData && (
                <span className="rounded bg-slate-950/25 px-1.5 py-0.5 font-mono text-[11px]">
                  {chaptersData.total_label}
                </span>
              )}
            </button>
          </div>
        </div>

        {/* ===================== MODE A: INTERACTIVE BLACKBOARD ===================== */}
        {mode === 'interactive' && (
          <div className="overflow-hidden rounded-2xl border border-slate-800 bg-blackboard-grid shadow-2xl">
            {/* 4-Stage Stepper Bar */}
            <div className="grid grid-cols-2 border-b border-slate-800/90 bg-slate-950/80 lg:grid-cols-4">
              {[
                {
                  id: 1 as const,
                  label: '1. Frequentist vs. Bayesian',
                  sub: 'Pseudocounts, priors & BMA',
                  icon: AlertTriangle,
                  accent: 'text-rose-400 border-rose-400',
                },
                {
                  id: 2 as const,
                  label: '2. QC & LD Pruning',
                  sub: 'AF ≤ 0.001, |r| ≤ 0.05 & IGLL5',
                  icon: GitBranch,
                  accent: 'text-sky-400 border-sky-400',
                },
                {
                  id: 3 as const,
                  label: '3. 4-Axis Predictor',
                  sub: 'α, pLoF, AM & Constraint',
                  icon: Sliders,
                  accent: 'text-amber-300 border-amber-300',
                },
                {
                  id: 4 as const,
                  label: '4. Calibration Morph',
                  sub: 'Frequentist vs. Bayesian (7 cohorts)',
                  icon: Activity,
                  accent: 'text-emerald-400 border-emerald-400',
                },
              ].map((tab) => {
                const Icon = tab.icon;
                const active = stage === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setStage(tab.id)}
                    className={`flex items-center gap-3 border-b-2 px-4 py-3.5 text-left transition ${
                      active
                        ? `${tab.accent} bg-slate-900/90`
                        : 'border-transparent text-slate-400 hover:bg-slate-900/40 hover:text-slate-200'
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    <div className="min-w-0">
                      <div className="truncate text-xs font-bold sm:text-sm">{tab.label}</div>
                      <div className="truncate text-[11px] text-slate-400">{tab.sub}</div>
                    </div>
                  </button>
                );
              })}
            </div>

            <div className="p-5 sm:p-7">
              {/* ---------- STAGE 1: FREQUENTIST vs BAYESIAN META-REGRESSION ---------- */}
              {stage === 1 && (
                <div className="grid gap-6 lg:grid-cols-12">
                  <div className="space-y-4 lg:col-span-5">
                    <div>
                      <span className="font-mono text-xs font-semibold uppercase tracking-wider text-rose-400">
                        Why Bayesian Meta-Regression Outperforms Frequentist IVW / Firth
                      </span>
                      <h3 className="mt-1 text-xl font-bold text-white">
                        Three Structural Advantages of Bayesian Evidence
                      </h3>
                      <p className="mt-1.5 text-sm leading-relaxed text-slate-300">
                        Rare-variant meta-regression must combine ultra-rare singletons, sparse truncating
                        classes, and 7 nested functional slope subsets under heavy case-control imbalance.
                      </p>
                    </div>

                    <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-950/75 p-3.5 text-xs">
                      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-2.5">
                        <div className="font-bold text-emerald-300">1. Exact Bernoulli Singletons (No Firth Drift)</div>
                        <div className="mt-0.5 text-slate-400">
                          Frequentist Firth/Jeffreys (+0.5) pseudocounts inject directional bias scaling as{' '}
                          <MathTex tex="\sqrt{n_g}" />; Beta-Binomial reduces identically to exact Bernoulli for{' '}
                          <MathTex tex="m_i=1" />.
                        </div>
                      </div>
                      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-2.5">
                        <div className="font-bold text-sky-300">2. Prior Shrinkage &amp; Laplace BMA (M1–M7)</div>
                        <div className="mt-0.5 text-slate-400">
                          Gaussian priors prevent diverging MLEs in 0–3 pLoF genes while Laplace integration
                          applies Occam&apos;s razor across all 7 slope subsets without conservative Bonferroni penalties.
                        </div>
                      </div>
                      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-2.5">
                        <div className="font-bold text-amber-300">3. Empirical-Bayes Null &amp; Overdispersion</div>
                        <div className="mt-0.5 text-slate-400">
                          Learns exome-wide null intercept variance <MathTex tex="\hat{\tau}_0^2" /> and
                          multi-carrier concentration <MathTex tex="\hat{\phi}_c" /> directly from the data.
                        </div>
                      </div>
                    </div>

                    {/* Interactive Sliders */}
                    <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/70 p-3.5">
                      <div>
                        <div className="flex justify-between text-xs font-semibold">
                          <span className="text-slate-300">Gene Mutational Target Size (n_g)</span>
                          <span className="font-mono text-amber-300">{simN.toLocaleString()} sites</span>
                        </div>
                        <input
                          type="range"
                          min={100}
                          max={8500}
                          step={50}
                          value={simN}
                          onChange={(e) => setSimN(Number(e.target.value))}
                          className="mt-1 w-full accent-amber-400"
                        />
                      </div>
                      <div>
                        <div className="flex justify-between text-xs font-semibold">
                          <span className="text-slate-300">Frequentist Singleton Pseudocount Bias E[ε]</span>
                          <span className="font-mono text-rose-300">{simBias.toFixed(3)}</span>
                        </div>
                        <input
                          type="range"
                          min={0}
                          max={0.025}
                          step={0.001}
                          value={simBias}
                          onChange={(e) => setSimBias(Number(e.target.value))}
                          className="mt-1 w-full accent-rose-400"
                        />
                      </div>
                      <div>
                        <div className="flex justify-between text-xs font-semibold">
                          <span className="text-slate-300">Unpruned Within-Gene LD |r|</span>
                          <span className="font-mono text-purple-300">{simLd.toFixed(2)}</span>
                        </div>
                        <input
                          type="range"
                          min={0}
                          max={0.5}
                          step={0.02}
                          value={simLd}
                          onChange={(e) => setSimLd(Number(e.target.value))}
                          className="mt-1 w-full accent-purple-400"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Interactive Drift Curve SVG */}
                  <div className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/80 p-5 lg:col-span-7">
                    <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-bold text-white">
                        Simulated Null False-Positive Inflation vs. Mutational Target Size
                      </span>
                      <div className="flex items-center gap-3 text-xs">
                        <span className="inline-flex items-center gap-1.5 text-rose-300">
                          <span className="h-2.5 w-2.5 rounded-full bg-rose-400" /> Standard Firth Meta
                        </span>
                        <span className="inline-flex items-center gap-1.5 text-emerald-300">
                          <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" /> Two-Eq. Bayesian BB
                        </span>
                      </div>
                    </div>

                    <svg viewBox="0 0 580 285" className="w-full">
                      {/* Grid */}
                      {[0, 10, 20, 30, 40].map((yv) => {
                        const sy = 240 - (yv / 48) * 205;
                        return (
                          <g key={yv}>
                            <line x1={55} y1={sy} x2={550} y2={sy} stroke="#1e293b" strokeWidth={1} />
                            <text x={47} y={sy + 4} textAnchor="end" fill="#94a3b8" fontSize="11" fontFamily="JetBrains Mono">
                              {yv}
                            </text>
                          </g>
                        );
                      })}
                      {/* Exome-wide significance cutoff (-log10 p = 5.6) */}
                      <line
                        x1={55}
                        y1={240 - (5.6 / 48) * 205}
                        x2={550}
                        y2={240 - (5.6 / 48) * 205}
                        stroke="#facc15"
                        strokeDasharray="5 4"
                        strokeWidth={1.3}
                      />
                      <text
                        x={546}
                        y={240 - (5.6 / 48) * 205 - 6}
                        textAnchor="end"
                        fill="#facc15"
                        fontSize="10.5"
                        fontFamily="Inter"
                        fontWeight="600"
                      >
                        Exome-wide cutoff (−log₁₀ p = 5.6)
                      </text>

                      {/* Axes */}
                      <line x1={55} y1={35} x2={55} y2={240} stroke="#475569" strokeWidth={1.5} />
                      <line x1={55} y1={240} x2={550} y2={240} stroke="#475569" strokeWidth={1.5} />

                      {/* Firth drift curve */}
                      <path
                        d={Array.from({ length: 45 }, (_, i) => {
                          const nv = (i / 44) * 8500;
                          const sx = 55 + (nv / 8500) * 495;
                          const sy = 240 - (driftScore(nv) / 48) * 205;
                          return `${i === 0 ? 'M' : 'L'} ${sx.toFixed(1)} ${sy.toFixed(1)}`;
                        }).join(' ')}
                        fill="none"
                        stroke="#fb7185"
                        strokeWidth={3}
                      />

                      {/* Pseudocount-free Beta-Binomial null curve (flat near 0!) */}
                      <path
                        d="M 55 236 L 550 236"
                        fill="none"
                        stroke="#4ade80"
                        strokeWidth={3}
                      />

                      {/* Reference gene landmarks */}
                      {[
                        { name: 'NOD2 (444)', n: 444, col: '#facc15' },
                        { name: 'MUC16 (4,499)', n: 4499, col: '#fb7185' },
                        { name: 'TTN (8,105)', n: 8105, col: '#f43f5e' },
                      ].map((g) => {
                        const sx = 55 + (g.n / 8500) * 495;
                        const yv = driftScore(g.n);
                        const sy = 240 - (yv / 48) * 205;
                        return (
                          <g key={g.name}>
                            <circle cx={sx} cy={sy} r={5.5} fill={g.col} stroke="#fff" strokeWidth={1.2} />
                            <text
                              x={g.n > 6500 ? sx - 10 : sx + 8}
                              y={Math.max(46, sy - 9)}
                              textAnchor={g.n > 6500 ? 'end' : 'start'}
                              fill={g.col}
                              fontSize="11"
                              fontWeight="700"
                              fontFamily="JetBrains Mono"
                            >
                              {g.name}: {yv.toFixed(1)}
                            </text>
                          </g>
                        );
                      })}

                      {/* Active slider probe */}
                      {(() => {
                        const sx = 55 + (simN / 8500) * 495;
                        const yv = driftScore(simN);
                        const sy = 240 - (yv / 48) * 205;
                        return (
                          <g>
                            <line x1={sx} y1={sy} x2={sx} y2={240} stroke="#38bdf8" strokeDasharray="3 3" strokeWidth={1.3} />
                            <circle cx={sx} cy={sy} r={7} fill="#38bdf8" stroke="#060913" strokeWidth={2} />
                            <circle cx={sx} cy={236} r={5} fill="#4ade80" stroke="#060913" strokeWidth={1.5} />
                          </g>
                        );
                      })()}

                      <text x={302} y={272} textAnchor="middle" fill="#cbd5e1" fontSize="11.5" fontWeight="600">
                        Number of Rare Coding Variants in Gene (n_g)
                      </text>
                      <text
                        x={16}
                        y={138}
                        textAnchor="middle"
                        fill="#cbd5e1"
                        fontSize="11.5"
                        fontWeight="600"
                        transform="rotate(-90 16 138)"
                      >
                        Null Inflation −log₁₀(p)
                      </text>
                    </svg>

                    <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
                      <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-2.5">
                        <div className="text-slate-400">Simulated Firth −log₁₀(p)</div>
                        <div className="mt-0.5 font-mono text-base font-bold text-rose-300">
                          {driftScore(simN).toFixed(1)}
                        </div>
                      </div>
                      <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-2.5">
                        <div className="text-slate-400">Empirical TTN log₁₀ BF</div>
                        <div className="mt-0.5 font-mono text-base font-bold text-emerald-300">
                          −1.23 to +0.54
                        </div>
                      </div>
                      <div className="col-span-2 rounded-lg border border-sky-500/30 bg-sky-500/10 p-2.5 sm:col-span-1">
                        <div className="text-slate-400">Surviving Giant Genes</div>
                        <div className="mt-0.5 font-mono text-base font-bold text-sky-300">
                          0 / 71 (All 7 Cohorts)
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ---------- STAGE 2: GREEDY LD PRUNING & QC ---------- */}
              {stage === 2 && (
                <div className="grid gap-6 lg:grid-cols-12">
                  <div className="space-y-4 lg:col-span-5">
                    <div>
                      <span className="font-mono text-xs font-semibold uppercase tracking-wider text-sky-400">
                        Clean Germline Coding Universe (Unified AF ≤ 0.001)
                      </span>
                      <h3 className="mt-1 text-xl font-bold text-white">
                        Strict Consequence QC, <code className="text-rose-300">IGLL5</code> Filter &amp; Greedy{' '}
                        <MathTex tex="|r| \le 0.05" /> Pruning
                      </h3>
                    </div>

                    <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-950/75 p-4 text-sm">
                      {[
                        { ok: true, label: 'Predicted Loss-of-Function (stop, frameshift, splice)' },
                        { ok: true, label: 'Missense (scored by AlphaMissense + MPC constraint)' },
                        { ok: true, label: 'Inframe indels passing cohort variant QC' },
                        { ok: false, label: 'Synonymous & non-coding splice-region variants excluded' },
                        {
                          ok: false,
                          label: 'IGLL5 (chr22q11.22) excluded: B-cell AID hypermutation & IGLL1 paralog misalignment (audited separately)',
                        },
                      ].map((row) => (
                        <div key={row.label} className="flex items-start gap-2.5">
                          {row.ok ? (
                            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                          ) : (
                            <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                          )}
                          <span className={row.ok ? 'text-slate-200' : 'text-slate-400'}>{row.label}</span>
                        </div>
                      ))}
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          setPruneStep(0);
                          setPrunePlaying(true);
                        }}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3.5 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
                      >
                        <Play className="h-3.5 w-3.5" /> Animate Pruning
                      </button>
                      {[0, 1, 2, 3].map((s) => (
                        <button
                          key={s}
                          type="button"
                          onClick={() => {
                            setPrunePlaying(false);
                            setPruneStep(s as 0 | 1 | 2 | 3);
                          }}
                          className={`rounded-lg border px-2.5 py-1.5 font-mono text-xs font-semibold transition ${
                            pruneStep === s
                              ? 'border-sky-400 bg-sky-500/20 text-sky-200'
                              : 'border-slate-700 bg-slate-900 text-slate-400 hover:text-white'
                          }`}
                        >
                          Step {s}
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Interactive Correlation Graph SVG */}
                  <div className="rounded-xl border border-slate-800 bg-slate-950/85 p-5 lg:col-span-7">
                    <div className="mb-2 flex items-center justify-between">
                      <span className="text-sm font-bold text-white">
                        Within-Gene Genotype Correlation Graph (MAC-Ordered Greedy Anchor Selection)
                      </span>
                      <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-emerald-300">
                        0 B LD stored on disk
                      </span>
                    </div>
                    <p className="mb-3 text-xs text-slate-400">
                      {pruneStep === 0 && 'Initial coding variants in gene: coupled haplotypes share |r| > 0.05 edges.'}
                      {pruneStep === 1 && 'Step 1: Select highest-MAC anchor (MAC = 42) and prune its |r| > 0.05 neighbors (MAC = 11, 7).'}
                      {pruneStep === 2 && 'Step 2: Select next unpruned anchor (MAC = 19) and prune its |r| > 0.05 neighbors (MAC = 4, 3).'}
                      {pruneStep === 3 && 'Complete: Only mutually independent coding anchors (|r| ≤ 0.05) enter Equations 1 & 2.'}
                    </p>

                    <svg viewBox="0 0 620 270" className="w-full">
                      {/* Edges */}
                      {[
                        { x1: 145, y1: 100, x2: 75, y2: 195, grp: 1, r: '0.42' },
                        { x1: 145, y1: 100, x2: 225, y2: 190, grp: 1, r: '0.29' },
                        { x1: 75, y1: 195, x2: 225, y2: 190, grp: 1, r: '0.18' },
                        { x1: 370, y1: 92, x2: 310, y2: 196, grp: 2, r: '0.31' },
                        { x1: 370, y1: 92, x2: 455, y2: 190, grp: 2, r: '0.14' },
                      ].map((e, idx) => {
                        const pruned = (e.grp === 1 && pruneStep >= 1) || (e.grp === 2 && pruneStep >= 2);
                        return (
                          <g key={idx}>
                            <line
                              x1={e.x1}
                              y1={e.y1}
                              x2={e.x2}
                              y2={e.y2}
                              stroke={pruned ? '#475569' : '#fb7185'}
                              strokeWidth={pruned ? 1.3 : 2.5}
                              strokeDasharray={pruned ? '5 5' : undefined}
                              opacity={pruned ? 0.28 : 0.9}
                            />
                            {!pruned && (
                              <text
                                x={(e.x1 + e.x2) / 2}
                                y={(e.y1 + e.y2) / 2 - 6}
                                textAnchor="middle"
                                fill="#fda4af"
                                fontSize="10.5"
                                fontFamily="JetBrains Mono"
                              >
                                |r|={e.r}
                              </text>
                            )}
                          </g>
                        );
                      })}

                      {/* Nodes */}
                      {[
                        { x: 145, y: 100, r: 22, mac: 'MAC=42', sub: 'Anchor 1', keep: true, activeAt: 1, grp: 1 },
                        { x: 75, y: 195, r: 14, mac: 'MAC=7', sub: 'Pruned', keep: false, activeAt: 1, grp: 1 },
                        { x: 225, y: 190, r: 15, mac: 'MAC=11', sub: 'Pruned', keep: false, activeAt: 1, grp: 1 },
                        { x: 370, y: 92, r: 20, mac: 'MAC=19', sub: 'Anchor 2', keep: true, activeAt: 2, grp: 2 },
                        { x: 310, y: 196, r: 13, mac: 'MAC=4', sub: 'Pruned', keep: false, activeAt: 2, grp: 2 },
                        { x: 455, y: 190, r: 12, mac: 'MAC=3', sub: 'Pruned', keep: false, activeAt: 2, grp: 2 },
                        { x: 545, y: 112, r: 17, mac: 'MAC=9', sub: 'Independent', keep: true, activeAt: 3, grp: 3 },
                      ].map((n) => {
                        const isPruned = !n.keep && pruneStep >= n.activeAt;
                        const isKept = n.keep && pruneStep >= n.activeAt;
                        const fill = isKept ? '#38bdf8' : isPruned ? '#1e293b' : n.keep ? '#e2e8f0' : '#fb7185';
                        return (
                          <g key={n.mac} opacity={isPruned ? 0.28 : 1}>
                            {isKept && (
                              <circle cx={n.x} cy={n.y} r={n.r + 9} fill="#38bdf8" opacity={0.18} />
                            )}
                            <circle cx={n.x} cy={n.y} r={n.r} fill={fill} stroke="#ffffff" strokeWidth={1.6} />
                            <text
                              x={n.x}
                              y={n.y + 4}
                              textAnchor="middle"
                              fill={isPruned ? '#94a3b8' : '#060913'}
                              fontSize="9.5"
                              fontWeight="800"
                              fontFamily="JetBrains Mono"
                            >
                              {n.mac.replace('MAC=', '')}
                            </text>
                            <text
                              x={n.x}
                              y={n.y + n.r + 16}
                              textAnchor="middle"
                              fill={isKept ? '#38bdf8' : isPruned ? '#64748b' : '#cbd5e1'}
                              fontSize="10.5"
                              fontWeight="700"
                              fontFamily="Inter"
                            >
                              {isPruned ? '✕ Pruned' : isKept ? `✓ ${n.sub}` : n.mac}
                            </text>
                          </g>
                        );
                      })}
                    </svg>
                  </div>
                </div>
              )}

              {/* ---------- STAGE 3: 4-AXIS PREDICTOR & DRIVER SANDBOX ---------- */}
              {stage === 3 && (
                <div className="space-y-5">
                  {/* Top equation banner */}
                  <div className="rounded-xl border border-amber-400/30 bg-slate-950/90 px-4 py-3 text-center">
                    <MathTex
                      display
                      tex="\theta_i \;=\; \textcolor{#38bdf8}{\alpha_g} \;+\; \textcolor{#fb7185}{\beta_{\mathrm{LoF}}\,\mathbb{I}(\mathrm{pLoF}_i)} \;+\; \textcolor{#facc15}{\beta_{\mathrm{AM}}\,x_{\mathrm{AM},i}} \;+\; \textcolor{#c084fc}{\beta_{\mathrm{con}}\,x_{\mathrm{con},i}}"
                    />
                    <div className="mt-1 flex flex-wrap items-center justify-center gap-2 text-xs">
                      <span className="rounded-full border border-sky-400/40 bg-sky-500/15 px-2.5 py-0.5 font-semibold text-sky-300">
                        Baseline Intercept (α_g)
                      </span>
                      <span className="rounded-full border border-rose-400/40 bg-rose-500/15 px-2.5 py-0.5 font-semibold text-rose-300">
                        Slope of pLoF (β_LoF)
                      </span>
                      <span className="rounded-full border border-amber-400/40 bg-amber-400/15 px-2.5 py-0.5 font-semibold text-amber-300">
                        Slope of AlphaMissense (β_AM)
                      </span>
                      <span className="rounded-full border border-purple-400/40 bg-purple-500/15 px-2.5 py-0.5 font-semibold text-purple-300">
                        Slope of Constraint (β_con)
                      </span>
                    </div>
                  </div>

                  {/* Clickable Real-Gene Presets */}
                  <div>
                    <div className="mb-2 flex items-center justify-between text-xs text-slate-400">
                      <span className="font-semibold uppercase tracking-wider text-slate-300">
                        Load Real Gene-Cohort Preset (Notice CACNA1A Switching From AM Slope in DEE → Constraint Slope in GGE!)
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {PRESET_GENES.map((p, idx) => {
                        const active = selectedPresetIdx === idx && !isCustomSlider;
                        return (
                          <button
                            key={`${p.gene}-${p.cohort}`}
                            type="button"
                            onClick={() => setSelectedPresetIdx(idx)}
                            className={`rounded-lg border px-2.5 py-1.5 text-left text-xs transition ${
                              active
                                ? 'border-amber-400 bg-amber-400/20 text-amber-200 shadow'
                                : 'border-slate-700/90 bg-slate-900/80 text-slate-300 hover:border-slate-500 hover:text-white'
                            }`}
                          >
                            <span className="font-mono font-bold">{p.gene}</span>{' '}
                            <span className="text-[11px] opacity-80">({p.cohort})</span>
                            <span className="ml-1.5 hidden text-[10px] text-slate-400 sm:inline">
                              · {p.tag}
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  {/* Two columns: Live Dose-Response Curve + Exact 4-Axis BF Decomposition */}
                  <div className="grid gap-5 lg:grid-cols-12">
                    {/* Left: Interactive Dose-Response Curve & Sliders */}
                    <div className="rounded-xl border border-slate-800 bg-slate-950/85 p-4 lg:col-span-7">
                      <div className="mb-2 flex items-center justify-between">
                        <span className="text-sm font-bold text-white">
                          Predicted Variant Log-Odds Effect <MathTex tex="\theta_i" /> vs. Moderator Score
                        </span>
                        <span className="font-mono text-[11px] text-slate-400">
                          x = −ln(1 − p) ∈ [0, 4.61]
                        </span>
                      </div>

                      <svg viewBox="0 0 460 250" className="w-full">
                        {/* Grid & zero line */}
                        <line
                          x1={54}
                          y1={doseCurve.toSvgY(0)}
                          x2={410}
                          y2={doseCurve.toSvgY(0)}
                          stroke="#475569"
                          strokeDasharray="4 4"
                          strokeWidth={1.2}
                        />
                        <line x1={54} y1={26} x2={54} y2={222} stroke="#475569" strokeWidth={1.4} />
                        <line x1={54} y1={222} x2={410} y2={222} stroke="#475569" strokeWidth={1.4} />

                        {/* Baseline intercept horizontal reference */}
                        <line
                          x1={54}
                          y1={doseCurve.toSvgY(alphaVal)}
                          x2={410}
                          y2={doseCurve.toSvgY(alphaVal)}
                          stroke="#38bdf8"
                          strokeDasharray="5 4"
                          strokeWidth={1.6}
                          opacity={0.75}
                        />
                        <circle
                          cx={54}
                          cy={doseCurve.toSvgY(alphaVal)}
                          r={5}
                          fill="#38bdf8"
                          stroke="#060913"
                          strokeWidth={1.5}
                        />

                        {/* AlphaMissense slope line */}
                        <path d={doseCurve.pathAm} fill="none" stroke="#facc15" strokeWidth={2.8} />
                        {/* Constraint slope line */}
                        <path d={doseCurve.pathCon} fill="none" stroke="#c084fc" strokeWidth={2.5} strokeDasharray="6 3" />
                        {/* Joint AM + Con */}
                        <path d={doseCurve.pathBoth} fill="none" stroke="#4ade80" strokeWidth={1.6} opacity={0.55} />

                        {/* pLoF indicator point on right edge */}
                        <line
                          x1={422}
                          y1={doseCurve.toSvgY(alphaVal)}
                          x2={422}
                          y2={doseCurve.toSvgY(doseCurve.plofY)}
                          stroke="#fb7185"
                          strokeWidth={3}
                        />
                        <circle
                          cx={422}
                          cy={doseCurve.toSvgY(doseCurve.plofY)}
                          r={6}
                          fill="#fb7185"
                          stroke="#fff"
                          strokeWidth={1.3}
                        />
                        <text
                          x={422}
                          y={Math.max(18, doseCurve.toSvgY(doseCurve.plofY) - 10)}
                          textAnchor="middle"
                          fill="#fda4af"
                          fontSize="10"
                          fontWeight="700"
                          fontFamily="JetBrains Mono"
                        >
                          pLoF
                        </text>

                        {/* Axis labels */}
                        {[0, 1, 2, 3, 4.6].map((xv) => (
                          <text
                            key={xv}
                            x={doseCurve.toSvgX(xv)}
                            y={236}
                            textAnchor="middle"
                            fill="#94a3b8"
                            fontSize="10"
                            fontFamily="JetBrains Mono"
                          >
                            {xv === 4.6 ? '4.61' : xv}
                          </text>
                        ))}
                        <text x={46} y={doseCurve.toSvgY(0) + 4} textAnchor="end" fill="#94a3b8" fontSize="10" fontFamily="JetBrains Mono">
                          0
                        </text>
                        <text x={46} y={doseCurve.toSvgY(alphaVal) + 4} textAnchor="end" fill="#38bdf8" fontSize="10" fontWeight="700" fontFamily="JetBrains Mono">
                          α
                        </text>
                        <text x={232} y={248} textAnchor="middle" fill="#cbd5e1" fontSize="10.5" fontWeight="600">
                          Functional Score x_AM (gold) / x_con (purple)  •  pLoF jump (coral)
                        </text>
                      </svg>

                      {/* 4 Parameter Sliders */}
                      <div className="mt-2 grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
                        {[
                          { label: 'α_g (Intercept)', val: alphaVal, set: setAlphaVal, col: 'text-sky-300', accent: 'accent-sky-400' },
                          { label: 'β_LoF (pLoF)', val: betaLof, set: setBetaLof, col: 'text-rose-300', accent: 'accent-rose-400' },
                          { label: 'β_AM (AM)', val: betaAm, set: setBetaAm, col: 'text-amber-300', accent: 'accent-amber-400' },
                          { label: 'β_con (Con)', val: betaCon, set: setBetaCon, col: 'text-purple-300', accent: 'accent-purple-400' },
                        ].map((s) => (
                          <div key={s.label} className="rounded-lg border border-slate-800 bg-slate-900/70 p-2">
                            <div className="flex justify-between font-mono text-[11px]">
                              <span className="text-slate-400">{s.label.split(' ')[0]}</span>
                              <span className={`font-bold ${s.col}`}>
                                {s.val >= 0 ? '+' : ''}
                                {s.val.toFixed(2)}
                              </span>
                            </div>
                            <input
                              type="range"
                              min={-1.2}
                              max={1.6}
                              step={0.02}
                              value={s.val}
                              onChange={(e) => {
                                setIsCustomSlider(true);
                                s.set(Number(e.target.value));
                              }}
                              className={`mt-1 w-full ${s.accent}`}
                            />
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Right: Exact 4-Axis Bayes Factor Attribution Card for Selected Gene */}
                    <div className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/85 p-5 lg:col-span-5">
                      {activePresetRow ? (
                        <>
                          <div>
                            <div className="flex items-start justify-between gap-2">
                              <div>
                                <div className="flex items-center gap-2">
                                  <span className="font-mono text-xl font-extrabold text-white">
                                    {activePresetRow.gene}
                                  </span>
                                  <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-xs font-bold text-slate-200">
                                    {activePresetRow.cohort}
                                  </span>
                                </div>
                                <div className="mt-1 text-xs text-slate-400">
                                  {activePresetRow.portal_host} p ={' '}
                                  <span className="font-mono text-rose-300">
                                    {fmtP(activePresetRow.portal_grp_p ?? activePresetRow.portal_min_p)}
                                  </span>{' '}
                                  · {activePresetRow.n_variants} coding sites ({activePresetRow.n_cov_meta} Eq.1 +{' '}
                                  {activePresetRow.n_betabinom} Eq.2)
                                </div>
                              </div>
                              <div className="text-right">
                                <div className="text-[11px] uppercase text-slate-400">log₁₀ BF_joint</div>
                                <div className="font-mono text-xl font-extrabold text-emerald-400">
                                  +{activePresetRow.bf_joint.toFixed(2)}
                                </div>
                              </div>
                            </div>

                            {/* Primary Driver Attribution Banner */}
                            <div
                              className={`mt-3 rounded-lg border px-3 py-2 text-xs font-bold ${
                                DRIVER_STYLE[activePresetRow.primary_driver].bg
                              } ${DRIVER_STYLE[activePresetRow.primary_driver].border} ${
                                DRIVER_STYLE[activePresetRow.primary_driver].text
                              }`}
                            >
                              Primary Driver: {activePresetRow.primary_driver}
                              {activePresetRow.is_multi_driver && (
                                <span className="ml-2 rounded bg-slate-950/50 px-1.5 py-0.5 text-[10px] text-white">
                                  Multi-Axis: {activePresetRow.driver_profile}
                                </span>
                              )}
                            </div>

                            {/* Exact 4-Axis Horizontal Meter Stack */}
                            <div className="mt-4 space-y-3">
                              {(() => {
                                const axes = [
                                  {
                                    name: 'Baseline Intercept (BF_α)',
                                    val: activePresetRow.bf_intercept,
                                    map: `α̂ = ${activePresetRow.alpha_map >= 0 ? '+' : ''}${activePresetRow.alpha_map.toFixed(2)}`,
                                    col: '#38bdf8',
                                    text: 'text-sky-300',
                                  },
                                  {
                                    name: 'Slope of pLoF (M1)',
                                    val: activePresetRow.bf_lof,
                                    map: `β̂_LoF = ${activePresetRow.beta_plof_map >= 0 ? '+' : ''}${activePresetRow.beta_plof_map.toFixed(2)}`,
                                    col: '#fb7185',
                                    text: 'text-rose-300',
                                  },
                                  {
                                    name: 'Slope of AlphaMissense (M2)',
                                    val: activePresetRow.bf_am,
                                    map: `β̂_AM = ${activePresetRow.beta_am_map >= 0 ? '+' : ''}${activePresetRow.beta_am_map.toFixed(2)}`,
                                    col: '#facc15',
                                    text: 'text-amber-300',
                                  },
                                  {
                                    name: 'Slope of Constraint (M3)',
                                    val: activePresetRow.bf_con,
                                    map: `β̂_con = ${activePresetRow.beta_con_map >= 0 ? '+' : ''}${activePresetRow.beta_con_map.toFixed(2)}`,
                                    col: '#c084fc',
                                    text: 'text-purple-300',
                                  },
                                ];
                                const maxAbs = Math.max(3.5, ...axes.map((a) => Math.max(0, a.val)));
                                return axes.map((a) => {
                                  const pct = Math.max(0, Math.min(100, (Math.max(0, a.val) / maxAbs) * 100));
                                  return (
                                    <div key={a.name}>
                                      <div className="mb-1 flex items-center justify-between text-xs">
                                        <span className="font-semibold text-slate-200">{a.name}</span>
                                        <span className="font-mono">
                                          <span className="mr-2 text-[11px] text-slate-400">{a.map}</span>
                                          <span className={`font-bold ${a.val >= 1.0 ? a.text : 'text-slate-400'}`}>
                                            {a.val >= 0 ? '+' : ''}
                                            {a.val.toFixed(2)}
                                          </span>
                                        </span>
                                      </div>
                                      <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
                                        <div
                                          className="h-full rounded-full transition-all duration-300"
                                          style={{ width: `${pct}%`, backgroundColor: a.col }}
                                        />
                                      </div>
                                    </div>
                                  );
                                });
                              })()}
                            </div>
                          </div>

                          <p className="mt-4 rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-xs leading-relaxed text-slate-300">
                            <span className="font-bold text-slate-100">Mechanism: </span>
                            {activePresetRow.bio_note ||
                              `Best nested slope subset: ${activePresetRow.best_slope_model} (log₁₀ BF = ${activePresetRow.best_slope_bf >= 0 ? '+' : ''}${activePresetRow.best_slope_bf.toFixed(2)}).`}
                          </p>
                        </>
                      ) : (
                        <div className="text-sm text-slate-400">Loading gene preset data...</div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* ---------- STAGE 4: EXOME-WIDE CALIBRATION MORPH ---------- */}
              {stage === 4 && (
                <div className="space-y-4">
                  {/* Cohort Tabs + Morph Slider Controls */}
                  <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                    <div className="flex flex-wrap gap-1.5">
                      {COHORT_ORDER.map((c) => (
                        <button
                          key={c}
                          type="button"
                          onClick={() => setMorphCohort(c)}
                          className={`rounded-lg border px-3 py-1.5 font-mono text-xs font-bold transition ${
                            morphCohort === c
                              ? 'border-emerald-400 bg-emerald-500/20 text-emerald-200'
                              : 'border-slate-700 bg-slate-900 text-slate-400 hover:text-white'
                          }`}
                        >
                          {c}
                        </button>
                      ))}
                    </div>

                    <div className="flex flex-wrap items-center gap-3">
                      <button
                        type="button"
                        onClick={() => {
                          if (morphPlaying) {
                            setMorphPlaying(false);
                          } else {
                            if (morphPct >= 99) setMorphPct(0);
                            setMorphPlaying(true);
                          }
                        }}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3.5 py-1.5 text-xs font-bold text-slate-950 hover:bg-emerald-400"
                      >
                        {morphPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                        {morphPlaying ? 'Pause' : 'Play Calibration Morph'}
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setMorphPlaying(false);
                          setMorphPct(0);
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs font-semibold text-slate-300 hover:text-white"
                      >
                        <RotateCcw className="h-3.5 w-3.5" /> Reset (0%)
                      </button>
                      <div className="flex items-center gap-2 text-xs">
                        <span className="text-slate-400">Frequentist</span>
                        <input
                          type="range"
                          min={0}
                          max={100}
                          value={morphPct}
                          onChange={(e) => {
                            setMorphPlaying(false);
                            setMorphPct(Number(e.target.value));
                          }}
                          className="w-32 accent-emerald-400 sm:w-44"
                        />
                        <span className="font-mono font-bold text-emerald-300">{morphPct}%</span>
                      </div>
                    </div>
                  </div>

                  {/* Interactive Canvas Container */}
                  <div className="relative overflow-hidden rounded-xl border border-slate-800 bg-[#070b15]">
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 bg-slate-950/70 px-4 py-2 text-xs">
                      <span className="font-bold text-white">
                        {COHORT_LABELS[morphCohort]} · Unified AF ≤ 0.001
                      </span>
                      <div className="flex flex-wrap items-center gap-3 text-[11px]">
                        <span className="text-sky-300">● Baseline Intercept</span>
                        <span className="text-rose-300">● pLoF Slope</span>
                        <span className="text-amber-300">● AM Slope</span>
                        <span className="text-purple-300">● Constraint Slope</span>
                        <span className="text-rose-400">◆ Giant Gene (n ≥ 1,500)</span>
                        <span className="text-amber-300">★ TTN</span>
                      </div>
                    </div>

                    <canvas
                      ref={canvasRef}
                      onMouseMove={handleCanvasMove}
                      onMouseLeave={() => setHoveredPt(null)}
                      className="block h-auto w-full cursor-crosshair"
                      style={{ aspectRatio: '900 / 430' }}
                    />

                    {/* Hover Tooltip */}
                    {hoveredPt && (
                      <div
                        className="pointer-events-none absolute z-20 w-64 rounded-xl border border-slate-700 bg-slate-950/95 p-3 text-xs shadow-2xl backdrop-blur"
                        style={{
                          left: Math.min(hoveredPt.x + 14, 580),
                          top: Math.max(44, hoveredPt.y - 20),
                        }}
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-mono text-sm font-extrabold text-white">
                            {hoveredPt.pt[0]}
                          </span>
                          <span className="font-mono text-[11px] text-slate-400">
                            n = {hoveredPt.pt[8].toLocaleString()}
                          </span>
                        </div>
                        <div className="mt-1.5 grid grid-cols-2 gap-1.5 font-mono text-[11px]">
                          <div className="rounded bg-slate-900 px-2 py-1">
                            <span className="text-slate-400">Orig −log₁₀p: </span>
                            <span className="font-bold text-rose-300">{hoveredPt.pt[1].toFixed(2)}</span>
                          </div>
                          <div className="rounded bg-slate-900 px-2 py-1">
                            <span className="text-slate-400">BF_joint: </span>
                            <span
                              className={`font-bold ${
                                hoveredPt.pt[2] >= 2 ? 'text-emerald-300' : 'text-slate-200'
                              }`}
                            >
                              {hoveredPt.pt[2] >= 0 ? '+' : ''}
                              {hoveredPt.pt[2].toFixed(2)}
                            </span>
                          </div>
                        </div>
                        <div className="mt-2 grid grid-cols-4 gap-1 text-center font-mono text-[10px]">
                          <div className="rounded bg-sky-500/10 py-1 text-sky-300">
                            <div>Int</div>
                            <div className="font-bold">{hoveredPt.pt[3].toFixed(2)}</div>
                          </div>
                          <div className="rounded bg-rose-500/10 py-1 text-rose-300">
                            <div>pLoF</div>
                            <div className="font-bold">{hoveredPt.pt[5].toFixed(2)}</div>
                          </div>
                          <div className="rounded bg-amber-400/10 py-1 text-amber-300">
                            <div>AM</div>
                            <div className="font-bold">{hoveredPt.pt[6].toFixed(2)}</div>
                          </div>
                          <div className="rounded bg-purple-500/10 py-1 text-purple-300">
                            <div>Con</div>
                            <div className="font-bold">{hoveredPt.pt[7].toFixed(2)}</div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* ===================== MODE B: 1080p 3B1B VIDEO THEATER ===================== */}
        {mode === 'video' && (
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950 shadow-2xl lg:col-span-8">
              <video
                ref={videoRef}
                controls
                playsInline
                preload="metadata"
                onTimeUpdate={(e) => setCurrentSec(e.currentTarget.currentTime)}
                className="aspect-video w-full bg-black"
                src="./video/bayesian_betabinom_3b1b_explainer.mp4"
              />
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 bg-slate-900/70 px-4 py-3 text-xs text-slate-300">
                <span>
                  1920×1080 Full HD · 24 fps H.264 + Neural Narration · Four-Axis Driver Decomposition
                </span>
                <a
                  href="./video/bayesian_betabinom_3b1b_explainer.mp4"
                  download
                  className="font-semibold text-sky-300 hover:text-sky-200 hover:underline"
                >
                  Download MP4
                </a>
              </div>
            </div>

            <div className="flex flex-col rounded-2xl border border-slate-800 bg-slate-950/90 p-4 lg:col-span-4">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-bold text-white">8-Chapter Navigation</h3>
                <span className="font-mono text-xs text-slate-400">
                  {chaptersData ? chaptersData.total_label : '4:15'}
                </span>
              </div>
              <div className="space-y-1.5 overflow-y-auto pr-1">
                {(chaptersData?.chapters || []).map((ch) => {
                  const active = currentSec >= ch.start_sec && currentSec < ch.end_sec;
                  return (
                    <button
                      key={ch.id}
                      type="button"
                      onClick={() => jumpToChapter(ch.start_sec)}
                      className={`w-full rounded-xl border p-2.5 text-left transition ${
                        active
                          ? 'border-amber-400/70 bg-amber-400/15'
                          : 'border-slate-800 bg-slate-900/60 hover:border-slate-700 hover:bg-slate-900'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-bold text-white">
                          {ch.id}. {ch.title}
                        </span>
                        <span className="shrink-0 rounded bg-slate-950/70 px-1.5 py-0.5 font-mono text-[10px] text-sky-300">
                          {ch.start_label}
                        </span>
                      </div>
                      <div className="mt-0.5 text-[11px] text-slate-400">{ch.subtitle}</div>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
};
