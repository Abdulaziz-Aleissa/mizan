import { useCallback, useEffect, useRef, useState } from "react";
import { api, isStaticDemo, sar, type Anomaly, type Forecast, type Summary, type Transaction } from "./api";

interface Dashboard {
  summary: Summary;
  transactions: Transaction[];
  forecast: Forecast;
  anomalies: Anomaly[];
}

function MonthlyChart({ monthly }: { monthly: Summary["monthly"] }) {
  const max = Math.max(...monthly.flatMap((m) => [m.income, m.expenses]), 1);
  const width = 640;
  const height = 220;
  const groupWidth = width / Math.max(monthly.length, 1);
  const barWidth = Math.min(28, groupWidth / 3);
  return (
    <svg viewBox={`0 0 ${width} ${height + 28}`} className="chart" role="img" aria-label="Monthly income versus expenses">
      {monthly.map((m, i) => {
        const x = i * groupWidth + groupWidth / 2;
        const incomeH = (m.income / max) * height;
        const expenseH = (m.expenses / max) * height;
        return (
          <g key={m.month}>
            <rect x={x - barWidth - 2} y={height - incomeH} width={barWidth} height={incomeH} rx={3} className="bar-income" />
            <rect x={x + 2} y={height - expenseH} width={barWidth} height={expenseH} rx={3} className="bar-expense" />
            <text x={x} y={height + 18} textAnchor="middle" className="chart-label">{m.month}</text>
          </g>
        );
      })}
    </svg>
  );
}

export default function App() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [source, setSource] = useState<string>("");

  const load = useCallback(async (datasetId: string) => {
    const [summary, transactions, forecast, anomalies] = await Promise.all([
      api.summary(datasetId),
      api.transactions(datasetId),
      api.forecast(datasetId),
      api.anomalies(datasetId),
    ]);
    setData({ summary, transactions, forecast, anomalies });
  }, []);

  const run = async (action: () => Promise<{ dataset_id: string }>, label: string) => {
    setLoading(true);
    setError(null);
    try {
      const uploaded = await action();
      setSource(label);
      await load(uploaded.dataset_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  const autoLoaded = useRef(false);
  useEffect(() => {
    // ?demo=1 auto-loads the synthetic demo (shareable links, screenshots).
    if (!autoLoaded.current && new URLSearchParams(window.location.search).get("demo") === "1") {
      autoLoaded.current = true;
      void run(api.demo, "Synthetic demo data");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="page">
      <header>
        <div className="brand">⚖️ Mizan <span>ميزان</span></div>
        <p className="tagline">Cashflow copilot for Saudi freelancers &amp; small businesses — upload a statement CSV, get clarity in seconds. No banking credentials, ever.</p>
      </header>

      <section className="panel upload-panel">
        <label className="upload-button">
          {loading ? "Working…" : "Upload statement CSV"}
          <input
            type="file"
            accept=".csv,text/csv"
            hidden
            disabled={loading}
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void run(() => api.upload(file), file.name);
            }}
          />
        </label>
        <button className="demo-button" disabled={loading} onClick={() => void run(api.demo, "Synthetic demo data")}>
          Load demo data
        </button>
        {source && <span className="source">Showing: {source}</span>}
        {isStaticDemo && <p className="muted">Static demo: bundled synthetic data only. CSV upload needs the local/Docker backend — see the README.</p>}
        {error && <p className="error">{error}</p>}
      </section>

      {!data && !loading && (
        <section className="panel empty">
          <h2>How it works</h2>
          <ol>
            <li>Export a CSV statement from your bank (Arabic or English headers both work).</li>
            <li>Mizan categorizes every transaction — transparent rules first, ML second, honest “Other” when unsure.</li>
            <li>See monthly cashflow, recurring commitments, a 90-day forecast, and anomalies worth a second look.</li>
          </ol>
        </section>
      )}

      {data && (
        <>
          <section className="cards">
            <div className="card"><span>Total income</span><strong className="positive">{sar(data.summary.total_income)}</strong></div>
            <div className="card"><span>Total expenses</span><strong className="negative">{sar(data.summary.total_expenses)}</strong></div>
            <div className="card"><span>Net</span><strong className={data.summary.net >= 0 ? "positive" : "negative"}>{sar(data.summary.net)}</strong></div>
            <div className="card"><span>Avg monthly net</span><strong>{sar(data.summary.average_monthly_net)}</strong></div>
          </section>

          <section className="grid">
            <div className="panel">
              <h2>Monthly cashflow</h2>
              <div className="legend"><span className="dot income" /> Income <span className="dot expense" /> Expenses</div>
              <MonthlyChart monthly={data.summary.monthly} />
            </div>

            <div className="panel">
              <h2>Top expense categories</h2>
              {data.summary.top_expense_categories.map((c) => (
                <div key={c.category} className="category-row">
                  <div className="category-head"><span>{c.category}</span><span>{sar(c.total)} · {Math.round(c.share_of_expenses * 100)}%</span></div>
                  <div className="meter"><div style={{ width: `${c.share_of_expenses * 100}%` }} /></div>
                </div>
              ))}
              <h3>Recurring commitments</h3>
              <ul className="plain">
                {data.summary.recurring.map((r) => (
                  <li key={r.description}>
                    {r.description} — <strong>{sar(r.average_amount)}</strong> every ~{Math.round(r.median_interval_days)} days
                    {r.next_expected && <> · next ~{r.next_expected}</>}
                  </li>
                ))}
              </ul>
            </div>
          </section>

          <section className="grid">
            <div className="panel">
              <h2>90-day forecast</h2>
              <p className="muted">{data.forecast.method}. Recurring monthly net: {sar(data.forecast.recurring_monthly_net)}.</p>
              <div className="forecast-totals">
                {(["30", "60", "90"] as const).map((days) => (
                  <div key={days}><span>Next {days} days</span><strong className={data.forecast.totals[days] >= 0 ? "positive" : "negative"}>{sar(data.forecast.totals[days])}</strong></div>
                ))}
              </div>
              <details>
                <summary>Limitations — read before trusting this</summary>
                <ul>{data.forecast.limitations.map((l) => <li key={l}>{l}</li>)}</ul>
              </details>
            </div>

            <div className="panel">
              <h2>Anomalies ({data.anomalies.length})</h2>
              {data.anomalies.length === 0 && <p className="muted">Nothing unusual detected.</p>}
              <ul className="plain">
                {data.anomalies.map((a) => (
                  <li key={`${a.type}-${a.transaction.id}`} className={`anomaly ${a.severity}`}>
                    <strong>{a.type === "possible_duplicate" ? "Possible duplicate" : "Unusually large"}</strong>
                    {" — "}{a.transaction.description} ({sar(a.transaction.amount)}, {a.transaction.date})
                    <div className="muted">{a.reason}</div>
                  </li>
                ))}
              </ul>
            </div>
          </section>

          <section className="panel">
            <h2>Transactions ({data.transactions.length})</h2>
            <div className="table-wrap">
              <table>
                <thead><tr><th>Date</th><th>Description</th><th>Category</th><th>Confidence</th><th className="right">Amount</th></tr></thead>
                <tbody>
                  {[...data.transactions].reverse().slice(0, 100).map((t) => (
                    <tr key={t.id}>
                      <td>{t.date}</td>
                      <td>{t.description}</td>
                      <td><span className="badge">{t.category}</span></td>
                      <td title={t.categorization_source}>{Math.round(t.confidence * 100)}%</td>
                      <td className={`right ${t.amount >= 0 ? "positive" : "negative"}`}>{sar(t.amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      <footer>Demo data is fully synthetic. Statement data is processed in memory only and never stored on disk.</footer>
    </div>
  );
}
