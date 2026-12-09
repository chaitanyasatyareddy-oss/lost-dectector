import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, Check, CheckCheck } from 'lucide-react';
import { api } from '../services/api';
import type { NotificationItem } from '../types';

export const NotificationsPage: React.FC = () => {
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [filter, setFilter] = useState<'all' | 'unread'>('all');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get<{ notifications: NotificationItem[] }>(
        `/api/notifications${filter === 'unread' ? '?unread_only=true' : ''}`
      );
      setNotifications(res.notifications || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filter]);

  const markRead = async (id: string) => {
    await api.patch(`/api/notifications/${id}/read`);
    load();
  };

  const markAllRead = async () => {
    await api.patch('/api/notifications/read-all');
    load();
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Notification Center</h1>
          <p className="text-sm text-slate-500">Privacy-preserving alerts from the Notification Agent.</p>
        </div>
        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 dark:border-slate-800 dark:bg-slate-900">
            <button
              onClick={() => setFilter('all')}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                filter === 'all' ? 'bg-blue-600 text-white' : 'text-slate-500'
              }`}
            >
              All
            </button>
            <button
              onClick={() => setFilter('unread')}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                filter === 'unread' ? 'bg-blue-600 text-white' : 'text-slate-500'
              }`}
            >
              Unread
            </button>
          </div>
          <button
            onClick={markAllRead}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 px-3 py-2 text-xs font-semibold dark:border-slate-700"
          >
            <CheckCheck className="h-4 w-4 text-blue-500" /> Mark All Read
          </button>
        </div>
      </div>

      {loading ? (
        <div className="glass-card h-48 animate-pulse" />
      ) : notifications.length === 0 ? (
        <div className="glass-card p-12 text-center">
          <Bell className="mx-auto h-10 w-10 text-slate-400" />
          <p className="mt-3 text-sm text-slate-500">No notifications match this filter.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {notifications.map((n) => (
            <div
              key={n.id}
              className={`glass-card flex items-start justify-between gap-4 p-4 ${
                !n.is_read ? 'border-l-4 border-l-blue-500' : 'opacity-80'
              }`}
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-bold text-slate-900 dark:text-white">{n.title}</span>
                  {!n.is_read && <span className="h-2 w-2 rounded-full bg-blue-500" />}
                </div>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{n.message}</p>
                <div className="mt-2 flex items-center gap-3 text-[11px] text-slate-400">
                  <span>{new Date(n.created_at).toLocaleString()}</span>
                  {n.match_id && (
                    <Link to={`/matches/${n.match_id}`} className="font-semibold text-blue-500 hover:underline">
                      Open Match →
                    </Link>
                  )}
                </div>
              </div>
              {!n.is_read && (
                <button
                  onClick={() => markRead(n.id)}
                  className="shrink-0 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-semibold hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
                >
                  <Check className="inline h-3.5 w-3.5" /> Read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
