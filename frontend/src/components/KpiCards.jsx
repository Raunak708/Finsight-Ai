import React from "react";
import { ArrowDownRight, ArrowUpRight, PiggyBank, ShieldAlert } from "lucide-react";
import { formatCurrency } from "../utils/format";

export default function KpiCards({ summary, onViewAnomalies }) {
  const cards = [
    {
      label: "Total Income",
      value: formatCurrency(summary?.total_income),
      subtext: `${summary?.monthly_comparison?.length || 0} months tracked`,
      icon: ArrowUpRight,
      accent: "text-emerald-400",
      bgAccent: "bg-emerald-500/10 ring-emerald-500/20",
    },
    {
      label: "Total Expenses",
      value: formatCurrency(summary?.total_expenses),
      subtext: `${summary?.category_breakdown?.length || 0} active categories`,
      icon: ArrowDownRight,
      accent: "text-rose-400",
      bgAccent: "bg-rose-500/10 ring-rose-500/20",
    },
    {
      label: "Net Savings",
      value: formatCurrency(summary?.net_savings),
      subtext: `${Number(summary?.savings_rate || 0).toFixed(1)}% savings rate`,
      icon: PiggyBank,
      accent: Number(summary?.net_savings || 0) >= 0 ? "text-cyan-400" : "text-rose-400",
      bgAccent: "bg-cyan-500/10 ring-cyan-500/20",
    },
    {
      label: "Active Anomaly Alerts",
      value: summary?.active_anomalies_count ?? 0,
      subtext:
        (summary?.active_anomalies_count || 0) > 0
          ? "Click to review & verify"
          : "All transactions normal",
      icon: ShieldAlert,
      accent:
        (summary?.active_anomalies_count || 0) > 0 ? "text-amber-400" : "text-emerald-400",
      bgAccent:
        (summary?.active_anomalies_count || 0) > 0
          ? "bg-amber-500/10 ring-amber-500/30"
          : "bg-emerald-500/10 ring-emerald-500/20",
      clickable: (summary?.active_anomalies_count || 0) > 0,
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <div
            key={card.label}
            onClick={card.clickable ? onViewAnomalies : undefined}
            className={`rounded-2xl border border-slate-800/90 bg-surface-900 p-5 shadow-sm transition ${
              card.clickable
                ? "cursor-pointer hover:border-amber-500/50 hover:bg-surface-800/80"
                : ""
            }`}
          >
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
                  {card.label}
                </p>
                <p className="mt-2 font-mono text-2xl font-bold tracking-tight text-white tabular-nums">
                  {card.value}
                </p>
              </div>
              <div
                className={`flex h-10 w-10 items-center justify-center rounded-xl ring-1 ${card.bgAccent}`}
              >
                <Icon className={`h-5 w-5 ${card.accent}`} />
              </div>
            </div>
            <p className="mt-3 text-xs text-slate-400">{card.subtext}</p>
          </div>
        );
      })}
    </div>
  );
}
