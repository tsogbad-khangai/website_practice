import { useEffect, useState, type FormEvent } from "react";
import type { ShowError } from "./App";
import { api, type Job } from "./api";

type Props = {
  selectedId: number | null;
  showError: ShowError;
  clearError: () => void;
};

export function JobPanel({ selectedId, showError, clearError }: Props) {
  const [jobs, setJobs] = useState<Job[] | null>(null);
  const [name, setName] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let active = true;
    api.listJobs().then((res) => {
      if (!active) return;
      if (res.ok) setJobs(res.data);
      else {
        setJobs([]);
        showError(res.message);
      }
    });
    return () => {
      active = false;
    };
  }, [showError]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    const res = await api.createJob(name);
    setSubmitting(false);
    if (res.ok) {
      setJobs((prev) => [...(prev ?? []), res.data]);
      setName("");
      clearError();
    } else {
      showError(res.message);
    }
  }

  return (
    <section>
      <h2>求人登録</h2>
      <form onSubmit={onSubmit} className="form">
        <label htmlFor="job-name">求人名</label>
        <input
          id="job-name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="例: バックエンドエンジニア"
        />
        <button type="submit" disabled={submitting}>
          登録
        </button>
      </form>

      <h2>求人一覧</h2>
      {jobs === null && <p className="muted">読み込み中…</p>}
      {jobs !== null && jobs.length === 0 && <p className="muted">求人はまだありません。</p>}
      {jobs !== null && jobs.length > 0 && (
        <ul className="job-list">
          {jobs.map((job) => (
            <li key={job.id}>
              <a
                href={`#/jobs/${job.id}`}
                aria-current={job.id === selectedId ? "page" : undefined}
              >
                <span className="muted">#{job.id}</span> {job.name}
              </a>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
