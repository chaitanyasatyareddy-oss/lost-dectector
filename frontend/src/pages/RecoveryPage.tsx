import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { AlertTriangle, CalendarCheck, CheckCircle2, MapPin, ShieldAlert } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, ApiError } from '../services/api';
import type { RecoveryRecord } from '../types';

const TIMELINE_STEPS = [
  'Match Found',
  'Awaiting Verification',
  'Verification In Progress',
  'Verification Approved',
  'Handover Scheduled',
  'Successfully Recovered',
];

export const RecoveryPage: React.FC = () => {
  const { recoveryId } = useParams<{ recoveryId?: string }>();
  const { user } = useAuth();
  const [recoveries, setRecoveries] = useState<RecoveryRecord[]>([]);
  const [selected, setSelected] = useState<RecoveryRecord | null>(null);
  const [scheduleInput, setScheduleInput] = useState('2026-12-10T14:30');
  const [locationInput, setLocationInput] = useState('');
  const [disputeReason, setDisputeReason] = useState('');
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  const load = async () => {
    const res = await api.get<{ recoveries: RecoveryRecord[] }>('/api/recovery');
    const list = res.recoveries || [];
    setRecoveries(list);
    const active = (recoveryId ? list.find((r) => r.id === recoveryId) : null) || list[0] || null;
    setSelected(active);
    if (active) setLocationInput(active.handover_location_private || 'Student Union Security Desk Room 104');
  };

  useEffect(() => {
    load();
  }, [recoveryId]);

  const handleSchedule = async () => {
    if (!selected) return;
    setError('');
    setMessage('');
    try {
      await api.patch(`/api/recovery/${selected.id}/status`, {
        handover_location_private: locationInput,
        handover_scheduled_at: new Date(scheduleInput).toISOString(),
      });
      setMessage('Safe campus handover scheduled.');
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to schedule handover.');
    }
  };

  const handleConfirm = async () => {
    if (!selected) return;
    setError('');
    setMessage('');
    try {
      await api.patch(`/api/recovery/${selected.id}/status`, { confirm_handover: true });
      setMessage('Your handover confirmation has been recorded.');
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to confirm handover.');
    }
  };

  const handleDispute = async () => {
    if (!selected || !disputeReason.trim()) return;
    setError('');
    try {
      await api.patch(`/api/recovery/${selected.id}/status`, { dispute_reason: disputeReason.trim() });
      setMessage('Dispute raised and escalated to Campus Security Admin.');
      setDisputeReason('');
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to submit dispute.');
    }
  };

  const stepIndex = selected ? TIMELINE_STEPS.indexOf(selected.status) : -1;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Recovery Coordination &amp; Tracking</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Track verification progress, schedule a safe campus desk handover, and confirm receipt by both parties.
        </p>
      </div>

      {recoveries.length === 0 ? (
        <div className="glass-card p-12 text-center text-sm text-slate-500">No active recovery records yet.</div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-3 lg:col-span-4">
            {recoveries.map((rec) => (
              <button
                key={rec.id}
                onClick={() => {
                  setSelected(rec);
                  setLocationInput(rec.handover_location_private || '');
                }}
                className={`w-full text-left glass-card p-4 transition ${
                  selected?.id === rec.id ? 'border-blue-500 ring-2 ring-blue-500/20' : ''
                }`}
              >
                <div className="font-bold text-slate-900 dark:text-white">{rec.item_title}</div>
                <div className="mt-1 text-xs text-slate-500">{rec.category}</div>
                <span className="mt-2 inline-block rounded-full bg-blue-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-blue-500">
                  {rec.status}
                </span>
              </button>
            ))}
          </div>

          {selected && (
            <div className="glass-card space-y-6 p-6 lg:col-span-8">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-xl font-bold text-slate-900 dark:text-white">{selected.item_title}</h2>
                <span className="rounded-full bg-purple-500/15 px-3 py-1 text-xs font-semibold text-purple-500">
                  {selected.status}
                </span>
              </div>

              {error && <div className="rounded-xl bg-rose-500/10 p-3 text-xs text-rose-500">{error}</div>}
              {message && <div className="rounded-xl bg-emerald-500/10 p-3 text-xs text-emerald-500">{message}</div>}

              {/* Progress Timeline */}
              <div className="space-y-3">
                {TIMELINE_STEPS.map((label, idx) => {
                  const done = stepIndex >= idx;
                  return (
                    <div key={label} className="flex items-center gap-3">
                      <div
                        className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                          done
                            ? 'bg-gradient-to-r from-blue-600 to-purple-600 text-white'
                            : 'border border-slate-300 text-slate-400 dark:border-slate-700'
                        }`}
                      >
                        {done ? '✓' : idx + 1}
                      </div>
                      <span className={`text-sm font-medium ${done ? 'text-slate-900 dark:text-white' : 'text-slate-400'}`}>
                        {label}
                      </span>
                    </div>
                  );
                })}
              </div>

              {selected.status === 'Disputed' && (
                <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-500">
                  <AlertTriangle className="mb-1 inline h-4 w-4" /> Disputed: {selected.dispute_reason}
                  {selected.admin_resolution_notes && <div className="mt-1">Admin Note: {selected.admin_resolution_notes}</div>}
                </div>
              )}

              {/* Private Handover Box */}
              <div className="rounded-2xl border border-blue-500/25 bg-blue-500/5 p-4 space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold text-blue-600 dark:text-blue-400">
                  <MapPin className="h-4 w-4" /> Private Safe Handover Coordination (Hidden from Public)
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="text-[11px] font-semibold">Campus Handover Desk</label>
                    <input
                      value={locationInput}
                      onChange={(e) => setLocationInput(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>
                  <div>
                    <label className="text-[11px] font-semibold">Preferred Date &amp; Time</label>
                    <input
                      type="datetime-local"
                      value={scheduleInput}
                      onChange={(e) => setScheduleInput(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>
                </div>

                <div className="flex flex-wrap gap-2.5 pt-1">
                  <button
                    onClick={handleSchedule}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white"
                  >
                    <CalendarCheck className="h-4 w-4" /> Schedule Handover
                  </button>
                  <button
                    onClick={handleConfirm}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white"
                  >
                    <CheckCircle2 className="h-4 w-4" /> Confirm Handover Received / Completed
                  </button>
                </div>

                <div className="flex flex-wrap gap-4 text-xs text-slate-500">
                  <span>Owner Confirmed: <strong>{selected.owner_confirmed ? 'Yes' : 'Pending'}</strong></span>
                  <span>Finder Confirmed: <strong>{selected.finder_confirmed ? 'Yes' : 'Pending'}</strong></span>
                  {user && <span>Your Role ID: {user.id === selected.lost_owner_id ? 'Lost Owner' : user.id === selected.finder_id ? 'Finder' : user.role}</span>}
                </div>
              </div>

              {/* Raise Dispute */}
              <div className="flex flex-wrap gap-2 pt-2">
                <input
                  value={disputeReason}
                  onChange={(e) => setDisputeReason(e.target.value)}
                  placeholder="Report an issue or dispute claim for admin review..."
                  className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-900"
                />
                <button
                  onClick={handleDispute}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/30 px-3.5 py-2 text-xs font-semibold text-rose-500 hover:bg-rose-500/10"
                >
                  <ShieldAlert className="h-4 w-4" /> Escalate Dispute
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
