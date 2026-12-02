import React, { useState } from 'react';
import { Dna, Sparkles } from 'lucide-react';
import { PathwaysData } from '../types';

interface PathwayExplorerProps {
  pathways: PathwaysData | null;
}

const SLICE_GROUPS: Array<{ label: string; slices: string[] }> = [
  { label: 'IBD Family', slices: ['IBD', 'CD', 'UC', 'ALL_IBD'] },
  { label: 'Epilepsy Family', slices: ['EPI', 'DEE', 'GGE', 'NAFE', 'ALL_EPI'] },
];

export const PathwayExplorer: React.FC<PathwayExplorerProps> = ({ pathways }) => {
  const [slice, setSlice] = useState<string>('DEE');
  const [thresh, setThresh] = useState<'2' | '3' | '4'>('2');
  const [libKind, setLibKind] = useState<'mech' | 'clin'>('mech');

  const bucket = pathways?.[slice]?.[thresh] ?? null;
  const rows = bucket ? (libKind === 'mech' ? bucket.mech : bucket.clin) : [];
  const maxFe = Math.max(50, ...rows.map((r) => r.fe));

  return (
    <section id="pathways" className="scroll-mt-20 border-t border-slate-800/80 py-14">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mb-6">
          <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-emerald-400/30 bg-emerald-500/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-emerald-300">
            <Dna className="h-3.5 w-3.5" />
            Exact-Universe Pathway Convergence
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Stratified Enrichment Across <span className="font-mono">log₁₀(BF_joint) ≥ 2, 3, 4</span>
          </h2>
          <p className="mt-1.5 max-w-3xl text-sm text-slate-400">
            Hypergeometric tests evaluated strictly against each cohort&apos;s exact LD-pruned coding universe
            (M ≈ 16.6k–17.2k genes at unified AF ≤ 0.001), paired with variant-count-matched fold enrichment (
            <span className="font-mono text-slate-300">FE_vc</span>) to verify zero residual gene-length bias.
          </p>
        </div>

        {/* Control Bar */}
        <div className="mb-6 flex flex-col gap-4 rounded-2xl border border-slate-800 bg-slate-950/85 p-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-3">
            {SLICE_GROUPS.map((grp) => (
              <div key={grp.label} className="flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  {grp.label}:
                </span>
                {grp.slices.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => setSlice(s)}
                    className={`rounded-lg border px-2.5 py-1 font-mono text-xs font-bold transition ${
                      slice === s
                        ? 'border-emerald-400 bg-emerald-500/20 text-emerald-200'
                        : 'border-slate-700 bg-slate-900 text-slate-400 hover:text-white'
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Threshold Pills */}
            <div className="inline-flex rounded-lg border border-slate-700 bg-slate-900 p-0.5">
              {(['2', '3', '4'] as const).map((t) => {
                const cnt = pathways?.[slice]?.[t]?.n_genes ?? 0;
                return (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setThresh(t)}
                    className={`rounded-md px-2.5 py-1 font-mono text-xs font-bold transition ${
                      thresh === t
                        ? 'bg-amber-400 text-slate-950'
                        : 'text-slate-300 hover:text-white'
                    }`}
                  >
                    log₁₀BF ≥ {t} ({cnt})
                  </button>
                );
              })}
            </div>

            {/* Ontology Toggle */}
            <div className="inline-flex rounded-lg border border-slate-700 bg-slate-900 p-0.5">
              <button
                type="button"
                onClick={() => setLibKind('mech')}
                className={`rounded-md px-2.5 py-1 text-xs font-bold transition ${
                  libKind === 'mech'
                    ? 'bg-sky-500 text-slate-950'
                    : 'text-slate-300 hover:text-white'
                }`}
              >
                Mechanistic
              </button>
              <button
                type="button"
                onClick={() => setLibKind('clin')}
                className={`rounded-md px-2.5 py-1 text-xs font-bold transition ${
                  libKind === 'clin'
                    ? 'bg-purple-400 text-slate-950'
                    : 'text-slate-300 hover:text-white'
                }`}
              >
                Clinical / HPO
              </button>
            </div>
          </div>
        </div>

        {/* Summary Strip + Pathway Bars */}
        {bucket && (
          <div className="rounded-2xl border border-slate-800 bg-slate-950/90 p-5 shadow-xl">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3 text-xs">
              <div className="flex flex-wrap items-center gap-4">
                <span className="font-mono text-sm font-bold text-white">
                  {slice} · log₁₀(BF_joint) ≥ {thresh}
                </span>
                <span className="text-slate-400">
                  Tested Universe M ={' '}
                  <strong className="font-mono text-slate-200">{bucket.M.toLocaleString()}</strong>
                </span>
                <span className="text-slate-400">
                  Significant Genes ={' '}
                  <strong className="font-mono text-emerald-300">{bucket.n_genes}</strong>
                </span>
                <span className="text-slate-400">
                  Mechanistic FDR &lt; 0.05 ={' '}
                  <strong className="font-mono text-amber-300">{bucket.n_mech_fdr05}</strong>
                </span>
              </div>
              <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                <Sparkles className="h-3 w-3 text-amber-300" />
                Bars scaled to Fold Enrichment (FE)
              </span>
            </div>

            {rows.length > 0 ? (
              <div className="space-y-3">
                {rows.map((r, idx) => {
                  const pct = Math.max(4, Math.min(100, (r.fe / maxFe) * 100));
                  const fdr05 = r.q < 0.05;
                  const fdr10 = !fdr05 && r.q < 0.1;
                  return (
                    <div
                      key={`${r.db}-${r.term}-${idx}`}
                      className="rounded-xl border border-slate-800/80 bg-slate-900/50 p-3.5 transition hover:border-slate-700"
                    >
                      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] font-bold text-sky-300">
                              {r.db}
                            </span>
                            <span className="text-sm font-bold text-white">{r.term}</span>
                            {fdr05 && (
                              <span className="rounded-full bg-emerald-500/20 px-2 py-0.5 font-mono text-[10px] font-bold text-emerald-300">
                                FDR &lt; 0.05
                              </span>
                            )}
                            {fdr10 && (
                              <span className="rounded-full bg-amber-400/20 px-2 py-0.5 font-mono text-[10px] font-bold text-amber-300">
                                FDR &lt; 0.10
                              </span>
                            )}
                          </div>
                        </div>

                        <div className="flex shrink-0 items-center gap-4 font-mono text-xs">
                          <span className="text-slate-400">
                            k/K = <strong className="text-slate-200">{r.k}/{r.K}</strong>
                          </span>
                          <span className="text-amber-300">
                            <strong>{r.fe.toFixed(1)}×</strong>{' '}
                            <span className="text-[10px] text-slate-400">
                              (vc: {r.fe_vc.toFixed(1)}×)
                            </span>
                          </span>
                          <span className="text-slate-300">
                            q = {r.q < 0.001 ? r.q.toExponential(1) : r.q.toFixed(3)}
                          </span>
                        </div>
                      </div>

                      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-800">
                        <div
                          className={`h-full rounded-full ${
                            fdr05
                              ? 'bg-gradient-to-r from-emerald-400 to-sky-400'
                              : 'bg-gradient-to-r from-amber-400/80 to-rose-400/80'
                          }`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>

                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {r.genes.map((g) => (
                          <span
                            key={g}
                            className="rounded border border-slate-700/80 bg-slate-950/80 px-2 py-0.5 font-mono text-[10px] text-slate-200"
                          >
                            {g}
                          </span>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="py-8 text-center text-sm text-slate-400">
                No {libKind === 'mech' ? 'mechanistic' : 'clinical/HPO'} terms with overlap k ≥ 2 at{' '}
                <span className="font-mono">log₁₀(BF_joint) ≥ {thresh}</span> in {slice}. Try lowering to log₁₀BF ≥ 2
                or ≥ 3.
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
};
