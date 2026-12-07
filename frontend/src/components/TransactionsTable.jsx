import React, { useState } from "react";
import {
  CheckCircle2,
  RotateCcw,
  Search,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { CATEGORIES, CATEGORY_COLORS, formatCurrency } from "../utils/format";

export default function TransactionsTable({
  transactions,
  availableMonths,
  filters,
  onFilterChange,
  onUpdateTransaction,
  loading,
}) {
  const [updatingId, setUpdatingId] = useState(null);

  const handleCategoryChange = async (tx, newCategory) => {
    if (newCategory === tx.category) return;
    setUpdatingId(tx.id);
    try {
      await onUpdateTransaction(tx.id, { category: newCategory });
    } finally {
      setUpdatingId(null);
    }
  };

  const handleToggleVerifyAnomaly = async (tx) => {
    setUpdatingId(tx.id);
    try {
      await onUpdateTransaction(tx.id, { anomaly_verified: !tx.anomaly_verified });
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="rounded-2xl border border-slate-800/90 bg-surface-900 shadow-sm">
      {/* Filter Toolbar */}
      <div className="flex flex-col gap-3 border-b border-slate-800/90 p-5 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h3 className="text-base font-semibold text-white">
            Transactions & Human-in-the-Loop Review
          </h3>
          <p className="text-xs text-slate-400">
            Edit categories inline or verify flagged spending anomalies — analytics update automatically.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={filters.search}
              onChange={(e) => onFilterChange({ search: e.target.value })}
              placeholder="Search description..."
              className="w-48 rounded-xl border border-slate-700/80 bg-surface-950 py-2 pl-8 pr-3 text-xs text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <select
            value={filters.month}
            onChange={(e) => onFilterChange({ month: e.target.value })}
            className="rounded-xl border border-slate-700/80 bg-surface-950 px-3 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
          >
            <option value="all">All Months</option>
            {availableMonths.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>

          <select
            value={filters.category}
            onChange={(e) => onFilterChange({ category: e.target.value })}
            className="rounded-xl border border-slate-700/80 bg-surface-950 px-3 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
          >
            <option value="all">All Categories</option>
            {CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>

          <select
            value={filters.type}
            onChange={(e) => onFilterChange({ type: e.target.value })}
            className="rounded-xl border border-slate-700/80 bg-surface-950 px-3 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
          >
            <option value="all">All Types</option>
            <option value="expense">Expense</option>
            <option value="income">Income</option>
          </select>

          <select
            value={filters.anomaly_status}
            onChange={(e) => onFilterChange({ anomaly_status: e.target.value })}
            className="rounded-xl border border-slate-700/80 bg-surface-950 px-3 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
          >
            <option value="all">All Statuses</option>
            <option value="active">Active Anomalies</option>
            <option value="verified">Verified Anomalies</option>
            <option value="normal">Normal Only</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-slate-800/90 bg-surface-950/60 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              <th className="px-5 py-3.5">Date</th>
              <th className="px-5 py-3.5">Description</th>
              <th className="px-5 py-3.5">Category</th>
              <th className="px-5 py-3.5 text-right">Amount</th>
              <th className="px-5 py-3.5">Anomaly Status</th>
              <th className="px-5 py-3.5 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {loading ? (
              <tr>
                <td colSpan={6} className="px-5 py-12 text-center text-xs text-slate-400">
                  Loading transactions...
                </td>
              </tr>
            ) : transactions.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-5 py-12 text-center text-xs text-slate-400">
                  No transactions match your current filters.
                </td>
              </tr>
            ) : (
              transactions.map((tx) => {
                const isActiveAnomaly = tx.is_anomaly && !tx.anomaly_verified;
                const isVerifiedAnomaly = tx.is_anomaly && tx.anomaly_verified;
                const catColor = CATEGORY_COLORS[tx.category] || CATEGORY_COLORS.Other;

                return (
                  <tr
                    key={tx.id}
                    className={`transition ${
                      isActiveAnomaly
                        ? "bg-amber-500/[0.06] hover:bg-amber-500/[0.1]"
                        : "hover:bg-surface-800/50"
                    }`}
                  >
                    <td className="whitespace-nowrap px-5 py-3.5 font-mono text-xs text-slate-300">
                      {tx.date}
                    </td>

                    <td className="px-5 py-3.5">
                      <div className="font-medium text-slate-100">{tx.description}</div>
                      {tx.is_anomaly && tx.anomaly_reason && (
                        <p className="mt-1 max-w-md text-xs text-amber-300/90">
                          {tx.anomaly_reason}
                        </p>
                      )}
                    </td>

                    <td className="whitespace-nowrap px-5 py-3.5">
                      <div className="inline-flex items-center gap-2">
                        <span
                          className="h-2 w-2 rounded-full"
                          style={{ backgroundColor: catColor }}
                        />
                        <select
                          value={tx.category}
                          disabled={updatingId === tx.id}
                          onChange={(e) => handleCategoryChange(tx, e.target.value)}
                          aria-label={`Category for ${tx.description}`}
                          className="rounded-lg border border-slate-700/80 bg-surface-950 px-2.5 py-1.5 text-xs font-medium text-slate-200 focus:border-indigo-500 focus:outline-none disabled:opacity-50"
                        >
                          {CATEGORIES.map((cat) => (
                            <option key={cat} value={cat}>
                              {cat}
                            </option>
                          ))}
                        </select>
                      </div>
                    </td>

                    <td
                      className={`whitespace-nowrap px-5 py-3.5 text-right font-mono text-xs font-semibold tabular-nums ${
                        tx.type === "income" ? "text-emerald-400" : "text-slate-100"
                      }`}
                    >
                      {tx.type === "income" ? "+" : "-"}
                      {formatCurrency(Math.abs(tx.amount))}
                    </td>

                    <td className="whitespace-nowrap px-5 py-3.5">
                      {isActiveAnomaly ? (
                        <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 px-2.5 py-1 text-xs font-semibold text-amber-300 ring-1 ring-amber-500/30">
                          <ShieldAlert className="h-3.5 w-3.5" />
                          Unusual Spend
                        </span>
                      ) : isVerifiedAnomaly ? (
                        <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 px-2.5 py-1 text-xs font-medium text-emerald-300 ring-1 ring-emerald-500/30">
                          <ShieldCheck className="h-3.5 w-3.5" />
                          Verified
                        </span>
                      ) : (
                        <span className="text-xs text-slate-500">Normal</span>
                      )}
                    </td>

                    <td className="whitespace-nowrap px-5 py-3.5 text-right">
                      {tx.is_anomaly ? (
                        <button
                          onClick={() => handleToggleVerifyAnomaly(tx)}
                          disabled={updatingId === tx.id}
                          className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition disabled:opacity-50 ${
                            tx.anomaly_verified
                              ? "border border-slate-700 bg-surface-800 text-slate-300 hover:bg-slate-800"
                              : "bg-amber-500/20 text-amber-200 ring-1 ring-amber-500/40 hover:bg-amber-500/30"
                          }`}
                        >
                          {tx.anomaly_verified ? (
                            <>
                              <RotateCcw className="h-3.5 w-3.5" />
                              Reopen
                            </>
                          ) : (
                            <>
                              <CheckCircle2 className="h-3.5 w-3.5" />
                              Verify / Dismiss
                            </>
                          )}
                        </button>
                      ) : (
                        <span className="text-xs text-slate-600">—</span>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
