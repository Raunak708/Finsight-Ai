export const CATEGORIES = [
  "Food",
  "Shopping",
  "Transportation",
  "Bills & Utilities",
  "Entertainment",
  "Healthcare",
  "Income",
  "Other",
];

export const CATEGORY_COLORS = {
  Food: "#6366f1",
  Shopping: "#ec4899",
  Transportation: "#06b6d4",
  "Bills & Utilities": "#f59e0b",
  Entertainment: "#a855f7",
  Healthcare: "#10b981",
  Income: "#22c55e",
  Other: "#64748b",
};

export const formatCurrency = (value) => {
  const num = Number(value || 0);
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
};

export const formatCompactCurrency = (value) => {
  const num = Number(value || 0);
  if (Math.abs(num) >= 1000) {
    return `$${(num / 1000).toFixed(1)}k`;
  }
  return `$${num.toFixed(0)}`;
};

export const formatMonthLabel = (monthStr) => {
  if (!monthStr || !monthStr.includes("-")) return monthStr;
  const [year, month] = monthStr.split("-").map(Number);
  const date = new Date(year, month - 1, 1);
  return date.toLocaleDateString("en-US", { month: "short", year: "numeric" });
};

export const extractApiError = (error, fallback = "Something went wrong. Please try again.") => {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
  }
  return error?.message || fallback;
};
