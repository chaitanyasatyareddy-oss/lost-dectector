import React from 'react';
import { Search, Sparkles } from 'lucide-react';

export const Logo: React.FC<{ compact?: boolean }> = ({ compact = false }) => {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 via-indigo-600 to-purple-600 text-white shadow-lg shadow-blue-600/25">
        <Search className="h-4 w-4 stroke-[2.4]" />
        <Sparkles className="absolute -right-1 -top-1 h-3.5 w-3.5 text-purple-300" />
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className="text-sm font-bold tracking-tight text-slate-900 dark:text-white">
            Lost &amp; Found <span className="text-blue-600 dark:text-blue-400">Detective</span>
          </div>
          <div className="text-[10px] font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Multi-Agent AI Recovery
          </div>
        </div>
      )}
    </div>
  );
};
