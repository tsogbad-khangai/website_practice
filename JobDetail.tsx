import { useEffect, useState, type FormEvent } from "react";
import type { ShowError } from "./App";
import { api, type Application, type Job } from "./api";
import { STATUS_OPTIONS, statusLabel } from "./labels";

type Props = {
  jobId: number;
  showError: ShowError;
  clearError: () => void;
};

type Load =
  | { state: "loading" }
  | { state: "not_found"; message: string }
  | { state: "failed" }
  | { state: "ready"; job: Job; applications: Application[] };

export function JobDetail({ jobId, showError, clearError }: Props) {
  const [load, setLoad] = useState<Load>({ state: "loading" });

  useEffect(() => {
    let active = true;
    Promise.all([api.getJob(jobId), api.listApplications(jobId)]).then(([job, apps]) => {
      if (!active) return;
      if (job.ok && apps.ok) {
        setLoad({ state: "ready", job: job.data, applications: apps.data });
      } else if (!job.ok && job.status === 404) {
        setLoad({ state: "not_found", message: job.message });
      } else {
        setLoad({ state: "failed" });
        showError(!job.ok ? job.message : !apps.ok ? apps.message : "");
      }
    });
    return () => {
      active = false;
    };
  }, [jobId, showError]);

  if (load.state === "loading") return <p className="muted">読み込み中…</p>;
  if (load.state === "not_found") return <p className="not-found">{load.message}</p>;
  if (load.state === "failed") return <p className="muted">求人を表示できませんでした。</p>;

  const { job, applications } = load;

  const replace = (updated: Application) =>
    setLoad({
      ...load,
      applications: applications.map((a) => (a.id === updated.id ? updated : a)),
    });
  const add = (created: Application) =>
    setLoad({ ...load, applications: [...applications, created] });

  return (
    <section>
      <h2>
        <span className="muted">#{job.id}</span> {job.name}
      </h2>

      <h3>応募登録</h3>
      <AddApplicationForm
        jobId={job.id}
        onCreated={add}
        showError={showError}
        clearError={clearError}
      />

      <h3>応募者一覧</h3>
      {applications.length === 0 ? (
        <p className="muted">応募はまだありません。</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>応募者番号</th>
              <th>ステータス</th>
              <th>ステータス変更</th>
            </tr>
          </thead>
          <tbody>
            {applications.map((a) => (
              <ApplicationRow
                key={a.id}
                application={a}
                onChanged={replace}
                showError={showError}
                clearError={clearError}
              />
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

function AddApplicationForm({
  jobId,
  onCreated,
  showError,
  clearError,
}: {
  jobId: number;
  onCreated: (a: Application) => void;
  showError: ShowError;
  clearError: () => void;
}) {
  const [number, setNumber] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    const res = await api.createApplication(jobId, number);
    setSubmitting(false);
    if (res.ok) {
      onCreated(res.data);
      setNumber("");
      clearError();
    } else {
      showError(res.message);
    }
  }

  return (
    <form onSubmit={onSubmit} className="form">
      <label htmlFor="applicant-number">応募者番号</label>
      <input
        id="applicant-number"
        value={number}
        onChange={(e) => setNumber(e.target.value)}
        placeholder="例: A-001"
      />
      <button type="submit" disabled={submitting}>
        登録
      </button>
    </form>
  );
}

function ApplicationRow({
  application,
  onChanged,
  showError,
  clearError,
}: {
  application: Application;
  onChanged: (a: Application) => void;
  showError: ShowError;
  clearError: () => void;
}) {
  // The select holds a draft and the button sends it. The current status can be sent
  // too (a select's change event would not fire for it), so the backend's refusal is
  // visible. All five statuses are always offered; the backend decides what is allowed.
  const [draft, setDraft] = useState(application.status);
  const [submitting, setSubmitting] = useState(false);

  async function submit() {
    setSubmitting(true);
    const res = await api.changeStatus(application.id, draft);
    setSubmitting(false);
    if (res.ok) {
      onChanged(res.data);
      setDraft(res.data.status);
      clearError();
    } else {
      // Refused: go back to the stored value and show why.
      setDraft(application.status);
      showError(res.message);
    }
  }

  const selectId = `status-${application.id}`;
  return (
    <tr>
      <td>{application.applicant_number}</td>
      <td>{statusLabel(application.status)}</td>
      <td>
        <label htmlFor={selectId} className="visually-hidden">
          {application.applicant_number} の新しいステータス
        </label>
        {/* Locked while a change is in flight, so a late reply cannot undo a newer choice. */}
        <select
          id={selectId}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          disabled={submitting}
        >
          {STATUS_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>{" "}
        <button type="button" onClick={submit} disabled={submitting}>
          変更
        </button>
      </td>
    </tr>
  );
}
