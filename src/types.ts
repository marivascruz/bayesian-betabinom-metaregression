export type PrimaryDriver =
  | 'Baseline Intercept'
  | 'Slope of pLoF'
  | 'Slope of AlphaMissense'
  | 'Slope of Constraint';

export type PrimaryKey = 'intercept' | 'lof' | 'am' | 'con';

export interface DiscoveryRow {
  dataset: 'IBD' | 'Epi25';
  cohort: 'IBD' | 'CD' | 'UC' | 'EPI' | 'DEE' | 'GGE' | 'NAFE';
  gene_id: string;
  gene: string;
  n_variants: number;
  n_plof: number;
  n_cov_meta: number;
  n_betabinom: number;
  bf_joint: number;
  bf_intercept: number;
  bf_beta_bma: number;
  bf_lof: number;
  bf_am: number;
  bf_con: number;
  bf_m4: number;
  bf_m5: number;
  bf_m6: number;
  bf_m7: number;
  alpha_map: number;
  beta_plof_map: number;
  beta_am_map: number;
  beta_con_map: number;
  portal_host: string;
  portal_grp_p: number | null;
  portal_min_p: number | null;
  missed_portal: boolean;
  portal_badge: string;
  qc_flag: string;
  bio_note: string;
  primary_driver: PrimaryDriver;
  primary_key: PrimaryKey;
  driver_profile: string;
  active_axes: string[];
  is_multi_driver: boolean;
  direction: string;
  best_slope_model: string;
  best_slope_bf: number;
}

export interface CohortCalibration {
  dataset: 'IBD' | 'Epi25';
  cohort: string;
  n_variants_total: number;
  n_cov_meta: number;
  lam_meta: number;
  phi_c: number;
  rho_c: number;
  tau0: number;
  giants_orig: number;
  giants_bf: number;
  ttn_orig: number;
  ttn_bf: number;
  bf2: number;
  bf3: number;
  bf4: number;
}

export interface Igll5AuditRow {
  cohort: string;
  n_variants: number;
  n_cov_meta: number;
  bf_intercept: number;
  bf_beta: number;
  bf_joint: number;
}

export interface CalibrationData {
  cohorts: CohortCalibration[];
  driver_counts: {
    all: Record<PrimaryDriver, number>;
    clean_risk: Record<PrimaryDriver, number>;
    total_hits: number;
    clean_risk_hits: number;
    novel_clean_risk_hits: number;
  };
  igll5_audit: Igll5AuditRow[];
}

export interface PathwayRow {
  db: string;
  term: string;
  k: number;
  K: number;
  fe: number;
  fe_vc: number;
  p: string;
  q: number;
  genes: string[];
}

export interface PathwayThresholdBucket {
  M: number;
  n_genes: number;
  n_mech_fdr05: number;
  mech: PathwayRow[];
  clin: PathwayRow[];
}

export type PathwaysData = Record<string, Record<'2' | '3' | '4', PathwayThresholdBucket>>;

// [gene, xp_plot, bfj, bfi, bfb, b_lof, b_am, b_con, n_var, is_giant]
export type ExomePointTuple = [
  string,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number
];

export interface CohortCloud {
  dataset: 'IBD' | 'Epi25';
  cohort: string;
  n_genes: number;
  orig_sig: number;
  bf2: number;
  bf3: number;
  bf4: number;
  giants_orig: number;
  giants_bf: number;
  ttn_orig: number;
  ttn_bf: number;
  pts: ExomePointTuple[];
}

export type ExomeCloudsData = Record<string, CohortCloud>;

export interface VideoChapter {
  id: number;
  title: string;
  subtitle: string;
  start_sec: number;
  end_sec: number;
  start_label: string;
  end_label: string;
}

export interface VideoChaptersData {
  total_duration_sec: number;
  total_label: string;
  chapters: VideoChapter[];
}

export const DRIVER_STYLE: Record<
  PrimaryDriver,
  {
    short: string;
    symbol: string;
    hex: string;
    bg: string;
    border: string;
    text: string;
    barBg: string;
  }
> = {
  'Baseline Intercept': {
    short: 'Baseline Intercept',
    symbol: 'α_g',
    hex: '#38bdf8',
    bg: 'bg-sky-500/15',
    border: 'border-sky-400/40',
    text: 'text-sky-300',
    barBg: 'bg-sky-400',
  },
  'Slope of pLoF': {
    short: 'Slope of pLoF',
    symbol: 'β_LoF',
    hex: '#fb7185',
    bg: 'bg-rose-500/15',
    border: 'border-rose-400/40',
    text: 'text-rose-300',
    barBg: 'bg-rose-400',
  },
  'Slope of AlphaMissense': {
    short: 'Slope of AM',
    symbol: 'β_AM',
    hex: '#facc15',
    bg: 'bg-amber-400/15',
    border: 'border-amber-400/40',
    text: 'text-amber-300',
    barBg: 'bg-amber-400',
  },
  'Slope of Constraint': {
    short: 'Slope of Constraint',
    symbol: 'β_con',
    hex: '#c084fc',
    bg: 'bg-purple-500/15',
    border: 'border-purple-400/40',
    text: 'text-purple-300',
    barBg: 'bg-purple-400',
  },
};

export function fmtP(p: number | null | undefined): string {
  if (p === null || p === undefined || Number.isNaN(p)) return '—';
  if (p >= 0.01) return p.toFixed(3);
  return p.toExponential(1).replace('e-0', 'e-');
}
