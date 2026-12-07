import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Database,
  Download,
  FileJson,
  Menu,
  Sparkles,
  Upload,
} from "lucide-react";
import Sidebar from "./components/Sidebar";
import KpiCards from "./components/KpiCards";
import ChartsSection from "./components/ChartsSection";
import TransactionsTable from "./components/TransactionsTable";
import AiAssistantPanel from "./components/AiAssistantPanel";
import CsvUploadModal from "./components/CsvUploadModal";
import {
  downloadReport,
  getAnalyticsSummary,
  getTransactions,
  loadSampleData,
  updateTransaction,
} from "./services/api";
import { extractApiError, formatCurrency } from "./utils/format";

const DEFAULT_FILTERS = {
  search: "",
  month: "all",
  category: "all",
  type: "all",
  anomaly_status: "all",
};

export default function App() {
  const [activeTab, setActiveTab] = useState("overview");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [uploadOpen, setUploadOpen] = useState(false);

  const [summary, setSummary] = useState(null);
  const [recentTransactions, setRecentTransactions] = useState([]);
  const [transactionsData, setTransactionsData] = useState({
    items: [],
    total: 0,
    available_months: [],
  });
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [loadingSummary, setLoadingSummary] = useState(true);
  const [loadingTransactions, setLoadingTransactions] = useState(true);
  const [loadingSample, setLoadingSample] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [toast, setToast] = useState(null);

  const showToast = useCallback((type, message) => {
    setToast({ type, message });
    setTimeout(() => {
      setToast((prev) => (prev?.message === message ? null : prev));
    }, 4500);
  }, []);

  const fetchSummary = useCallback(async () => {
    setLoadingSummary(true);
    try {
      const [summaryData, recentData] = await Promise.all([
        getAnalyticsSummary(),
        getTransactions(),
      ]);
      setSummary(summaryData);
      setRecentTransactions((recentData?.items || []).slice(0, 5));
    } catch (err) {
      showToast("error", extractApiError(err, "Unable to connect to FinSight backend."));
    } finally {
      setLoadingSummary(false);
    }
  }, [showToast]);

  const fetchTransactions = useCallback(
    async (activeFilters) => {
      setLoadingTransactions(true);
      try {
        const data = await getTransactions(activeFilters);
        setTransactionsData(data);
      } catch (err) {
        showToast("error", extractApiError(err, "Failed to load transactions."));
      } finally {
        setLoadingTransactions(false);
      }
    },
    [showToast]
  );

  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchTransactions(filters);
    }, 180);
    return () => clearTimeout(timer);
  }, [filters, fetchTransactions]);

  const refreshAll = async () => {
    await Promise.all([fetchSummary(), fetchTransactions(filters)]);
  };

  const handleLoadSample = async () => {
    setLoadingSample(true);
    try {
      const res = await loadSampleData(true);
      await refreshAll();
      showToast(
        "success",
        `Loaded ${res.inserted_count} sample transactions (${res.anomalies_detected} anomalies flagged).`
      );
    } catch (err) {
      showToast("error", extractApiError(err, "Failed to load sample dataset."));
    } finally {
      setLoadingSample(false);
    }
  };

  const handleUpdateTransaction = async (id, payload) => {
    try {
      await updateTransaction(id, payload);
      await refreshAll();
      showToast("success", "Transaction updated and analytics refreshed.");
    } catch (err) {
      showToast("error", extractApiError(err, "Failed to update transaction."));
    }
  };

  const handleExport = async (format) => {
    setExporting(true);
    try {
      await downloadReport(format);
      showToast("success", `Exported ${format.toUpperCase()} financial report.`);
    } catch (err) {
      showToast("error", extractApiError(err, "Failed to export report."));
    } finally {
      setExporting(false);
    }
  };

  const jumpToAnomalies = () => {
    setFilters((prev) => ({ ...prev, anomaly_status: "active" }));
    setActiveTab("transactions");
  };

  const tabMeta = {
    overview: {
      title: "Financial Overview",
      subtitle: "Real-time cash flow, category breakdown, and anomaly monitoring",
    },
    transactions: {
      title: "Transactions & Review",
      subtitle: "Filter ledger, correct categories inline, and verify flagged alerts",
    },
    assistant: {
      title: "AI Financial Assistant",
      subtitle: "Ask natural-language questions backed by your transaction ledger",
    },
  }[activeTab];

  const hasData = (summary?.total_transactions || 0) > 0;

  return (
    <div className="flex min-h-screen bg-surface-950 text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onOpenUpload={() => setUploadOpen(true)}
        onLoadSample={handleLoadSample}
        loadingSample={loadingSample}
        activeAnomaliesCount={summary?.active_anomalies_count || 0}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Header */}
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 bg-surface-950/85 px-5 py-4 backdrop-blur-md lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-xl border border-slate-800 bg-surface-900 p-2 text-slate-300 hover:text-white lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h2 className="text-lg font-bold tracking-tight text-white">{tabMeta.title}</h2>
              <p className="text-xs text-slate-400">{tabMeta.subtitle}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={() => handleExport("csv")}
              disabled={exporting || !hasData}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-surface-900 px-3.5 py-2 text-xs font-medium text-slate-200 transition hover:bg-surface-800 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <Download className="h-3.5 w-3.5 text-emerald-400" />
              Export CSV
            </button>
            <button
              onClick={() => handleExport("json")}
              disabled={exporting || !hasData}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-surface-900 px-3.5 py-2 text-xs font-medium text-slate-200 transition hover:bg-surface-800 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <FileJson className="h-3.5 w-3.5 text-cyan-400" />
              Export JSON
            </button>
            <button
              onClick={() => setUploadOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-indigo-600/20 transition hover:bg-indigo-500"
            >
              <Upload className="h-3.5 w-3.5" />
              Import CSV
            </button>
          </div>
        </header>

        {/* Main Workspace */}
        <main className="flex-1 space-y-6 p-5 lg:p-8">
          {/* Toast notification */}
          {toast && (
            <div
              className={`flex items-center gap-2.5 rounded-xl border px-4 py-3 text-xs font-medium shadow-lg ${
                toast.type === "error"
                  ? "border-rose-500/40 bg-rose-500/10 text-rose-200"
                  : "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
              }`}
            >
              {toast.type === "error" ? (
                <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
              ) : (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
              )}
              <span>{toast.message}</span>
            </div>
          )}

          {/* Onboarding Empty State */}
          {!loadingSummary && !hasData && activeTab !== "assistant" && (
            <div className="rounded-2xl border border-indigo-500/30 bg-gradient-to-br from-indigo-500/10 via-surface-900 to-cyan-500/5 p-8 text-center">
              <h3 className="text-lg font-bold text-white">Welcome to FinSight AI</h3>
              <p className="mx-auto mt-2 max-w-lg text-sm text-slate-300">
                Upload your bank or card CSV to automatically categorize transactions, detect statistical spending anomalies, and chat with your AI financial advisor.
              </p>
              <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
                <button
                  onClick={() => setUploadOpen(true)}
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/25 transition hover:bg-indigo-500"
                >
                  <Upload className="h-4 w-4" />
                  Upload Your CSV
                </button>
                <button
                  onClick={handleLoadSample}
                  disabled={loadingSample}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-surface-800 px-5 py-2.5 text-sm font-medium text-slate-100 transition hover:bg-slate-800 disabled:opacity-50"
                >
                  <Database className="h-4 w-4 text-cyan-400" />
                  {loadingSample ? "Loading Sample..." : "Load 60-Row Sample Data"}
                </button>
              </div>
            </div>
          )}

          {activeTab === "overview" && (
            <div className="space-y-6">
              <KpiCards summary={summary} onViewAnomalies={jumpToAnomalies} />

              {(summary?.active_anomalies_count || 0) > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-amber-500/35 bg-amber-500/10 px-5 py-4">
                  <div className="flex items-center gap-3">
                    <AlertTriangle className="h-5 w-5 shrink-0 text-amber-400" />
                    <div>
                      <p className="text-sm font-semibold text-amber-200">
                        {summary.active_anomalies_count} Unusual Spending Alert
                        {summary.active_anomalies_count > 1 ? "s" : ""} Detected
                      </p>
                      <p className="text-xs text-amber-200/80">
                        Statistical outliers were flagged compared to your category spending baselines.
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <button
                      onClick={() => setActiveTab("assistant")}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-amber-400/30 bg-surface-900/80 px-3.5 py-2 text-xs font-medium text-amber-200 transition hover:bg-surface-900"
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      Ask AI About Anomalies
                    </button>
                    <button
                      onClick={jumpToAnomalies}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-3.5 py-2 text-xs font-semibold text-slate-950 transition hover:bg-amber-400"
                    >
                      Review Now
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              )}

              <ChartsSection summary={summary} />

              {hasData && (
                <div className="rounded-2xl border border-slate-800/90 bg-surface-900 p-5">
                  <div className="mb-4 flex items-center justify-between">
                    <div>
                      <h3 className="text-sm font-semibold text-white">Recent Transactions</h3>
                      <p className="text-xs text-slate-400">
                        Latest imported activity ({summary.total_transactions} total)
                      </p>
                    </div>
                    <button
                      onClick={() => setActiveTab("transactions")}
                      className="inline-flex items-center gap-1 text-xs font-medium text-indigo-400 hover:text-indigo-300"
                    >
                      View full ledger
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <div className="divide-y divide-slate-800/70">
                    {recentTransactions.map((tx) => (
                      <div
                        key={tx.id}
                        className="flex items-center justify-between gap-4 py-3 text-xs"
                      >
                        <div className="min-w-0">
                          <p className="truncate font-medium text-slate-100">{tx.description}</p>
                          <p className="mt-0.5 text-slate-400">
                            {tx.date} • {tx.category}
                          </p>
                        </div>
                        <span
                          className={`shrink-0 font-mono font-semibold tabular-nums ${
                            tx.type === "income" ? "text-emerald-400" : "text-slate-200"
                          }`}
                        >
                          {tx.type === "income" ? "+" : "-"}
                          {formatCurrency(Math.abs(tx.amount))}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === "transactions" && (
            <TransactionsTable
              transactions={transactionsData.items}
              availableMonths={transactionsData.available_months || []}
              filters={filters}
              onFilterChange={(patch) => setFilters((prev) => ({ ...prev, ...patch }))}
              onUpdateTransaction={handleUpdateTransaction}
              loading={loadingTransactions}
            />
          )}

          {activeTab === "assistant" && <AiAssistantPanel />}
        </main>
      </div>

      <CsvUploadModal
        isOpen={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onSuccess={async (res) => {
          await refreshAll();
          showToast(
            "success",
            `Imported ${res.inserted_count} transactions (${res.anomalies_detected} anomalies flagged).`
          );
        }}
      />
    </div>
  );
}
