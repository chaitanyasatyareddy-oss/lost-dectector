import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { AlertCircle, CheckCircle2, Clock, Loader2, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, ApiError } from '../services/api';
import type { ItemMatch, VerificationRecord, VerificationResponseRecord } from '../types';

export const VerificationPage: React.FC = () => {
  const { user } = useAuth();
  const { matchId: routeMatchId } = useParams<{ matchId?: string }>();
  const [matches, setMatches] = useState<ItemMatch[]>([]);
  const [activeMatchId, setActiveMatchId] = useState<string>(routeMatchId || '');
  const [verification, setVerification] = useState<VerificationRecord | null>(null);
  const [responseRec, setResponseRec] = useState<VerificationResponseRecord | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<{ matches: ItemMatch[] }>('/api/matches')
      .then((res) => {
        const list = res.matches || [];
        setMatches(list);
        if (!routeMatchId && list.length > 0) {
          setActiveMatchId(list[0].id);
        }
      })
      .finally(() => setLoading(false));
  }, [routeMatchId]);

  const loadVerification = async (mId: string) => {
    if (!mId) return;
    setError('');
    try {
      const state = await api.get<{ verification: VerificationRecord | null; response: VerificationResponseRecord | null }>(
        `/api/verification/${mId}`
      );
      if (state.verification) {
        setVerification(state.verification);
        setResponseRec(state.response);
      } else {
        const started = await api.post<{ verification: VerificationRecord }>('/api/verification/start', { match_id: mId });
        setVerification(started.verification);
        setResponseRec(null);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load verification questions.');
    }
  };

  useEffect(() => {
    if (activeMatchId) {
      loadVerification(activeMatchId);
    }
  }, [activeMatchId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!verification) return;
    setSubmitting(true);
    setError('');
    try {
      const payload = {
        question_record_id: verification.id,
        match_id: verification.match_id,
        answers: verification.questions.map((q) => ({
          question_id: q.id,
          answer: answers[q.id] || '',
        })),
      };
      const res = await api.post<{ response: VerificationResponseRecord }>('/api/verification/answer', payload);
      setResponseRec(res.response);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Submission failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const activeMatch = matches.find((m) => m.id === activeMatchId);

  if (loading) {
    return (
      <div className="flex min-h-[40vh] items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Ownership Verification</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Answer private questions generated from protected item observations. Correct answers are never revealed publicly.
        </p>
      </div>

      {matches.length > 0 && (
        <div className="glass-card p-4">
          <label className="text-xs font-semibold text-slate-500">Select Matched Case</label>
          <select
            value={activeMatchId}
            onChange={(e) => setActiveMatchId(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            {matches.map((m) => (
              <option key={m.id} value={m.id}>
                {m.lost_item?.title} ↔ {m.found_item?.title} ({m.overall_score}/100)
              </option>
            ))}
          </select>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-500">
          <AlertCircle className="h-4 w-4" /> {error}
        </div>
      )}

      {activeMatch && (
        <div className="glass-card flex flex-wrap items-center justify-between gap-4 p-5">
          <div>
            <div className="text-xs font-semibold uppercase text-purple-500">Matched Item Summary</div>
            <div className="mt-1 font-bold text-slate-900 dark:text-white">{activeMatch.found_item?.title}</div>
            <div className="text-xs text-slate-500">
              Match Score: {activeMatch.overall_score}/100 ({activeMatch.confidence_level} Confidence)
            </div>
          </div>
          <span className="rounded-full bg-blue-500/15 px-3 py-1 text-xs font-semibold text-blue-500">
            Status: {responseRec ? responseRec.reviewer_decision : verification?.status || 'pending'}
          </span>
        </div>
      )}

      {responseRec ? (
        <div className="glass-card space-y-4 p-6">
          <div className="flex items-start gap-3">
            {responseRec.reviewer_decision === 'approved' ? (
              <CheckCircle2 className="h-6 w-6 text-emerald-500" />
            ) : (
              <Clock className="h-6 w-6 text-amber-500" />
            )}
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                {responseRec.reviewer_decision === 'approved'
                  ? 'Ownership Verification Approved!'
                  : responseRec.reviewer_decision === 'rejected'
                  ? 'Verification Rejected'
                  : 'Answers Submitted — Pending Security Administrator Approval'}
              </h2>
              <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{responseRec.ai_evaluation_notes}</p>
              <div className="mt-2 text-xs font-semibold text-blue-500">
                Verification Alignment Score: {responseRec.ai_evaluation_score}/100
              </div>
              {responseRec.suspicious_flags.length > 0 && (
                <div className="mt-3 rounded-xl bg-amber-500/10 p-3 text-xs text-amber-500">
                  Flags: {responseRec.suspicious_flags.join(' ')}
                </div>
              )}
              <div className="mt-4 flex flex-wrap gap-3">
                <Link to="/recovery" className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
                  Go to Recovery Tracking →
                </Link>
                <Link to="/admin" className="rounded-xl border border-slate-300 px-4 py-2 text-xs font-semibold dark:border-slate-700">
                  Admin Review Queue
                </Link>
              </div>
            </div>
          </div>
        </div>
      ) : verification ? (
        user && user.id !== verification.claimant_id && user.role !== 'admin' ? (
          <div className="glass-card space-y-3 p-6">
            <div className="flex items-center gap-2 text-sm font-bold text-blue-600 dark:text-blue-400">
              <Clock className="h-5 w-5" /> Awaiting Claimant Verification
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              Three private ownership verification questions have been sent to the lost-item claimant. For security,
              only the claimant and campus security administrators can submit or review private verification answers.
            </p>
            <Link to="/recovery" className="inline-block rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
              Track Recovery Status →
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="glass-card space-y-5 p-6">
            <div className="flex items-center gap-2 text-sm font-bold text-purple-600 dark:text-purple-400">
              <ShieldCheck className="h-5 w-5" /> Security Verification Questions
            </div>

            {verification.questions.map((q, idx) => (
              <div key={q.id} className="space-y-1.5">
                <label className="text-sm font-semibold text-slate-900 dark:text-white">
                  {idx + 1}. {q.prompt}
                </label>
                {q.hint && <p className="text-xs text-slate-500">{q.hint}</p>}
                <input
                  required
                  value={answers[q.id] || ''}
                  onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })}
                  placeholder="Enter your specific answer..."
                  className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
                />
              </div>
            ))}

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 py-3 text-sm font-semibold text-white"
            >
              {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
              Submit Answers for Secure Review
            </button>
          </form>
        )
      ) : null}
    </div>
  );
};
