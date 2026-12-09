import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, Flag, ShieldCheck, Sparkles, Tag, XCircle } from 'lucide-react';
import { api, ApiError, resolveMediaUrl } from '../services/api';
import type { ItemMatch } from '../types';

const CONFIDENCE_BADGE: Record<string, string> = {
  High: 'bg-emerald-500/15 text-emerald-500 border-emerald-500/30',
  Medium: 'bg-amber-500/15 text-amber-500 border-amber-500/30',
  Low: 'bg-slate-500/15 text-slate-400 border-slate-500/30',
};

export const MatchesPage: React.FC = () => {
  const { matchId } = useParams<{ matchId?: string }>();
  const navigate = useNavigate();
  const [matches, setMatches] = useState<ItemMatch[]>([]);
  const [selected, setSelected] = useState<ItemMatch | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionBusy, setActionBusy] = useState(false);
  const [error, setError] = useState('');

  const loadMatches = async () => {
    setLoading(true);
    try {
      const res = await api.get<{ matches: ItemMatch[] }>('/api/matches');
      const list = res.matches || [];
      setMatches(list);
      if (matchId) {
        setSelected(list.find((m) => m.id === matchId) || list[0] || null);
      } else {
        setSelected(list[0] || null);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMatches();
  }, [matchId]);

  const handleStartVerification = async (id: string) => {
    setActionBusy(true);
    setError('');
    try {
      await api.post('/api/verification/start', { match_id: id });
      navigate(`/verification/${id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to start verification.');
    } finally {
      setActionBusy(false);
    }
  };

  const handleDecision = async (id: string, action: 'reject' | 'report_incorrect') => {
    setActionBusy(true);
    setError('');
    try {
      await api.post(`/api/matches/${id}/decision`, { action, reason: `User selected ${action}` });
      await loadMatches();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to update match status.');
    } finally {
      setActionBusy(false);
    }
  };

  if (loading) {
    return <div className="glass-card h-72 animate-pulse" />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">AI Candidate Matches</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Confidence levels indicate signal similarity—never automatic proof of ownership. Complete verification before recovery.
        </p>
      </div>

      {matches.length === 0 ? (
        <div className="glass-card p-12 text-center text-sm text-slate-500">
          No candidate matches found yet. Submit a lost or found report to trigger the Multi-Agent Matching Engine.
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Match List */}
          <div className="space-y-3 lg:col-span-5">
            {matches.map((m) => (
              <button
                key={m.id}
                onClick={() => setSelected(m)}
                className={`w-full text-left glass-card p-4 transition ${
                  selected?.id === m.id ? 'border-blue-500 ring-2 ring-blue-500/20' : 'hover:border-blue-500/40'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${CONFIDENCE_BADGE[m.confidence_level]}`}>
                    {m.confidence_level} Confidence
                  </span>
                  <span className="text-base font-extrabold text-blue-600 dark:text-blue-400">{m.overall_score}/100</span>
                </div>
                <div className="mt-2 text-sm font-bold text-slate-900 dark:text-white">
                  {m.lost_item?.title || 'Lost Item'} ↔ {m.found_item?.title || 'Found Item'}
                </div>
                <div className="mt-1 flex items-center justify-between text-[11px] text-slate-500">
                  <span>Status: {m.status.replace(/_/g, ' ')}</span>
                  {m.is_demo && <span className="text-purple-400">Demo Scenario</span>}
                </div>
              </button>
            ))}
          </div>

          {/* Match Details Panel */}
          {selected && (
            <div className="glass-card space-y-5 p-6 lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4 dark:border-slate-800">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-purple-500">Potential Match Analysis</span>
                  <h2 className="mt-1 text-xl font-bold text-slate-900 dark:text-white">
                    {selected.lost_item?.title} ↔ {selected.found_item?.title}
                  </h2>
                </div>
                <div className="text-right">
                  <div className="text-2xl font-extrabold text-blue-600 dark:text-blue-400">{selected.overall_score}/100</div>
                  <div className="text-xs text-slate-500">{selected.confidence_level} Confidence</div>
                </div>
              </div>

              {error && (
                <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-500">{error}</div>
              )}

              {/* Side-by-side Visual Comparison */}
              <div className="grid gap-3 sm:grid-cols-2">
                {[
                  { label: 'Lost Item Report', item: selected.lost_item, badge: 'bg-rose-500/15 text-rose-500' },
                  { label: 'Found Item Report', item: selected.found_item, badge: 'bg-emerald-500/15 text-emerald-500' },
                ].map((side) => {
                  const imgUrl = side.item?.images?.[0]?.public_url ? resolveMediaUrl(side.item.images[0].public_url) : null;
                  return (
                    <div key={side.label} className="rounded-xl border border-slate-200/70 p-3 dark:border-slate-800">
                      <span className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${side.badge}`}>
                        {side.label}
                      </span>
                      <div className="mt-2 h-28 w-full overflow-hidden rounded-lg bg-slate-900">
                        {imgUrl ? (
                          <img src={imgUrl} alt={side.item?.title || side.label} className="h-full w-full object-cover" />
                        ) : (
                          <div className="flex h-full items-center justify-center text-xs text-slate-500">
                            <Tag className="mr-1.5 h-4 w-4" /> No Photo
                          </div>
                        )}
                      </div>
                      <div className="mt-2 text-xs font-bold text-slate-900 dark:text-white">{side.item?.title}</div>
                      <div className="text-[11px] text-slate-500">
                        {side.item?.color} {side.item?.brand ? `• ${side.item.brand}` : ''} • {side.item?.campus_zone}
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                {[
                  { label: 'Visual Similarity (35%)', score: selected.visual_score },
                  { label: 'Description Similarity (25%)', score: selected.description_score },
                  { label: 'Category & Color (15%)', score: selected.category_color_score },
                  { label: 'Location Compatibility (15%)', score: selected.location_score },
                  { label: 'Time Compatibility (10%)', score: selected.time_score },
                ].map((sig) => (
                  <div key={sig.label} className="rounded-xl bg-slate-100/70 p-3 dark:bg-slate-900/70">
                    <div className="flex justify-between text-xs font-medium">
                      <span>{sig.label}</span>
                      <span className="font-bold">{sig.score}/100</span>
                    </div>
                    <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                      <div className="h-full rounded-full bg-gradient-to-r from-blue-600 to-purple-500" style={{ width: `${sig.score}%` }} />
                    </div>
                  </div>
                ))}
              </div>

              <div>
                <h3 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-500">
                  <Sparkles className="h-4 w-4" /> Why AI Suggested This Match
                </h3>
                <ul className="mt-2 space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
                  {selected.matching_reasons.map((reason, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                      <span>{reason}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {selected.conflicting_info.length > 0 && (
                <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-600 dark:text-amber-300">
                  <div className="flex items-center gap-1.5 font-bold">
                    <AlertTriangle className="h-4 w-4" /> Conflicting Information Detected
                  </div>
                  <ul className="mt-1.5 list-disc pl-5">
                    {selected.conflicting_info.map((c, idx) => (
                      <li key={idx}>{c}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="rounded-xl bg-blue-500/10 p-3.5 text-xs text-blue-600 dark:text-blue-300">
                <strong>Recommendation:</strong> {selected.recommendation}
              </div>

              <div className="flex flex-wrap gap-2.5 pt-2">
                <button
                  disabled={actionBusy || selected.status === 'rejected'}
                  onClick={() => handleStartVerification(selected.id)}
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-50"
                >
                  <ShieldCheck className="h-4 w-4" /> Start Ownership Verification
                </button>
                {selected.found_item && (
                  <Link
                    to={`/items/found/${selected.found_item.id}`}
                    className="rounded-xl border border-slate-300 px-4 py-2.5 text-xs font-semibold dark:border-slate-700"
                  >
                    View Found Item
                  </Link>
                )}
                <button
                  disabled={actionBusy}
                  onClick={() => handleDecision(selected.id, 'reject')}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/30 px-3.5 py-2.5 text-xs font-semibold text-rose-500 hover:bg-rose-500/10"
                >
                  <XCircle className="h-4 w-4" /> Reject Match
                </button>
                <button
                  disabled={actionBusy}
                  onClick={() => handleDecision(selected.id, 'report_incorrect')}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-amber-500/30 px-3.5 py-2.5 text-xs font-semibold text-amber-500 hover:bg-amber-500/10"
                >
                  <Flag className="h-4 w-4" /> Report Incorrect Match
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
