import React from 'react';
import { Link } from 'react-router-dom';
import { Calendar, MapPin, ShieldAlert, Tag } from 'lucide-react';
import { resolveMediaUrl } from '../services/api';
import type { ItemRecord } from '../types';

const STATUS_STYLES: Record<string, string> = {
  open: 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/20',
  match_found: 'bg-purple-500/15 text-purple-600 dark:text-purple-300 border-purple-500/30',
  verification_in_progress: 'bg-amber-500/15 text-amber-600 dark:text-amber-300 border-amber-500/30',
  recovered: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border-emerald-500/30',
  closed: 'bg-slate-500/15 text-slate-600 dark:text-slate-400 border-slate-500/20',
};

export const ItemCard: React.FC<{ item: ItemRecord; type: 'lost' | 'found' }> = ({ item, type }) => {
  const imageUrl = item.images?.[0]?.public_url ? resolveMediaUrl(item.images[0].public_url) : null;
  const dateLabel = type === 'lost' ? item.last_seen_date : item.found_date;
  const locationLabel = type === 'lost' ? item.last_seen_location : item.found_location;

  return (
    <Link
      to={`/items/${type}/${item.id}`}
      className="group glass-card overflow-hidden transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-500/50 hover:shadow-lg hover:shadow-blue-600/10"
    >
      <div className="relative h-44 w-full overflow-hidden bg-slate-900">
        {imageUrl ? (
          <img
            src={imageUrl}
            alt={item.title}
            className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-105"
          />
        ) : (
          <div className="flex h-full w-full flex-col items-center justify-center bg-gradient-to-br from-navy-900 to-navy-700 text-slate-400">
            <Tag className="h-8 w-8 opacity-60" />
            <span className="mt-2 text-xs">No Photo Attached</span>
          </div>
        )}

        <div className="absolute left-3 top-3 flex items-center gap-1.5">
          <span
            className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide backdrop-blur-md ${
              type === 'lost' ? 'bg-rose-600/90 text-white' : 'bg-emerald-600/90 text-white'
            }`}
          >
            {type}
          </span>
          {item.is_demo && (
            <span className="rounded-full bg-slate-900/80 px-2 py-0.5 text-[10px] font-medium text-slate-200 backdrop-blur-md">
              Demo
            </span>
          )}
        </div>

        <span
          className={`absolute right-3 top-3 rounded-full border px-2.5 py-0.5 text-[11px] font-medium backdrop-blur-md ${
            STATUS_STYLES[item.status] || STATUS_STYLES.open
          }`}
        >
          {item.status.replace(/_/g, ' ')}
        </span>
      </div>

      <div className="p-4">
        <div className="flex items-start justify-between gap-2">
          <h3 className="line-clamp-1 text-base font-semibold text-slate-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400">
            {item.title}
          </h3>
        </div>
        <p className="mt-1 line-clamp-2 text-xs text-slate-600 dark:text-slate-400">{item.description}</p>

        <div className="mt-3 flex flex-wrap gap-1.5 text-[11px]">
          <span className="rounded-md bg-slate-100 px-2 py-0.5 font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
            {item.category}
          </span>
          <span className="rounded-md bg-slate-100 px-2 py-0.5 text-slate-700 dark:bg-slate-800 dark:text-slate-300">
            {item.color}
          </span>
          {item.brand && (
            <span className="rounded-md bg-blue-500/10 px-2 py-0.5 text-blue-700 dark:text-blue-300">
              {item.brand}
            </span>
          )}
        </div>

        <div className="mt-3 space-y-1 border-t border-slate-200/70 pt-3 text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
          <div className="flex items-center gap-1.5">
            <MapPin className="h-3.5 w-3.5 shrink-0 text-blue-500" />
            <span className="line-clamp-1">{locationLabel}</span>
            {item.is_valuable_restricted && (
              <span title="Exact location protected">
                <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-amber-500" />
              </span>
            )}
          </div>
          <div className="flex items-center gap-1.5">
            <Calendar className="h-3.5 w-3.5 shrink-0 text-purple-500" />
            <span>{dateLabel}</span>
          </div>
        </div>
      </div>
    </Link>
  );
};
