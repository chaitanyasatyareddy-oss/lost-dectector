import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  Bell,
  CheckCircle2,
  Clock,
  Compass,
  PlusCircle,
  Search,
  Sparkles,
} from 'lucide-react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { ItemCard } from '../components/ItemCard';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import type { AgentTimelineEvent, ItemMatch, ItemRecord, NotificationItem, RecoveryRecord } from '../types';

type DashTab = 'matches' | 'lost' | 'found' | 'my' | 'recoveries';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [tab, setTab] = useState<DashTab>('matches');
  const [stats, setStats] = useState<Record<string, unknown> | null>(null);
  const [recentActivity, setRecentActivity] = useState<AgentTimelineEvent[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [matches, setMatches] = useState<ItemMatch[]>([]);
  const [lostItems, setLostItems] = useState<ItemRecord[]>([]);
  const [foundItems, setFoundItems] = useState<ItemRecord[]>([]);
  const [myItems, setMyItems] = useState<{ lost_items: ItemRecord[]; found_items: ItemRecord[] }>({
    lost_items: [],
    found_items: [],
  });
  const [recoveries, setRecoveries] = useState<RecoveryRecord[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.allSettled([
      api
        .get<{
          stats: Record<string, unknown>;
          recent_agent_activity: AgentTimelineEvent[];
          recent_notifications: NotificationItem[];
        }>('/api/dashboard/summary')
        .then((res) => {
          setStats(res.stats);
          setRecentActivity(res.recent_agent_activity || []);
          setNotifications(res.recent_notifications || []);
        }),
      api.get<{ matches: ItemMatch[] }>('/api/matches').then((r) => setMatches(r.matches || [])),
      api.get<{ items: ItemRecord[] }>('/api/items/lost?limit=6').then((r) => setLostItems(r.items || [])),
      api.get<{ items: ItemRecord[] }>('/api/items/found?limit=6').then((r) => setFoundItems(r.items || [])),
      api
        .get<{ lost_items: ItemRecord[]; found_items: ItemRecord[] }>('/api/items/my')
        .then((r) => setMyItems(r)),
      api.get<{ recoveries: RecoveryRecord[] }>('/api/recovery').then((r) => setRecoveries(r.recoveries || [])),
    ]).finally(() => setLoading(false));
  }, []);

  const kpis = [
    { label: 'Total Lost Reports', value: Number(stats?.total_lost || 0), icon: Search, color: 'text-rose-500 bg-rose-500/10' },
    { label: 'Total Found Reports', value: Number(stats?.total_found || 0), icon: Compass, color: 'text-emerald-500 bg-emerald-500/10' },
    { label: 'Potential Matches', value: Number(stats?.potential_matches || 0), icon: Sparkles, color: 'text-blue-500 bg-blue-500/10' },
    { label: 'Items Recovered', value: Number(stats?.recovered_items || 0), icon: CheckCircle2, color: 'text-purple-500 bg-purple-500/10' },
    { label: 'Pending Verification', value: Number(stats?.pending_verification || 0), icon: Clock, color: 'text-amber-500 bg-amber-500/10' },
  ];

  const categoryData = (stats?.category_breakdown as Array<{ category: string; count: number }>) || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Welcome, {user?.full_name}
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            AI Detective command center for lost &amp; found intelligence.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/report-lost"
            className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-rose-700"
          >
            <PlusCircle className="h-4 w-4" /> Report Lost Item
          </Link>
          <Link
            to="/report-found"
            className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700"
          >
            <PlusCircle className="h-4 w-4" /> Report Found Item
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div key={kpi.label} className="glass-card p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500 dark:text-slate-400">{kpi.label}</span>
                <div className={`rounded-lg p-2 ${kpi.color}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-2 text-2xl font-extrabold text-slate-900 dark:text-white">{kpi.value}</div>
            </div>
          );
        })}
      </div>

      {/* Chart + Recent Activity + Notifications */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="glass-card p-5 lg:col-span-5">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">Reports by Category</h2>
          <div className="mt-4 h-56 w-full">
            {categoryData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categoryData.slice(0, 7)}>
                  <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#3B82F6" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-slate-500">Loading chart...</div>
            )}
          </div>
        </div>

        <div className="glass-card p-5 lg:col-span-4">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <Activity className="h-4 w-4 text-blue-500" /> Recent AI Agent Activity
            </h2>
            <Link to="/agents" className="text-xs font-semibold text-blue-500 hover:underline">Monitor →</Link>
          </div>
          <div className="mt-3 space-y-2.5">
            {recentActivity.slice(0, 5).map((ev) => (
              <div key={ev.id} className="rounded-xl border border-slate-200/70 p-2.5 text-xs dark:border-slate-800">
                <div className="flex items-center justify-between font-semibold">
                  <span>{ev.agent_name}</span>
                  <span className="rounded bg-blue-500/15 px-1.5 py-0.5 text-[10px] text-blue-500">{ev.status}</span>
                </div>
                <div className="mt-0.5 text-[11px] text-slate-500">
                  {ev.is_demo ? 'Demo Activity • ' : ''}Duration {ev.duration_ms}ms
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card p-5 lg:col-span-3">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <Bell className="h-4 w-4 text-purple-500" /> Notifications
            </h2>
            <Link to="/notifications" className="text-xs font-semibold text-blue-500 hover:underline">View All</Link>
          </div>
          <div className="mt-3 space-y-2.5">
            {notifications.length === 0 ? (
              <p className="text-xs text-slate-500">No new notifications yet.</p>
            ) : (
              notifications.map((n) => (
                <div key={n.id} className="rounded-xl border border-slate-200/70 p-2.5 text-xs dark:border-slate-800">
                  <div className="font-semibold text-slate-800 dark:text-slate-100">{n.title}</div>
                  <p className="mt-0.5 line-clamp-2 text-[11px] text-slate-500">{n.message}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Tabs Section */}
      <div>
        <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
          {(
            [
              ['matches', `Possible Matches (${matches.length})`],
              ['lost', 'Lost Items'],
              ['found', 'Found Items'],
              ['my', 'My Reports'],
              ['recoveries', `My Recoveries (${recoveries.length})`],
            ] as Array<[DashTab, string]>
          ).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                tab === key
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800/80 dark:text-slate-300'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="mt-5">
          {loading ? (
            <div className="grid gap-4 md:grid-cols-2">
              {[1, 2].map((n) => (
                <div key={n} className="glass-card h-36 animate-pulse" />
              ))}
            </div>
          ) : tab === 'matches' && (
            <div className="grid gap-4 md:grid-cols-2">
              {matches.length === 0 ? (
                <div className="col-span-full glass-card p-8 text-center text-sm text-slate-500">
                  No candidate matches yet. Submit a lost or found item to activate the Smart Matching Agent.
                </div>
              ) : (
                matches.map((m) => (
                  <Link key={m.id} to={`/matches/${m.id}`} className="glass-card p-5 hover:border-blue-500/50">
                    <div className="flex items-center justify-between">
                      <span className="rounded-full bg-purple-500/15 px-2.5 py-0.5 text-xs font-semibold text-purple-500">
                        {m.confidence_level} Confidence
                      </span>
                      <span className="text-lg font-extrabold text-blue-600 dark:text-blue-400">{m.overall_score}/100</span>
                    </div>
                    <div className="mt-3 text-sm font-bold text-slate-900 dark:text-white">
                      {m.lost_item?.title} ↔ {m.found_item?.title}
                    </div>
                    <p className="mt-1 text-xs text-slate-500">{m.matching_reasons?.[0]}</p>
                    <div className="mt-3 text-xs font-semibold text-blue-500">Inspect Match &amp; Verify →</div>
                  </Link>
                ))
              )}
            </div>
          )}

          {!loading && tab === 'lost' && (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {lostItems.map((it) => <ItemCard key={it.id} item={it} type="lost" />)}
            </div>
          )}

          {!loading && tab === 'found' && (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {foundItems.map((it) => <ItemCard key={it.id} item={it} type="found" />)}
            </div>
          )}

          {!loading && tab === 'my' && (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {myItems.lost_items.map((it) => <ItemCard key={it.id} item={it} type="lost" />)}
              {myItems.found_items.map((it) => <ItemCard key={it.id} item={it} type="found" />)}
              {myItems.lost_items.length + myItems.found_items.length === 0 && (
                <div className="col-span-full glass-card p-8 text-center text-sm text-slate-500">
                  You have not submitted any reports yet.
                </div>
              )}
            </div>
          )}

          {!loading && tab === 'recoveries' && (
            <div className="space-y-3">
              {recoveries.length === 0 ? (
                <div className="glass-card p-8 text-center text-sm text-slate-500">
                  No active recovery records yet. Start verification on a potential match to coordinate recovery.
                </div>
              ) : (
                recoveries.map((rec) => (
                  <Link key={rec.id} to={`/recovery/${rec.id}`} className="glass-card flex items-center justify-between p-4 hover:border-blue-500/40">
                    <div>
                      <div className="font-semibold text-slate-900 dark:text-white">{rec.item_title}</div>
                      <div className="text-xs text-slate-500">{rec.category} • Status: {rec.status}</div>
                    </div>
                    <span className="rounded-xl bg-blue-600/15 px-3 py-1 text-xs font-semibold text-blue-500">Track →</span>
                  </Link>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
