'use client';

import { useState } from 'react';
import { HistoryList } from '@/components/automation/HistoryList';
import { HistoryFilters } from '@/components/automation/HistoryFilters';
import { Card } from '@/components/ui/Card';
import type { HistoryFilters as HistoryFiltersType } from '@/lib/automation/types';

export default function HistoryPage() {
  const [filters, setFilters] = useState<HistoryFiltersType>({
    search: '',
    repository: null,
    dateRange: 'last_30_days',
  });

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Automation History</h1>
        <p className="text-gray-600 mt-1">
          View your past automation generations
        </p>
      </div>

      {/* Filters */}
      <HistoryFilters filters={filters} onFiltersChange={setFilters} />

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card className="p-4 text-center">
          <div className="text-3xl font-bold text-gray-900">0</div>
          <div className="text-sm text-gray-600">Scripts Generated</div>
        </Card>
        <Card className="p-4 text-center">
          <div className="text-3xl font-bold text-gray-900">0</div>
          <div className="text-sm text-gray-600">Tests Generated</div>
        </Card>
        <Card className="p-4 text-center">
          <div className="text-3xl font-bold text-gray-900">0%</div>
          <div className="text-sm text-gray-600">PR Rate</div>
        </Card>
        <Card className="p-4 text-center">
          <div className="text-3xl font-bold text-gray-900">0</div>
          <div className="text-sm text-gray-600">Tokens Used</div>
        </Card>
      </div>

      {/* History List */}
      <HistoryList filters={filters} />
    </div>
  );
}
