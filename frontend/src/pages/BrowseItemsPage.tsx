import React, { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, Filter, Search } from 'lucide-react';
import { ItemCard } from '../components/ItemCard';
import { api } from '../services/api';
import { CAMPUS_ZONES, ITEM_CATEGORIES, type ItemRecord } from '../types';

export const BrowseItemsPage: React.FC = () => {
  const [activeType, setActiveType] = useState<'lost' | 'found'>('lost');
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [location, setLocation] = useState('All');
  const [color, setColor] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [sort, setSort] = useState<'newest' | 'match_score'>('newest');
  const [page, setPage] = useState(1);

  const [items, setItems] = useState<ItemRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const limit = 9;

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams({ page: String(page), limit: String(limit), sort });
    if (search.trim()) params.set('search', search.trim());
    if (category !== 'All') params.set('category', category);
    if (location !== 'All') params.set('location', location);
    if (color.trim()) params.set('color', color.trim());
    if (dateFrom) params.set('date_from', dateFrom);

    api
      .get<{ items: ItemRecord[]; total: number }>(`/api/items/${activeType}?${params.toString()}`)
      .then((res) => {
        setItems(res.items || []);
        setTotal(res.total || 0);
      })
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, [activeType, search, category, location, color, dateFrom, sort, page]);

  const totalPages = Math.max(1, Math.ceil(total / limit));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Browse Lost &amp; Found Reports</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Search across campus reports. Personal contact details and secret verification marks are hidden.
          </p>
        </div>

        <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 dark:border-slate-800 dark:bg-slate-900">
          <button
            onClick={() => {
              setActiveType('lost');
              setPage(1);
            }}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition ${
              activeType === 'lost' ? 'bg-rose-600 text-white' : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            Lost Items
          </button>
          <button
            onClick={() => {
              setActiveType('found');
              setPage(1);
            }}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition ${
              activeType === 'found' ? 'bg-emerald-600 text-white' : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            Found Items
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="glass-card grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-6">
        <div className="relative lg:col-span-2">
          <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search name, brand, description..."
            className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm dark:border-slate-700 dark:bg-slate-900"
          />
        </div>

        <select
          value={category}
          onChange={(e) => {
            setCategory(e.target.value);
            setPage(1);
          }}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
        >
          <option value="All">All Categories</option>
          {ITEM_CATEGORIES.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>

        <select
          value={location}
          onChange={(e) => {
            setLocation(e.target.value);
            setPage(1);
          }}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
        >
          <option value="All">All Locations</option>
          {CAMPUS_ZONES.map((z) => (
            <option key={z} value={z}>{z}</option>
          ))}
        </select>

        <input
          value={color}
          onChange={(e) => {
            setColor(e.target.value);
            setPage(1);
          }}
          placeholder="Color filter..."
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
        />

        <div className="flex gap-2">
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => {
              setDateFrom(e.target.value);
              setPage(1);
            }}
            title="From Date"
            className="w-full rounded-xl border border-slate-200 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-900"
          />
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as 'newest' | 'match_score')}
            className="rounded-xl border border-slate-200 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="newest">Newest</option>
            <option value="match_score">Top Match</option>
          </select>
        </div>
      </div>

      {/* Results Grid */}
      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="glass-card h-72 animate-pulse bg-slate-200/50 dark:bg-slate-800/40" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="glass-card p-12 text-center">
          <Filter className="mx-auto h-10 w-10 text-slate-400" />
          <h3 className="mt-3 font-semibold text-slate-900 dark:text-white">No Matching Reports Found</h3>
          <p className="mt-1 text-xs text-slate-500">Try clearing filters or switching between Lost and Found tabs.</p>
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => (
            <ItemCard key={item.id} item={item} type={activeType} />
          ))}
        </div>
      )}

      {/* Pagination */}
      <div className="flex items-center justify-between text-xs text-slate-500">
        <span>
          Showing page {page} of {totalPages} ({total} total {activeType} items)
        </span>
        <div className="flex gap-2">
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-1.5 disabled:opacity-40 dark:border-slate-700"
          >
            <ChevronLeft className="h-4 w-4" /> Prev
          </button>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-1.5 disabled:opacity-40 dark:border-slate-700"
          >
            Next <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
