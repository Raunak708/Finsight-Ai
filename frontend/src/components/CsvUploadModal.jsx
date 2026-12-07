import React, { useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  UploadCloud,
  X,
} from "lucide-react";
import { loadSampleData, uploadTransactionsCsv } from "../services/api";
import { extractApiError } from "../utils/format";

export default function CsvUploadModal({ isOpen, onClose, onSuccess }) {
  const fileInputRef = useRef(null);
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [replaceExisting, setReplaceExisting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [result, setResult] = useState(null);

  if (!isOpen) return null;

  const validateClientFile = (file) => {
    if (!file) return "Please choose a CSV file.";
    if (!file.name.toLowerCase().endsWith(".csv")) {
      return `Invalid file '${file.name}'. Only .csv files are accepted.`;
    }
    if (file.size === 0) {
      return "The selected CSV file is empty.";
    }
    return "";
  };

  const handleFilePicked = (file) => {
    setResult(null);
    const err = validateClientFile(file);
    if (err) {
      setErrorMsg(err);
      setSelectedFile(null);
      return;
    }
    setErrorMsg("");
    setSelectedFile(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFilePicked(e.dataTransfer.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setErrorMsg("Please select a CSV file first.");
      return;
    }
    setUploading(true);
    setErrorMsg("");
    setResult(null);
    try {
      const data = await uploadTransactionsCsv(selectedFile, replaceExisting);
      setResult(data);
      setSelectedFile(null);
      await onSuccess?.(data);
    } catch (err) {
      setErrorMsg(extractApiError(err, "Failed to upload CSV file."));
    } finally {
      setUploading(false);
    }
  };

  const handleLoadSample = async () => {
    setUploading(true);
    setErrorMsg("");
    setResult(null);
    try {
      const data = await loadSampleData(true);
      setResult(data);
      await onSuccess?.(data);
    } catch (err) {
      setErrorMsg(extractApiError(err, "Failed to load sample dataset."));
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="w-full max-w-xl rounded-2xl border border-slate-800 bg-surface-900 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-6 py-4">
          <div className="flex items-center gap-2.5">
            <FileSpreadsheet className="h-5 w-5 text-indigo-400" />
            <h2 className="text-base font-semibold text-white">Import Transactions CSV</h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-800 hover:text-white"
            aria-label="Close modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-4 p-6">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`cursor-pointer rounded-2xl border-2 border-dashed p-8 text-center transition ${
              dragActive
                ? "border-indigo-400 bg-indigo-500/10"
                : "border-slate-700 bg-surface-950/60 hover:border-slate-500"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              className="hidden"
              onChange={(e) => handleFilePicked(e.target.files?.[0])}
            />
            <UploadCloud className="mx-auto h-10 w-10 text-indigo-400" />
            <p className="mt-3 text-sm font-medium text-slate-200">
              {selectedFile
                ? `Selected: ${selectedFile.name}`
                : "Drag & drop your CSV file here, or click to browse"}
            </p>
            <p className="mt-1.5 text-xs text-slate-400">
              Required columns: <code className="text-indigo-300">date</code>,{" "}
              <code className="text-indigo-300">description</code>,{" "}
              <code className="text-indigo-300">amount</code> (optional:{" "}
              <code className="text-indigo-300">type</code>)
            </p>
          </div>

          <label className="flex cursor-pointer items-center gap-2.5 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={replaceExisting}
              onChange={(e) => setReplaceExisting(e.target.checked)}
              className="h-4 w-4 rounded border-slate-700 bg-surface-950 text-indigo-500 focus:ring-indigo-500"
            />
            Replace existing transactions before importing
          </label>

          {errorMsg && (
            <div className="flex items-start gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5 text-xs text-rose-200">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <span>{errorMsg}</span>
            </div>
          )}

          {result && (
            <div className="flex items-start gap-2.5 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3.5 text-xs text-emerald-200">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
              <div>
                <p className="font-semibold">{result.message}</p>
                <p className="mt-1 text-emerald-300/90">
                  Batch <span className="font-mono">{result.upload_batch_id}</span> •{" "}
                  {result.anomalies_detected} anomaly alert(s) flagged for review.
                </p>
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 pt-4">
            <button
              type="button"
              onClick={handleLoadSample}
              disabled={uploading}
              className="flex items-center gap-2 rounded-xl border border-slate-700 bg-surface-800 px-4 py-2.5 text-xs font-medium text-slate-200 transition hover:bg-slate-800 disabled:opacity-50"
            >
              <Database className="h-4 w-4 text-cyan-400" />
              Load 60-Row Sample Data
            </button>

            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={onClose}
                className="rounded-xl px-4 py-2.5 text-xs font-medium text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                Close
              </button>
              <button
                type="button"
                onClick={handleUpload}
                disabled={uploading || !selectedFile}
                className="rounded-xl bg-indigo-600 px-5 py-2.5 text-xs font-semibold text-white shadow-lg shadow-indigo-600/25 transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {uploading ? "Processing..." : "Upload & Analyze"}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
