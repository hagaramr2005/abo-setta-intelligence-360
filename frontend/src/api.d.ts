export type Language = 'ar' | 'en';
export type Role = 'owner' | 'manager' | 'analyst' | 'technical';
export type DecisionStatus = 'pending' | 'under_review' | 'approved' | 'rejected' | 'postponed' | 'completed';
export type Cell = string | number | boolean | null;

export interface FilterScope {
  start?: string;
  end?: string;
  branch?: string;
  category?: string;
  product?: string;
  supplier?: string;
  customer?: string;
  representative?: string;
  status?: string;
  horizon?: number;
  lead_time?: number;
}

export interface Session {
  required: boolean;
  role: Role | null;
}

export interface Column {
  key: string;
  label: string;
  label_ar?: string | null;
  unit?: string | null;
}

export interface ReportTable {
  key: string;
  title: string;
  title_ar?: string | null;
  columns: Column[];
  rows: Record<string, unknown>[];
}

export interface Story {
  id: string;
  kind: 'sales' | 'stock' | 'cash' | 'opportunity';
  title: [string, string];
  explanation: [string, string];
  action: [string, string];
  limit: [string, string];
  value: number;
  unit: 'EGP' | 'count';
  page: string;
  table: string;
  severity: 'info' | 'medium' | 'high';
  start: string | null;
  end: string | null;
  freshness: string | null;
}

export interface Report {
  page: string;
  source_loaded: boolean;
  demo_mode: boolean;
  updated_at: string | null;
  data_version?: string | null;
  tables: ReportTable[];
  stories?: Story[];
}

export interface DecisionChange {
  state: DecisionStatus;
  note: string;
  confirmed: true;
  expected_revision: number;
  data_version: string;
}

export interface DecisionEvent {
  fingerprint: string;
  decision_id: string;
  revision: number;
  state: DecisionStatus;
  note: string;
  actor: string;
  created_at: string;
}

export function request(url: '/api/v1/session', options?: RequestInit): Promise<Session>;
export function request(url: `/api/v1/view/${string}`, options?: RequestInit): Promise<Report>;
export function request(url: `/api/v1/decisions/${string}`, options?: RequestInit): Promise<{events: DecisionEvent[]} | {revision: number; state: DecisionStatus}>;
export function request(url: string, options?: RequestInit): Promise<Record<string, unknown>>;
