'use client';

import { Search } from 'lucide-react';
import { Select } from '@/components/ui/Select';
import type { HistoryFilters as HistoryFiltersType } from '@/lib/automation/types';

interface HistoryFiltersProps {
  filters: HistoryFiltersType;
  onFiltersChange: (filters: HistoryFiltersType) => void;
}

const dateRangeOptions = [
  { value: 'last_7_days', label: 'Last 7 Days' },
  { value: 'last_30_days', label: 'Last 30 Days' },
  { value: 'last_90_days', label: 'Last 90 Days' },
  { value: 'all', label: 'All Time' },
];

const repoOptions = [
  { value: '', label: 'All Repositories' },
  // Dynamic options would be added here
];

export function HistoryFilters({
  filters,
  onFiltersChange,
}: HistoryFiltersProps) {
  return (
    <div className="flex flex-wrap items-center gap-4 p-4 bg-gray-50 rounded-lg">
      {/* Search */}
      <div className="relative flex-1 min-w-[200px]">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        <input
          type="text"
          value={filters.search}
          onChange={(e) =>
            onFiltersChange({ ...filters, search: e.target.value })
          }
          placeholder="Search..."
          className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
        />
      </div>

      {/* Repository filter */}
      <div className="w-48">
        <Select
          value={filters.repository || ''}
          onChange={(e) =>
            onFiltersChange({
              ...filters,
              repository: e.target.value || null,
            })
          }
          options={repoOptions}
        />
      </div>

      {/* Date range filter */}
      <div className="w-40">
        <Select
          value={filters.dateRange}
          onChange={(e) =>
            onFiltersChange({
              ...filters,
              dateRange: e.target.value as HistoryFiltersType['dateRange'],
            })
          }
          options={dateRangeOptions}
        />
      </div>
    </div>
  );
}
