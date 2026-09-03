import Link from "next/link";

import { StatusPanel } from "@/components/status-panel";
import { getPublicEnv } from "@/lib/env";

export default function Home() {
  const env = getPublicEnv();

  return (
    <main className="mx-auto flex min-h-full w-full max-w-3xl flex-col justify-center gap-8 px-6 py-16">
      <StatusPanel apiUrl={env.NEXT_PUBLIC_API_URL} appEnv={env.NEXT_PUBLIC_APP_ENV} />
      <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <h2 className="text-xl font-semibold">Authentication</h2>
        <p className="mt-2 text-slate-400">
          Portfolio MVP local email/password auth with tenant-scoped organizations.
        </p>
        <div className="mt-4 flex gap-3">
          <Link
            href="/login"
            className="rounded-lg bg-emerald-500 px-4 py-2 font-medium text-slate-950"
          >
            Sign in
          </Link>
          <Link
            href="/register"
            className="rounded-lg border border-slate-700 px-4 py-2 font-medium"
          >
            Register
          </Link>
        </div>
      </section>
    </main>
  );
}
