import { useCallback, useEffect, useState } from "react";
import { JobDetail } from "./JobDetail";
import { JobPanel } from "./JobPanel";

type Route = { kind: "none" } | { kind: "job"; id: number } | { kind: "not_found" };

// Hash routes: "" or "#/" selects nothing, "#/jobs/3" selects job 3.
function parseHash(hash: string): Route {
  const path = hash.replace(/^#/, "");
  if (path === "" || path === "/") return { kind: "none" };
  const match = /^\/jobs\/([1-9][0-9]*)\/?$/.exec(path);
  if (match) {
    const id = Number(match[1]);
    if (Number.isSafeInteger(id)) return { kind: "job", id };
  }
  return { kind: "not_found" };
}

export type ShowError = (message: string) => void;

export function App() {
  const [route, setRoute] = useState(() => parseHash(window.location.hash));
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const onChange = () => {
      setRoute(parseHash(window.location.hash));
      setError(null);
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  const showError = useCallback<ShowError>((message) => setError(message), []);
  const clearError = useCallback(() => setError(null), []);

  const selectedId = route.kind === "job" ? route.id : null;

  return (
    <div className="page">
      <header>
        <h1>応募管理</h1>
        <div className="error-area" role="alert" aria-live="assertive">
          {error && (
            <>
              <span>{error}</span>
              <button type="button" className="link" onClick={clearError} aria-label="閉じる">
                ×
              </button>
            </>
          )}
        </div>
      </header>

      <div className="columns">
        <aside className="left">
          <JobPanel selectedId={selectedId} showError={showError} clearError={clearError} />
        </aside>

        <main className="right">
          {route.kind === "none" && <p className="muted">左の一覧から求人を選択してください。</p>}
          {route.kind === "not_found" && <p className="not-found">求人が見つかりません。</p>}
          {route.kind === "job" && (
            <JobDetail
              key={route.id}
              jobId={route.id}
              showError={showError}
              clearError={clearError}
            />
          )}
        </main>
      </div>
    </div>
  );
}
