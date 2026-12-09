import React, { useEffect, useState } from 'react';
import { CheckCircle2, Shield, Trash2, Users, XCircle } from 'lucide-react';
import { api } from '../services/api';
import type { ItemRecord, RecoveryRecord } from '../types';

interface AdminPayload {
  stats: Record<string, number>;
  users: Array<{ id: string; full_name: string; email: string; organization: string; role: string }>;
  lost_items: ItemRecord[];
  found_items: ItemRecord[];
  verifications: Array<{
    id: string;
    match_id: string;
    item_title: string;
    claimant_name: string;
    ai_evaluation_score: number;
    ai_evaluation_notes: string;
    suspicious_flags: string[];
    reviewer_decision: string;
    protected_reference_summary?: string;
    answers: Array<{ question_id: string; answer: string }>;
  }>;
  recoveries: RecoveryRecord[];
  audit_logs: Array<{ id: string; action: string; target_type: string; created_at: string; details: Record<string, unknown> }>;
}

export const AdminDashboardPage: React.FC = () => {
  const [data, setData] = useState<AdminPayload | null>(null);
  const [tab, setTab] = useState<'verifications' | 'reports' | 'recoveries' | 'users' | 'audit'>('verifications');

  const load = () => {
    api.get<AdminPayload>('/api/admin/dashboard').then(setData).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const decideVerification = async (id: string, decision: 'approved' | 'rejected' | 'disputed') => {
    await api.post(`/api/admin/verifications/${id}/decision`, {
      decision,
      notes: `Administrator marked verification as ${decision}.`,
    });
    load();
  };

  const removeItem = async (itemType: 'lost' | 'found', id: string) => {
    await api.patch(`/api/admin/items/${id}`, { item_type: itemType, status: 'removed', reason: 'Moderated by admin' });
    load();
  };

  const updateUserRole = async (id: string, role: 'user' | 'moderator' | 'admin') => {
    await api.patch(`/api/admin/users/${id}/role`, { role });
    load();
  };

  if (!data) {
    return <div className="glass-card h-72 animate-pulse" />;
  }

  const statCards = [
    ['Total Users', data.stats.total_users],
    ['Lost Reports', data.stats.total_lost],
    ['Found Reports', data.stats.total_found],
    ['Potential Matches', data.stats.potential_matches],
    ['Pending Verifications', data.stats.pending_verification],
    ['Recovered Items', data.stats.recovered_items],
    ['Disputed Claims', data.stats.disputed_claims],
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-purple-600/20 text-purple-500">
          <Shield className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Administrator Security Portal</h1>
          <p className="text-xs text-slate-500">Manage verifications, disputed claims, moderation, user roles, and audit logs.</p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
        {statCards.map(([label, val]) => (
          <div key={String(label)} className="glass-card p-3.5 text-center">
            <div className="text-xl font-extrabold text-blue-600 dark:text-blue-400">{val}</div>
            <div className="mt-0.5 text-[11px] text-slate-500">{label}</div>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
        {(['verifications', 'reports', 'recoveries', 'users', 'audit'] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`rounded-xl px-4 py-2 text-xs font-semibold capitalize ${
              tab === t ? 'bg-purple-600 text-white' : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 'verifications' && (
        <div className="space-y-3">
          {data.verifications.length === 0 ? (
            <div className="glass-card p-8 text-center text-sm text-slate-500">No verification submissions awaiting review.</div>
          ) : (
            data.verifications.map((v) => (
              <div key={v.id} className="glass-card space-y-3 p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="font-bold text-slate-900 dark:text-white">{v.item_title}</div>
                    <div className="text-xs text-slate-500">
                      Claimant: {v.claimant_name} • AI Evaluation: {v.ai_evaluation_score}/100
                    </div>
                  </div>
                  <span className="rounded-full bg-blue-500/15 px-3 py-1 text-xs font-semibold text-blue-500">
                    {v.reviewer_decision}
                  </span>
                </div>
                <div className="rounded-xl bg-slate-100/80 p-3 text-xs dark:bg-slate-900/70">
                  <div><strong>Claimant Answers:</strong> {v.answers.map((a) => a.answer).join(' | ')}</div>
                  {v.protected_reference_summary && (
                    <div className="mt-1 text-purple-400">
                      <strong>Protected Reference:</strong> {v.protected_reference_summary}
                    </div>
                  )}
                </div>
                {v.suspicious_flags.length > 0 && (
                  <div className="text-xs text-amber-500">Flags: {v.suspicious_flags.join(' ')}</div>
                )}
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => decideVerification(v.id, 'approved')}
                    className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Approve Ownership
                  </button>
                  <button
                    onClick={() => decideVerification(v.id, 'rejected')}
                    className="inline-flex items-center gap-1 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Reject
                  </button>
                  <button
                    onClick={() => decideVerification(v.id, 'disputed')}
                    className="rounded-xl border border-amber-500/40 px-3.5 py-2 text-xs font-semibold text-amber-500"
                  >
                    Mark Disputed
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {tab === 'reports' && (
        <div className="grid gap-3 md:grid-cols-2">
          {[...data.lost_items.map((i) => ({ ...i, _t: 'lost' as const })), ...data.found_items.map((i) => ({ ...i, _t: 'found' as const }))].map((it) => (
            <div key={it.id} className="glass-card flex items-center justify-between p-4 text-xs">
              <div>
                <span className="font-bold uppercase text-blue-500">{it._t}</span> •{' '}
                <span className="font-semibold text-slate-900 dark:text-white">{it.title}</span>
                <div className="text-slate-500">{it.category} • {it.status}</div>
              </div>
              {it.status !== 'removed' && (
                <button
                  onClick={() => removeItem(it._t, it.id)}
                  className="rounded-lg border border-rose-500/30 p-2 text-rose-500 hover:bg-rose-500/10"
                  title="Remove report"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === 'recoveries' && (
        <div className="space-y-3">
          {data.recoveries.map((r) => (
            <div key={r.id} className="glass-card flex flex-wrap items-center justify-between gap-2 p-4 text-xs">
              <div>
                <div className="font-bold text-slate-900 dark:text-white">{r.item_title}</div>
                <div className="text-slate-500">Status: {r.status} • Desk: {r.handover_location_private}</div>
              </div>
              {r.status === 'Disputed' && (
                <button
                  onClick={() =>
                    api.patch(`/api/recovery/${r.id}/status`, {
                      status: 'Verification Approved',
                      admin_resolution_notes: 'Dispute resolved by Campus Security Admin.',
                    }).then(load)
                  }
                  className="rounded-xl bg-blue-600 px-3 py-1.5 font-semibold text-white"
                >
                  Resolve Dispute
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === 'users' && (
        <div className="space-y-2.5">
          {data.users.map((u) => (
            <div key={u.id} className="glass-card flex flex-wrap items-center justify-between gap-3 p-4 text-xs">
              <div className="flex items-center gap-2.5">
                <Users className="h-4 w-4 text-blue-500" />
                <div>
                  <div className="font-bold text-slate-900 dark:text-white">{u.full_name}</div>
                  <div className="text-slate-500">{u.email} • {u.organization}</div>
                </div>
              </div>
              <select
                value={u.role}
                onChange={(e) => updateUserRole(u.id, e.target.value as 'user' | 'moderator' | 'admin')}
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
              >
                <option value="user">user</option>
                <option value="moderator">moderator</option>
                <option value="admin">admin</option>
              </select>
            </div>
          ))}
        </div>
      )}

      {tab === 'audit' && (
        <div className="space-y-2">
          {data.audit_logs.map((log) => (
            <div key={log.id} className="glass-card flex items-center justify-between p-3 text-xs">
              <div>
                <span className="font-mono font-bold text-purple-500">{log.action}</span> on{' '}
                <span>{log.target_type}</span>
              </div>
              <span className="text-slate-400">{new Date(log.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
