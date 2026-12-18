// All requests use relative URLs, so the page works on whatever host serves it.

export type Job = { id: number; name: string };

export type Application = {
  id: number;
  job_id: number;
  applicant_number: string;
  status: string;
};

export type ApiResult<T> =
  | { ok: true; data: T }
  | { ok: false; status: number; code: string; message: string };

const NETWORK_ERROR = "通信エラーが発生しました。時間をおいて再度お試しください。";
const UNKNOWN_ERROR = "エラーが発生しました。";

async function request<T>(path: string, init?: RequestInit): Promise<ApiResult<T>> {
  let res: Response;
  try {
    res = await fetch(path, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
  } catch {
    return { ok: false, status: 0, code: "network_error", message: NETWORK_ERROR };
  }
  const body: unknown = await res.json().catch(() => null);
  if (res.ok) {
    return { ok: true, data: body as T };
  }
  const err = body as { code?: unknown; message?: unknown } | null;
  return {
    ok: false,
    status: res.status,
    code: typeof err?.code === "string" ? err.code : "unknown_error",
    message: typeof err?.message === "string" ? err.message : UNKNOWN_ERROR,
  };
}

export const api = {
  listJobs: () => request<Job[]>("/api/jobs"),
  createJob: (name: string) =>
    request<Job>("/api/jobs", { method: "POST", body: JSON.stringify({ name }) }),
  getJob: (id: number) => request<Job>(`/api/jobs/${id}`),
  listApplications: (jobId: number) => request<Application[]>(`/api/jobs/${jobId}/applications`),
  createApplication: (jobId: number, applicantNumber: string) =>
    request<Application>(`/api/jobs/${jobId}/applications`, {
      method: "POST",
      body: JSON.stringify({ applicant_number: applicantNumber }),
    }),
  changeStatus: (applicationId: number, status: string) =>
    request<Application>(`/api/applications/${applicationId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
};
