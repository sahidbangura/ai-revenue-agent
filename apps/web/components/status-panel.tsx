type StatusPanelProps = {
  apiUrl: string;
  appEnv: string;
};

export function StatusPanel({ apiUrl, appEnv }: StatusPanelProps) {
  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-8 shadow-xl">
      <p className="text-sm font-medium uppercase tracking-[0.2em] text-emerald-400">
        Revenue Agent Platform
      </p>
      <h1 className="mt-3 text-3xl font-semibold text-white">System Status</h1>
      <p className="mt-2 text-slate-400">
        Portfolio MVP scaffold is running. Business features begin in milestone P2.
      </p>

      <dl className="mt-8 grid gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
          <dt className="text-xs uppercase tracking-wide text-slate-500">Frontend</dt>
          <dd className="mt-1 text-lg font-medium text-emerald-300">Online</dd>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
          <dt className="text-xs uppercase tracking-wide text-slate-500">Environment</dt>
          <dd className="mt-1 text-lg font-medium text-white">{appEnv}</dd>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 sm:col-span-2">
          <dt className="text-xs uppercase tracking-wide text-slate-500">API URL</dt>
          <dd className="mt-1 break-all font-mono text-sm text-slate-200">{apiUrl}</dd>
        </div>
      </dl>
    </section>
  );
}
