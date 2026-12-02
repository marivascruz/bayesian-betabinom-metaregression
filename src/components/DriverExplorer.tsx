import React, { useMemo, useState } from 'react';
import {
  Search,
  Download,
  ChevronDown,
  ChevronUp,
  Layers,
  Filter,
  ArrowUpDown,
} from 'lucide-react';
import {
  DiscoveryRow,
  PrimaryDriver,
  DRIVER_STYLE,
  fmtP,
} from '../types';

interface DriverExplorerProps {
  discoveries: DiscoveryRow[];
}

const ALL_DRIVERS: PrimaryDriver[] = [
  'Baseline Intercept',
  'Slope of pLoF',
  'Slope of AlphaMissense',
  'Slope of Constraint',
];

const COHORT_OPTIONS = ['ALL', 'IBD_FAMILY', 'EPI_FAMILY', 'IBD', 'CD', 'UC', 'EPI', 'DEE', 'GGE', 'NAFE'] as const;

type SortField = 'bf_joint' | 'bf_intercept' | 'bf_lof' | 'bf_am' | 'bf_con' | 'portal_min_p';

export const DriverExplorer: React.FC<DriverExplorerProps> = ({ discoveries }) => {
  const [cohortFilter, setCohortFilter] = useState<string>('ALL');
  const [driverFilter, setDriverFilter] = useState<PrimaryDriver | 'ALL'>('ALL');
  const [missedOnly, setMissedOnly] = useState<boolean>(false);
  const [multiOnly, setMultiOnly] = useState<boolean>(false);
  const [cleanRiskOnly, setCleanRiskOnly] = useState<boolean>(false);
  const [query, setQuery] = useState<string>('');
  const [sortBy, setSortBy] = useState<SortField>('bf_joint');
  const [sortDesc, setSortDesc] = useState<boolean>(true);
  const [expandedKey, setExpandedKey] = useState<string | null>('SLC6A1__GGE');

  // Compute clean germline 4-axis breakdown for IBD vs Epi25 architectural comparison card
  const archStats = useMemo(() => {
    const calc = (ds: 'IBD' | 'Epi25') => {
      const sub = discoveries.filter(
        (d) => d.dataset === ds && d.direction === 'Risk (+)' && d.qc_flag === 'Clean Germline'
      );
      const total = sub.length || 1;
      return {
        total: sub.length,
        counts: ALL_DRIVERS.map((drv) => {
          const n = sub.filter((d) => d.primary_driver === drv).length;
          return { driver: drv, n, pct: (n / total) * 100 };
        }),
      };
    };
    return { ibd: calc('IBD'), epi: calc('Epi25') };
  }, [discoveries]);

  // Compute per-driver counts under current non-driver filters
  const baseFiltered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return discoveries.filter((d) => {
      if (cohortFilter === 'IBD_FAMILY' && d.dataset !== 'IBD') return false;
      if (cohortFilter === 'EPI_FAMILY' && d.dataset !== 'Epi25') return false;
      if (
        cohortFilter !== 'ALL' &&
        cohortFilter !== 'IBD_FAMILY' &&
        cohortFilter !== 'EPI_FAMILY' &&
        d.cohort !== cohortFilter
      ) {
        return false;
      }
      if (missedOnly && !d.missed_portal) return false;
      if (multiOnly && !d.is_multi_driver) return false;
      if (cleanRiskOnly && (d.direction !== 'Risk (+)' || d.qc_flag !== 'Clean Germline')) {
        return false;
      }
      if (q) {
        const hay = `${d.gene} ${d.cohort} ${d.primary_driver} ${d.driver_profile} ${d.bio_note} ${d.qc_flag}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [discoveries, cohortFilter, missedOnly, multiOnly, cleanRiskOnly, query]);

  const driverCounts = useMemo(() => {
    const m: Record<string, number> = { ALL: baseFiltered.length };
    for (const drv of ALL_DRIVERS) {
      m[drv] = baseFiltered.filter((d) => d.primary_driver === drv).length;
    }
    return m;
  }, [baseFiltered]);

  const rows = useMemo(() => {
    const filtered =
      driverFilter === 'ALL'
        ? baseFiltered
        : baseFiltered.filter((d) => d.primary_driver === driverFilter);

    return [...filtered].sort((a, b) => {
      let av: number;
      let bv: number;
      if (sortBy === 'portal_min_p') {
        av = a.portal_grp_p ?? a.portal_min_p ?? 1.0;
        bv = b.portal_grp_p ?? b.portal_min_p ?? 1.0;
      } else {
        av = a[sortBy];
        bv = b[sortBy];
      }
      return sortDesc ? bv - av : av - bv;
    });
  }, [baseFiltered, driverFilter, sortBy, sortDesc]);

  const toggleSort = (field: SortField) => {
    if (sortBy === field) {
      setSortDesc((prev) => !prev);
    } else {
      setSortBy(field);
      setSortDesc(field !== 'portal_min_p');
    }
  };

  return (
    <section id="drivers" className="scroll-mt-20 border-t border-slate-800/80 py-14">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-amber-400/30 bg-amber-400/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-amber-300">
              <Layers className="h-3.5 w-3.5" />
              Explicit Four-Axis Meta-Regression Attribution
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              What Drives Every Association? (All 116 Discoveries, AF ≤ 0.001)
            </h2>
            <p className="mt-1.5 max-w-3xl text-sm text-slate-400">
              Every gene-cohort hit at <span className="font-mono text-slate-200">log₁₀(BF_joint) ≥ 2.0</span> is
              decomposed across four atomic drivers:{' '}
              <span className="font-semibold text-sky-300">Baseline Intercept (BF_α)</span>,{' '}
              <span className="font-semibold text-rose-300">Slope of pLoF (M1)</span>,{' '}
              <span className="font-semibold text-amber-300">Slope of AlphaMissense (M2)</span>, and{' '}
              <span className="font-semibold text-purple-300">Slope of Constraint (M3)</span>. Click any row to
              inspect full MAP slopes, M4–M7 synergy, and official portal comparison.
            </p>
          </div>
          <a
            href="./data/discoveries_4axis_af001.tsv"
            download="discoveries_4axis_af001.tsv"
            className="inline-flex shrink-0 items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-4 py-2.5 text-xs font-bold text-slate-200 transition hover:border-sky-400/50 hover:text-white"
          >
            <Download className="h-4 w-4 text-sky-400" />
            Download 4-Axis TSV (116 rows)
          </a>
        </div>

        {/* Architectural Contrast Card: IBD vs Epi25 Clean Positive Germline Risk */}
        <div className="mb-6 grid gap-4 md:grid-cols-2">
          {[
            {
              title: 'IBD Clean Positive Germline Risk',
              subtitle: `${archStats.ibd.total} hits across IBD, CD & UC • Baseline Intercept dominates (66.7%)`,
              data: archStats.ibd,
            },
            {
              title: 'Epilepsy Clean Positive Germline Risk',
              subtitle: `${archStats.epi.total} hits across EPI, DEE, GGE & NAFE • Functional Slopes dominate (69.4%)`,
              data: archStats.epi,
            },
          ].map((panel) => (
            <div
              key={panel.title}
              className="rounded-2xl border border-slate-800 bg-slate-950/85 p-5 shadow-lg"
            >
              <div className="flex items-baseline justify-between gap-2">
                <h3 className="text-sm font-bold text-white">{panel.title}</h3>
                <span className="font-mono text-xs text-slate-400">n = {panel.data.total}</span>
              </div>
              <p className="mt-0.5 text-xs text-slate-400">{panel.subtitle}</p>
              {/* Stacked Proportion Bar */}
              <div className="mt-3 flex h-4 w-full overflow-hidden rounded-full bg-slate-800">
                {panel.data.counts.map((c) =>
                  c.pct > 0 ? (
                    <div
                      key={c.driver}
                      title={`${c.driver}: ${c.n} (${c.pct.toFixed(1)}%)`}
                      style={{
                        width: `${c.pct}%`,
                        backgroundColor: DRIVER_STYLE[c.driver].hex,
                      }}
                      className="h-full transition-all"
                    />
                  ) : null
                )}
              </div>
              <div className="mt-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                {panel.data.counts.map((c) => (
                  <div key={c.driver} className="rounded-lg border border-slate-800/80 bg-slate-900/70 px-2.5 py-1.5">
                    <div className={`truncate text-[10px] font-semibold ${DRIVER_STYLE[c.driver].text}`}>
                      {DRIVER_STYLE[c.driver].short}
                    </div>
                    <div className="mt-0.5 font-mono text-xs font-bold text-white">
                      {c.n}{' '}
                      <span className="font-normal text-slate-400">({c.pct.toFixed(1)}%)</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>

        {/* Filter Controls */}
        <div className="mb-4 space-y-3 rounded-2xl border border-slate-800 bg-slate-950/85 p-4">
          {/* Primary Driver Pills */}
          <div className="flex flex-wrap items-center gap-2">
            <span className="mr-1 inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-400">
              <Filter className="h-3.5 w-3.5" /> Primary Driver:
            </span>
            <button
              type="button"
              onClick={() => setDriverFilter('ALL')}
              className={`rounded-lg border px-3 py-1.5 text-xs font-bold transition ${
                driverFilter === 'ALL'
                  ? 'border-white/50 bg-white/15 text-white'
                  : 'border-slate-700 bg-slate-900 text-slate-400 hover:text-white'
              }`}
            >
              All Drivers ({driverCounts.ALL})
            </button>
            {ALL_DRIVERS.map((drv) => {
              const st = DRIVER_STYLE[drv];
              const active = driverFilter === drv;
              return (
                <button
                  key={drv}
                  type="button"
                  onClick={() => setDriverFilter(active ? 'ALL' : drv)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-bold transition ${
                    active
                      ? `${st.border} ${st.bg} ${st.text} shadow`
                      : 'border-slate-700 bg-slate-900 text-slate-300 hover:border-slate-500 hover:text-white'
                  }`}
                >
                  <span
                    className="mr-1.5 inline-block h-2 w-2 rounded-full"
                    style={{ backgroundColor: st.hex }}
                  />
                  {drv} ({driverCounts[drv] || 0})
                </button>
              );
            })}
          </div>

          {/* Second Row: Cohort selector, Quick Toggles, Search */}
          <div className="flex flex-col gap-3 pt-1 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex flex-wrap items-center gap-2">
              <select
                value={cohortFilter}
                onChange={(e) => setCohortFilter(e.target.value)}
                aria-label="Cohort filter"
                className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-semibold text-slate-200 focus:border-sky-400 focus:outline-none"
              >
                {COHORT_OPTIONS.map((c) => (
                  <option key={c} value={c}>
                    {c === 'ALL'
                      ? 'All 7 Cohorts'
                      : c === 'IBD_FAMILY'
                      ? 'All IBD Family (IBD, CD, UC)'
                      : c === 'EPI_FAMILY'
                      ? 'All Epilepsy Family (EPI, DEE, GGE, NAFE)'
                      : `Cohort: ${c}`}
                  </option>
                ))}
              </select>

              <button
                type="button"
                onClick={() => setMissedOnly((v) => !v)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                  missedOnly
                    ? 'border-emerald-400/60 bg-emerald-500/20 text-emerald-200'
                    : 'border-slate-700 bg-slate-900 text-slate-400 hover:text-white'
                }`}
              >
                Missed on ibdseq / epi25
              </button>

              <button
                type="button"
                onClick={() => setMultiOnly((v) => !v)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                  multiOnly
                    ? 'border-amber-400/60 bg-amber-400/20 text-amber-200'
                    : 'border-slate-700 bg-slate-900 text-slate-400 hover:text-white'
                }`}
              >
                Multi-Axis Synergy (2+)
              </button>

              <button
                type="button"
                onClick={() => setCleanRiskOnly((v) => !v)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                  cleanRiskOnly
                    ? 'border-sky-400/60 bg-sky-500/20 text-sky-200'
                    : 'border-slate-700 bg-slate-900 text-slate-400 hover:text-white'
                }`}
              >
                Clean Germline Risk Only
              </button>
            </div>

            <div className="relative w-full lg:w-64">
              <Search className="pointer-events-none absolute left-3 top-2 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search gene, biology, driver..."
                className="w-full rounded-lg border border-slate-700 bg-slate-900 py-1.5 pl-9 pr-3 text-xs text-white placeholder-slate-500 focus:border-sky-400 focus:outline-none"
              />
            </div>
          </div>
        </div>

        {/* Results Table */}
        <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950/90 shadow-xl">
          <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900/60 px-4 py-2.5 text-xs text-slate-400">
            <span>
              Showing <strong className="text-white">{rows.length}</strong> of {discoveries.length} discoveries
              (click any row to expand full 4-axis breakdown &amp; MAP slopes)
            </span>
            <span className="hidden font-mono text-[11px] sm:inline">
              Inline bars: <span className="text-sky-300">Int</span> ·{' '}
              <span className="text-rose-300">pLoF</span> ·{' '}
              <span className="text-amber-300">AM</span> ·{' '}
              <span className="text-purple-300">Con</span>
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 bg-slate-900/40 text-[11px] uppercase tracking-wider text-slate-400">
                  <th className="px-4 py-3 font-semibold">Gene / Cohort</th>
                  <th className="px-3 py-3 font-semibold">
                    <button
                      type="button"
                      onClick={() => toggleSort('bf_joint')}
                      className="inline-flex items-center gap-1 hover:text-white"
                    >
                      log₁₀BF_joint <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </th>
                  <th className="px-3 py-3 font-semibold">Primary Driver &amp; Profile</th>
                  <th className="px-3 py-3 font-semibold">
                    <div className="flex items-center gap-2">
                      <button type="button" onClick={() => toggleSort('bf_intercept')} className="text-sky-300 hover:underline">Int</button>
                      <button type="button" onClick={() => toggleSort('bf_lof')} className="text-rose-300 hover:underline">pLoF</button>
                      <button type="button" onClick={() => toggleSort('bf_am')} className="text-amber-300 hover:underline">AM</button>
                      <button type="button" onClick={() => toggleSort('bf_con')} className="text-purple-300 hover:underline">Con</button>
                    </div>
                  </th>
                  <th className="px-3 py-3 font-semibold">
                    <button
                      type="button"
                      onClick={() => toggleSort('portal_min_p')}
                      className="inline-flex items-center gap-1 hover:text-white"
                    >
                      Portal p <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </th>
                  <th className="px-3 py-3 font-semibold">Status / Direction</th>
                  <th className="w-8 px-2 py-3" />
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {rows.map((r) => {
                  const rowKey = `${r.gene}__${r.cohort}`;
                  const isOpen = expandedKey === rowKey;
                  const st = DRIVER_STYLE[r.primary_driver];
                  const maxAxis = Math.max(
                    3.0,
                    r.bf_intercept,
                    r.bf_lof,
                    r.bf_am,
                    r.bf_con
                  );
                  return (
                    <React.Fragment key={rowKey}>
                      <tr
                        onClick={() => setExpandedKey(isOpen ? null : rowKey)}
                        className={`cursor-pointer transition ${
                          isOpen ? 'bg-slate-900/95' : 'hover:bg-slate-900/50'
                        }`}
                      >
                        <td className="whitespace-nowrap px-4 py-3">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-sm font-bold text-white">{r.gene}</span>
                            <span
                              className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${
                                r.dataset === 'IBD'
                                  ? 'bg-sky-500/15 text-sky-300'
                                  : 'bg-purple-500/15 text-purple-300'
                              }`}
                            >
                              {r.cohort}
                            </span>
                          </div>
                          <div className="mt-0.5 text-[11px] text-slate-400">
                            {r.n_variants} coding ({r.n_plof} pLoF)
                          </div>
                        </td>

                        <td className="whitespace-nowrap px-3 py-3 font-mono text-sm font-extrabold text-emerald-400">
                          +{r.bf_joint.toFixed(2)}
                        </td>

                        <td className="px-3 py-3">
                          <span
                            className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-bold ${st.bg} ${st.border} ${st.text}`}
                          >
                            {r.primary_driver}
                          </span>
                          {r.is_multi_driver && (
                            <div className="mt-1 text-[10px] font-medium text-slate-400">
                              Synergy: {r.driver_profile}
                            </div>
                          )}
                        </td>

                        {/* Inline 4-Axis Mini Bars */}
                        <td className="px-3 py-3">
                          <div className="grid w-44 grid-cols-4 gap-1.5 font-mono text-[10px]">
                            {[
                              { v: r.bf_intercept, col: '#38bdf8', tc: 'text-sky-300' },
                              { v: r.bf_lof, col: '#fb7185', tc: 'text-rose-300' },
                              { v: r.bf_am, col: '#facc15', tc: 'text-amber-300' },
                              { v: r.bf_con, col: '#c084fc', tc: 'text-purple-300' },
                            ].map((bar, idx) => {
                              const pct = Math.max(0, Math.min(100, (Math.max(0, bar.v) / maxAxis) * 100));
                              return (
                                <div key={idx}>
                                  <div className={`text-right ${bar.v >= 1.0 ? `${bar.tc} font-bold` : 'text-slate-500'}`}>
                                    {bar.v >= 0 ? `+${bar.v.toFixed(1)}` : bar.v.toFixed(1)}
                                  </div>
                                  <div className="mt-0.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                                    <div
                                      className="h-full rounded-full"
                                      style={{ width: `${pct}%`, backgroundColor: bar.col }}
                                    />
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        </td>

                        <td className="whitespace-nowrap px-3 py-3 font-mono text-xs">
                          <div className={r.missed_portal ? 'font-bold text-rose-300' : 'text-slate-400'}>
                            {fmtP(r.portal_grp_p ?? r.portal_min_p)}
                          </div>
                          <div className="text-[10px] text-slate-500">
                            {r.missed_portal ? 'Missed portal' : 'Portal sig.'}
                          </div>
                        </td>

                        <td className="whitespace-nowrap px-3 py-3">
                          <span
                            className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-bold ${
                              r.qc_flag.includes('CHIP')
                                ? 'bg-purple-500/20 text-purple-300'
                                : r.qc_flag.includes('Indel')
                                ? 'bg-slate-700 text-slate-300'
                                : r.direction === 'Risk (+)'
                                ? 'bg-emerald-500/15 text-emerald-300'
                                : 'bg-sky-500/15 text-sky-300'
                            }`}
                          >
                            {r.qc_flag !== 'Clean Germline' ? r.qc_flag : r.direction}
                          </span>
                        </td>

                        <td className="px-2 py-3 text-slate-400">
                          {isOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                        </td>
                      </tr>

                      {/* Expanded 4-Axis Inspector Drawer */}
                      {isOpen && (
                        <tr className="bg-slate-900/95">
                          <td colSpan={7} className="px-4 pb-5 pt-2">
                            <div className="grid gap-4 rounded-xl border border-slate-800 bg-slate-950/90 p-4 lg:grid-cols-12">
                              <div className="space-y-2 lg:col-span-5">
                                <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                                  Four Atomic Bayes Factors &amp; Signed MAP Estimates
                                </div>
                                {[
                                  {
                                    lbl: 'Baseline Intercept (BF_α)',
                                    bf: r.bf_intercept,
                                    map: `α̂ = ${r.alpha_map >= 0 ? '+' : ''}${r.alpha_map.toFixed(3)}`,
                                    col: '#38bdf8',
                                  },
                                  {
                                    lbl: 'Slope of pLoF (M1)',
                                    bf: r.bf_lof,
                                    map: `β̂_LoF = ${r.beta_plof_map >= 0 ? '+' : ''}${r.beta_plof_map.toFixed(3)}`,
                                    col: '#fb7185',
                                  },
                                  {
                                    lbl: 'Slope of AlphaMissense (M2)',
                                    bf: r.bf_am,
                                    map: `β̂_AM = ${r.beta_am_map >= 0 ? '+' : ''}${r.beta_am_map.toFixed(3)}`,
                                    col: '#facc15',
                                  },
                                  {
                                    lbl: 'Slope of Constraint (M3)',
                                    bf: r.bf_con,
                                    map: `β̂_con = ${r.beta_con_map >= 0 ? '+' : ''}${r.beta_con_map.toFixed(3)}`,
                                    col: '#c084fc',
                                  },
                                ].map((ax) => {
                                  const pct = Math.max(
                                    0,
                                    Math.min(100, (Math.max(0, ax.bf) / maxAxis) * 100)
                                  );
                                  return (
                                    <div key={ax.lbl}>
                                      <div className="flex justify-between text-xs">
                                        <span className="text-slate-300">{ax.lbl}</span>
                                        <span className="font-mono">
                                          <span className="mr-2 text-[11px] text-slate-400">{ax.map}</span>
                                          <span className="font-bold text-white">
                                            {ax.bf >= 0 ? '+' : ''}
                                            {ax.bf.toFixed(2)}
                                          </span>
                                        </span>
                                      </div>
                                      <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-800">
                                        <div
                                          className="h-full rounded-full"
                                          style={{ width: `${pct}%`, backgroundColor: ax.col }}
                                        />
                                      </div>
                                    </div>
                                  );
                                })}
                              </div>

                              <div className="space-y-3 lg:col-span-7">
                                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                                  {[
                                    { k: 'M4 (LoF+Con)', v: r.bf_m4 },
                                    { k: 'M5 (AM+LoF)', v: r.bf_m5 },
                                    { k: 'M6 (AM+Con)', v: r.bf_m6 },
                                    { k: 'M7 (All 3)', v: r.bf_m7 },
                                  ].map((m) => (
                                    <div
                                      key={m.k}
                                      className="rounded-lg border border-slate-800 bg-slate-900/80 px-2.5 py-2 font-mono"
                                    >
                                      <div className="text-[10px] text-slate-400">{m.k}</div>
                                      <div
                                        className={`mt-0.5 text-xs font-bold ${
                                          m.v >= 2.0 ? 'text-amber-300' : 'text-slate-200'
                                        }`}
                                      >
                                        {m.v >= 0 ? '+' : ''}
                                        {m.v.toFixed(2)}
                                      </div>
                                    </div>
                                  ))}
                                </div>

                                <div className="flex flex-wrap gap-2 text-[11px]">
                                  <span className="rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-300">
                                    Eq. 1 Cov-Meta: <strong className="font-mono text-sky-300">{r.n_cov_meta}</strong>
                                  </span>
                                  <span className="rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-300">
                                    Eq. 2 Beta-Binomial: <strong className="font-mono text-emerald-300">{r.n_betabinom}</strong>
                                  </span>
                                  <span className="rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-300">
                                    Portal Badge: <strong className="text-white">{r.portal_badge}</strong>
                                  </span>
                                  <span className="rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-300">
                                    Best Slope: <strong className="font-mono text-amber-300">{r.best_slope_model} ({r.best_slope_bf >= 0 ? '+' : ''}{r.best_slope_bf.toFixed(2)})</strong>
                                  </span>
                                </div>

                                {r.bio_note && (
                                  <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs leading-relaxed text-slate-200">
                                    <span className="font-bold text-sky-300">Biological Role: </span>
                                    {r.bio_note}
                                  </div>
                                )}
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
                {rows.length === 0 && (
                  <tr>
                    <td colSpan={7} className="px-4 py-10 text-center text-sm text-slate-400">
                      No discoveries match the current filters. Try clearing one of the filter toggles.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
};
