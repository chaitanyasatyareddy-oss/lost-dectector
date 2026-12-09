import React, { useEffect, useState } from 'react';
import { MapPin } from 'lucide-react';
import { api } from '../services/api';
import { CAMPUS_ZONES, type ItemRecord } from '../types';

const ZONE_POSITIONS: Record<string, { x: number; y: number }> = {
  'Central Library': { x: 48, y: 42 },
  'Student Union': { x: 52, y: 65 },
  'Science Building': { x: 70, y: 36 },
  'Engineering Hall': { x: 28, y: 28 },
  'Dining Commons': { x: 76, y: 66 },
  'Athletic Complex': { x: 20, y: 74 },
  'North Dorms': { x: 50, y: 16 },
  'Lecture Hall B': { x: 72, y: 50 },
};

export const CampusMapPage: React.FC = () => {
  const [lost, setLost] = useState<ItemRecord[]>([]);
  const [found, setFound] = useState<ItemRecord[]>([]);
  const [selectedZone, setSelectedZone] = useState<string>('Central Library');

  useEffect(() => {
    api.get<{ items: ItemRecord[] }>('/api/items/lost?limit=30').then((r) => setLost(r.items || [])).catch(() => {});
    api.get<{ items: ItemRecord[] }>('/api/items/found?limit=30').then((r) => setFound(r.items || [])).catch(() => {});
  }, []);

  const zoneLost = lost.filter((i) => i.campus_zone === selectedZone);
  const zoneFound = found.filter((i) => i.campus_zone === selectedZone);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Interactive Campus Hotspot Map</h1>
        <p className="text-sm text-slate-500">Click any campus zone to inspect active lost &amp; found density.</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="glass-card relative h-96 overflow-hidden bg-gradient-to-br from-[#0A1128] to-[#172554] p-4 lg:col-span-7">
          <div className="absolute inset-4 rounded-2xl border border-blue-400/20 bg-[radial-gradient(circle_at_center,_rgba(59,130,246,0.12),transparent_70%)]">
            {CAMPUS_ZONES.map((zone) => {
              const pos = ZONE_POSITIONS[zone];
              const count =
                lost.filter((i) => i.campus_zone === zone).length +
                found.filter((i) => i.campus_zone === zone).length;
              const active = selectedZone === zone;
              return (
                <button
                  key={zone}
                  onClick={() => setSelectedZone(zone)}
                  style={{ left: `${pos.x}%`, top: `${pos.y}%` }}
                  className={`absolute -translate-x-1/2 -translate-y-1/2 rounded-xl px-2.5 py-1.5 text-[11px] font-semibold transition ${
                    active
                      ? 'bg-gradient-to-r from-blue-500 to-purple-500 text-white shadow-lg ring-4 ring-blue-400/30'
                      : 'bg-slate-900/90 text-slate-200 border border-slate-700 hover:border-blue-400'
                  }`}
                >
                  <MapPin className="mr-1 inline h-3 w-3" />
                  {zone} ({count})
                </button>
              );
            })}
          </div>
        </div>

        <div className="glass-card space-y-4 p-5 lg:col-span-5">
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">{selectedZone}</h2>
          <div className="grid grid-cols-2 gap-3 text-center text-xs">
            <div className="rounded-xl bg-rose-500/10 p-3">
              <div className="text-xl font-extrabold text-rose-500">{zoneLost.length}</div>
              <div>Lost Reports</div>
            </div>
            <div className="rounded-xl bg-emerald-500/10 p-3">
              <div className="text-xl font-extrabold text-emerald-500">{zoneFound.length}</div>
              <div>Found Reports</div>
            </div>
          </div>

          <div className="space-y-2 max-h-56 overflow-y-auto text-xs">
            {[...zoneLost.map((i) => ({ ...i, _t: 'Lost' })), ...zoneFound.map((i) => ({ ...i, _t: 'Found' }))].map((it) => (
              <div key={it.id} className="rounded-xl border border-slate-200/70 p-2.5 dark:border-slate-800">
                <span className={it._t === 'Lost' ? 'font-bold text-rose-500' : 'font-bold text-emerald-500'}>
                  [{it._t}]
                </span>{' '}
                <span className="font-semibold text-slate-900 dark:text-white">{it.title}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
