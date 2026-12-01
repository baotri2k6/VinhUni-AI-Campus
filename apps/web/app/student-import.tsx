"use client";

import { useState } from "react";
import { Button, GlassCard } from "@vinhuni/glass-ui";
import { api } from "./auth-client";
import { useAuthLocale } from "./auth-ui";
import { importCopy, importMessage } from "./demo-import-copy";

type Outcome = "ready" | "existing" | "created" | "rejected";
type ImportResult = {
  counts: Partial<Record<Outcome, number>>;
  batchId?: string;
  rows: {
    line: number; studentId: string; email: string; status: Outcome; reason: string | null; accountId?: string;
  }[];
};

const template = "student_id,email\nSV-DEMO-201,student201@campus.example\n";

export default function StudentImport() {
  const { locale, t } = useAuthLocale();
  const copy = importCopy[locale];
  const [file, setFile] = useState<File>();
  const [result, setResult] = useState<ImportResult>();
  const [link, setLink] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(action: "preview" | "confirm" | "issue", accountId?: string) {
    if (action !== "issue" && !file) return;
    setBusy(true);
    setError("");
    setLink("");
    if (action === "preview") setResult(undefined);
    try {
      const response = await api(action === "issue" ? "admin/activation" : `admin/student-import/${action}`, {
        method: "POST",
        headers: { "Content-Type": action === "issue" ? "application/json" : "text/csv" },
        body: action === "issue" ? JSON.stringify({ accountId }) : file,
      });
      if (!response.ok) {
        setError(response.status === 403 ? "forbidden" : (await response.json()).code);
      } else if (action === "issue") {
        setLink((await response.json()).link);
      } else {
        setResult(await response.json());
      }
    } catch {
      setError("service_unavailable");
    } finally {
      setBusy(false);
    }
  }

  return (
    <GlassCard className="student-import">
      <h2>{copy.title}</h2>
      <a download="students.csv" href={`data:text/csv;charset=utf-8,${encodeURIComponent(template)}`}>{copy.template}</a>
      <label htmlFor="student-csv">{copy.file}</label>
      <input id="student-csv" type="file" accept=".csv,text/csv" disabled={busy} onChange={(event) => {
        setFile(event.target.files?.[0]);
        setResult(undefined);
        setLink("");
        setError("");
      }} />
      <div className="import-actions">
        <Button disabled={!file || busy} onClick={() => void submit("preview")}>{copy.preview}</Button>
        {result && !result.batchId && (
          <Button disabled={busy} variant="primary" onClick={() => void submit("confirm")}>{copy.confirm}</Button>
        )}
      </div>
      {busy && <p role="status">{t.loading}</p>}
      {error && <p role="alert">{importMessage(locale, error, error === "forbidden" ? t.denied : t.unavailable)}</p>}
      {link && <div role="status">
        <label htmlFor="activation-link">{copy.link}</label>
        <input id="activation-link" value={link} readOnly aria-describedby="activation-link-hint" />
        <p id="activation-link-hint">{copy.linkHint}</p>
      </div>}
      {result && <>
        <p role="status">
          {Object.entries(result.counts).map(([key, count]) => `${copy[key as Outcome]} ${count}`).join(" · ")}
          {result.batchId && <><br />{copy.batch} {result.batchId}</>}
        </p>
        <div className="import-results" tabIndex={0} role="region" aria-label={copy.outcome}>
          <table>
            <thead><tr><th scope="col">{copy.line}</th><th scope="col">{copy.student}</th>
              <th scope="col">{copy.email}</th><th scope="col">{copy.outcome}</th></tr></thead>
            <tbody>{result.rows.map((row) => (
              <tr key={row.line}>
                <td>{row.line}</td><td>{row.studentId}</td><td>{row.email}</td>
                <td>{copy[row.status]}{row.reason && ` · ${importMessage(locale, row.reason, t.unavailable)}`}
                  {row.accountId && <Button disabled={busy} onClick={() => void submit("issue", row.accountId)}>
                    {copy.issue}
                  </Button>}
                </td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </>}
    </GlassCard>
  );
}
