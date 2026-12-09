import React, { useEffect, useState } from 'react';
import { Activity, AlertTriangle, CheckCircle2, Clock, Cpu, Loader2, Play, XCircle } from 'lucide-react';
import { api } from '../services/api';
import type { AgentStatusCard, AgentTimelineEvent } from '../types';

const STATUS_STYLE: Record<string, string> = {
  Waiting: 'bg-slate-500/15 text-slate-400 border-slate-500/30',
  Processing: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
  Completed: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  'Needs Review': 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  Failed: 'bg-rose-500/15 text-rose-400 border-rose-500/30',
};

export const AgentMonitorPage: React.FC = () => {
  const [agents, setAgents] = useState<AgentStatusCard[]>([]);
  const [timeline, setTimeline] = useState<AgentTimelineEvent[]>([]);
  const [runningDemo, setRunningDemo] = useState(false);
  const [demoNotice, setDemoNotice] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('All');

  const load = async () => {
    const res = await api.get<{ agents: AgentStatusCard[]; timeline: AgentTimelineEvent[] }>('/api/agents/activity');
    setAgents(res.agents || []);
    setTimeline(res.timeline || []);
  };

  useEffect(() => {
    load();
  }, []);

  const runBlackWalletDemo = async () => {
    setRunningDemo(true);
    setDemoNotice('');
    try {
      const res = await api.post<{ scenario: string; turns_executed: number; matches: unknown[] }>(
        '/api/agents/demo-scenario'
      );
      setDemoNotice(
        `Executed "${res.scenario}" across ${res.turns_executed} orchestrated turns (${res.matches.length} candidate match scored).`
      );
      await load();
    } finally {
      setRunningDemo(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Multi-Agent Activity Monitor</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Live handoff telemetry across the Central AI Orchestrator and 5 specialized agents.
          </p>
        </div>

        <button
          onClick={runBlackWalletDemo}
          disabled={runningDemo}
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 px-5 py-2.5 text-xs font-semibold text-white shadow-lg shadow-blue-600/20 disabled:opacity-60"
        >
          {runningDemo ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
          Run Black Wallet Demo Scenario
        </button>
      </div>

      {demoNotice && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3.5 text-xs text-emerald-500">
          <CheckCircle2 className="h-4 w-4 shrink-0" /> {demoNotice}
        </div>
      )}

      {/* Agent Cards Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {agents.map((ag) => (
          <div key={ag.agent_name} className="glass-card flex flex-col justify-between p-5">
            <div>
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600/15 text-blue-500">
                    <Cpu className="h-4 w-4" />
                  </div>
                  <div>
                    <h2 className="text-sm font-bold text-slate-900 dark:text-white">{ag.agent_name}</h2>
                    <div className="text-[11px] font-medium text-purple-500">{ag.agent_role}</div>
                  </div>
                </div>
                <span className={`rounded-full border px-2.5 py-0.5 text-[10px] font-semibold ${STATUS_STYLE[ag.status]}`}>
                  {ag.status}
                </span>
              </div>

              <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">{ag.description}</p>

              <div className="mt-3 space-y-2 text-[11px]">
                <div className="rounded-lg bg-slate-100/80 p-2 dark:bg-slate-900/70">
                  <div className="font-semibold text-slate-500">Last Input</div>
                  <pre className="mt-0.5 overflow-x-auto text-[10px] text-slate-700 dark:text-slate-300">
                    {JSON.stringify(ag.input_payload, null, 1)}
                  </pre>
                </div>
                <div className="rounded-lg bg-slate-100/80 p-2 dark:bg-slate-900/70">
                  <div className="font-semibold text-slate-500">Last Output</div>
                  <pre className="mt-0.5 overflow-x-auto text-[10px] text-slate-700 dark:text-slate-300">
                    {JSON.stringify(ag.output_payload, null, 1)}
                  </pre>
                </div>
              </div>
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/70 pt-3 text-[11px] text-slate-500 dark:border-slate-800">
              <span className="flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" /> {ag.duration_ms} ms
              </span>
              <div className="flex items-center gap-2">
                {ag.status === 'Failed' ? (
                  <span className="inline-flex items-center gap-1 font-semibold text-rose-500">
                    <XCircle className="h-3.5 w-3.5" /> Failed
                  </span>
                ) : ag.status === 'Completed' ? (
                  <span className="inline-flex items-center gap-1 font-semibold text-emerald-500">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Success
                  </span>
                ) : null}
                {ag.needs_human_approval && (
                  <span className="inline-flex items-center gap-1 text-amber-500 font-semibold">
                    <AlertTriangle className="h-3.5 w-3.5" /> Human Approval
                  </span>
                )}
                {ag.is_demo && <span className="rounded bg-purple-500/15 px-1.5 py-0.5 text-purple-400">Demo</span>}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Real-Time Workflow Timeline */}
      <div className="glass-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
            <Activity className="h-4 w-4 text-blue-500" /> Orchestration Execution Timeline
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="All">All Statuses</option>
            <option value="Completed">Completed</option>
            <option value="Needs Review">Needs Review</option>
            <option value="Waiting">Waiting</option>
            <option value="Failed">Failed</option>
          </select>
        </div>
        <div className="mt-4 space-y-2.5">
          {timeline
            .filter((ev) => statusFilter === 'All' || ev.status === statusFilter)
            .slice(0, 20)
            .map((ev) => (
            <div
              key={ev.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200/70 px-4 py-2.5 text-xs dark:border-slate-800"
            >
              <div className="flex items-center gap-3">
                <span className="font-mono text-[11px] text-slate-400">
                  {new Date(ev.created_at).toLocaleTimeString()}
                </span>
                <span className="font-bold text-slate-900 dark:text-white">{ev.agent_name}</span>
                <span className="text-slate-500">({ev.agent_role})</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[11px] text-slate-400">{ev.duration_ms}ms</span>
                {ev.is_demo && <span className="rounded bg-purple-500/15 px-2 py-0.5 text-[10px] text-purple-400">Demo</span>}
                <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${STATUS_STYLE[ev.status]}`}>
                  {ev.status}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
