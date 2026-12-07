import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

export const getHealth = async () => {
  const { data } = await api.get("/api/health");
  return data;
};

export const getAnalyticsSummary = async () => {
  const { data } = await api.get("/api/analytics/summary");
  return data;
};

export const getTransactions = async (params = {}) => {
  const cleanParams = Object.fromEntries(
    Object.entries(params).filter(([, value]) => value !== undefined && value !== null && value !== "" && value !== "all")
  );
  const { data } = await api.get("/api/transactions", { params: cleanParams });
  return data;
};

export const uploadTransactionsCsv = async (file, replaceExisting = false) => {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await api.post("/api/transactions/upload", formData, {
    params: { replace_existing: replaceExisting },
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
};

export const loadSampleData = async (replaceExisting = true) => {
  const { data } = await api.post("/api/transactions/load-sample", null, {
    params: { replace_existing: replaceExisting },
  });
  return data;
};

export const updateTransaction = async (id, payload) => {
  const { data } = await api.patch(`/api/transactions/${id}`, payload);
  return data;
};

export const sendChatMessage = async (message) => {
  const { data } = await api.post("/api/chat", { message });
  return data;
};

export const getChatHistory = async () => {
  const { data } = await api.get("/api/chat/history");
  return data;
};

export const clearChatHistory = async () => {
  await api.delete("/api/chat/history");
};

export const downloadReport = async (format = "csv") => {
  const response = await api.get("/api/reports/export", {
    params: { format },
    responseType: "blob",
  });
  const blob = new Blob([response.data], {
    type: format === "json" ? "application/json" : "text/csv;charset=utf-8;",
  });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.setAttribute(
    "download",
    format === "json" ? "finsight_report.json" : "finsight_financial_report.csv"
  );
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};
