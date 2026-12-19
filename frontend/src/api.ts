export interface Transaction {
  id: number;
  date: string;
  description: string;
  amount: number;
  category: string;
  confidence: number;
  categorization_source: string;
}

export interface UploadResponse {
  dataset_id: string;
  transaction_count: number;
  date_from: string | null;
  date_to: string | null;
  skipped_rows: number;
}

export interface Summary {
  dataset_id: string;
  transaction_count: number;
  total_income: number;
  total_expenses: number;
  net: number;
  average_monthly_net: number;
  top_expense_categories: { category: string; total: number; count: number; share_of_expenses: number }[];
  monthly: { month: string; income: number; expenses: number; net: number }[];
  recurring: {
    description: string; category: string; occurrences: number;
    average_amount: number; median_interval_days: number;
    last_seen: string; next_expected: string | null;
  }[];
}

export interface Forecast {
  method: string;
  baseline_daily_net: number;
  trend_per_day: number;
  recurring_monthly_net: number;
  totals: Record<string, number>;
  points: { date: string; projected_net: number; cumulative_net: number }[];
  limitations: string[];
}

export interface Anomaly {
  type: string;
  severity: string;
  reason: string;
  transaction: Transaction;
}

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

async function json<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return fetch(`${API_BASE}/api/upload`, { method: "POST", body: form }).then((r) => json<UploadResponse>(r));
  },
  demo: () => fetch(`${API_BASE}/api/demo`, { method: "POST" }).then((r) => json<UploadResponse>(r)),
  summary: (id: string) => fetch(`${API_BASE}/api/datasets/${id}/summary`).then((r) => json<Summary>(r)),
  transactions: (id: string) => fetch(`${API_BASE}/api/datasets/${id}/transactions`).then((r) => json<Transaction[]>(r)),
  forecast: (id: string) => fetch(`${API_BASE}/api/datasets/${id}/forecast`).then((r) => json<Forecast>(r)),
  anomalies: (id: string) => fetch(`${API_BASE}/api/datasets/${id}/anomalies`).then((r) => json<Anomaly[]>(r)),
};

export const sar = (value: number) =>
  `${value.toLocaleString("en-US", { maximumFractionDigits: 0 })} SAR`;
