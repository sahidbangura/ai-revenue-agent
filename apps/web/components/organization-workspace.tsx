"use client";

import { useEffect, useState } from "react";

import {
  apiFetch,
  type MembershipResponse,
  type OrganizationResponse,
} from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

const ROLE_OPTIONS = ["administrator", "manager", "agent", "viewer"] as const;

export function OrganizationWorkspace({ slug }: { slug: string }) {
  const { user, activeMembership, setActiveSlug, logout } = useAuth();
  const [organization, setOrganization] = useState<OrganizationResponse | null>(null);
  const [memberships, setMemberships] = useState<MembershipResponse[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<(typeof ROLE_OPTIONS)[number]>("viewer");
  const [error, setError] = useState<string | null>(null);

  const canInvite = activeMembership?.role === "owner" || activeMembership?.role === "administrator";
  const canManageRoles = canInvite;

  useEffect(() => {
    setActiveSlug(slug);
  }, [slug, setActiveSlug]);

  useEffect(() => {
    async function load() {
      setError(null);
      try {
        const [org, members] = await Promise.all([
          apiFetch<OrganizationResponse>(`/api/v1/organizations/${slug}`),
          apiFetch<MembershipResponse[]>(`/api/v1/organizations/${slug}/memberships`),
        ]);
        setOrganization(org);
        setMemberships(members);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load organization.");
      }
    }
    void load();
  }, [slug]);

  async function inviteMember() {
    await apiFetch<MembershipResponse>(`/api/v1/organizations/${slug}/memberships`, {
      method: "POST",
      body: JSON.stringify({ email: inviteEmail, role: inviteRole }),
    });
    setInviteEmail("");
    const members = await apiFetch<MembershipResponse[]>(
      `/api/v1/organizations/${slug}/memberships`,
    );
    setMemberships(members);
  }

  if (!user) {
    return <p className="text-slate-300">Loading session...</p>;
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-sm uppercase tracking-[0.2em] text-emerald-400">Organization</p>
          <h1 className="text-3xl font-semibold">{organization?.name ?? slug}</h1>
          <p className="text-slate-400">Signed in as {user.user.display_name}</p>
        </div>
        <button
          type="button"
          onClick={() => void logout()}
          className="rounded-lg border border-slate-700 px-4 py-2 text-sm"
        >
          Log out
        </button>
      </div>

      {user.memberships.length > 1 ? (
        <label className="block text-sm text-slate-300">
          Active organization
          <select
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
            value={slug}
            onChange={(event) => setActiveSlug(event.target.value)}
          >
            {user.memberships.map((membership) => (
              <option key={membership.id} value={membership.organization_slug}>
                {membership.organization_name}
              </option>
            ))}
          </select>
        </label>
      ) : null}

      {error ? <p className="text-sm text-red-400">{error}</p> : null}

      <section className="rounded-2xl border border-slate-800 p-6">
        <h2 className="text-xl font-medium">Memberships</h2>
        <div className="mt-4 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="text-slate-400">
              <tr>
                <th className="py-2">Name</th>
                <th className="py-2">Email</th>
                <th className="py-2">Role</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {memberships.map((membership) => (
                <tr key={membership.id} className="border-t border-slate-800">
                  <td className="py-2">{membership.display_name}</td>
                  <td className="py-2">{membership.email}</td>
                  <td className="py-2">{membership.role}</td>
                  <td className="py-2">{membership.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {canInvite ? (
        <section className="rounded-2xl border border-slate-800 p-6">
          <h2 className="text-xl font-medium">Add existing user (MVP)</h2>
          <p className="mt-1 text-sm text-slate-400">
            Invitation email delivery is deferred. The user must register first.
          </p>
          <div className="mt-4 flex flex-col gap-3 sm:flex-row">
            <input
              type="email"
              placeholder="user@example.com"
              value={inviteEmail}
              onChange={(event) => setInviteEmail(event.target.value)}
              className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
            />
            <select
              value={inviteRole}
              onChange={(event) =>
                setInviteRole(event.target.value as (typeof ROLE_OPTIONS)[number])
              }
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
            >
              {ROLE_OPTIONS.map((role) => (
                <option key={role} value={role}>
                  {role}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => void inviteMember()}
              className="rounded-lg bg-emerald-500 px-4 py-2 font-medium text-slate-950"
            >
              Add member
            </button>
          </div>
        </section>
      ) : (
        <p className="text-sm text-slate-400">
          Your role ({activeMembership?.role}) cannot manage memberships.
        </p>
      )}

      {!canManageRoles ? null : null}
    </div>
  );
}
