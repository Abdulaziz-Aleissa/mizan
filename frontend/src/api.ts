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

import demoData from "./demo-data.json";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

/**
 * Static demo mode (GitHub Pages): the synthetic demo dataset is bundled at
 * build time from real backend outputs, so "Load demo data" works with no
 * server. CSV upload still needs the FastAPI backend (local or Docker).
 */
export const isStaticDemo = import.meta.env.VITE_STATIC_DEMO === "1";

const bundled = demoData as unknown as {
  upload: UploadResponse;
  summary: Summary;
  transactions: Transaction[];
  forecast: Forecast;
  anomalies: Anomaly[];
};

export const STATIC_UPLOAD_MESSAGE =
  "CSV upload needs the Mizan backend — run it locally or with Docker (see the README). This static demo only serves the bundled synthetic dataset.";

async function json<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  upload: async (file: File): Promise<UploadResponse> => {
    if (isStaticDemo) throw new Error(STATIC_UPLOAD_MESSAGE);
    const form = new FormData();
    form.append("file", file);
    return fetch(`${API_BASE}/api/upload`, { method: "POST", body: form }).then((r) => json<UploadResponse>(r));
  },
  demo: async (): Promise<UploadResponse> => {
    if (isStaticDemo) return bundled.upload;
    try {
      return await fetch(`${API_BASE}/api/demo`, { method: "POST" }).then((r) => json<UploadResponse>(r));
    } catch {
      // Backend unreachable (e.g. static hosting): serve the bundled
      // synthetic demo instead of failing.
      return bundled.upload;
    }
  },
  summary: (id: string) =>
    id === bundled.upload.dataset_id
      ? Promise.resolve(bundled.summary)
      : fetch(`${API_BASE}/api/datasets/${id}/summary`).then((r) => json<Summary>(r)),
  transactions: (id: string) =>
    id === bundled.upload.dataset_id
      ? Promise.resolve(bundled.transactions)
      : fetch(`${API_BASE}/api/datasets/${id}/transactions`).then((r) => json<Transaction[]>(r)),
  forecast: (id: string) =>
    id === bundled.upload.dataset_id
      ? Promise.resolve(bundled.forecast)
      : fetch(`${API_BASE}/api/datasets/${id}/forecast`).then((r) => json<Forecast>(r)),
  anomalies: (id: string) =>
    id === bundled.upload.dataset_id
      ? Promise.resolve(bundled.anomalies)
      : fetch(`${API_BASE}/api/datasets/${id}/anomalies`).then((r) => json<Anomaly[]>(r)),
};

export const sar = (value: number) =>
  `${value.toLocaleString("en-US", { maximumFractionDigits: 0 })} SAR`;
