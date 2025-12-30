import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { DUMMY_HISTORY } from '@/lib/automation/dummy-data';
import type { HistoryEntry, HistoryFilters } from '@/lib/automation/types';

// Note: Backend history endpoint not implemented yet - always using dummy data
const PAGE_SIZE = 10;

export function useAutomationHistory(filters: HistoryFilters) {
  const [page, setPage] = useState(0);

  const query = useQuery({
    queryKey: ['automation-history', filters, page],
    queryFn: async (): Promise<{
      entries: HistoryEntry[];
      total: number;
    }> => {
      // Backend history endpoint not implemented - using dummy data
      await new Promise((resolve) => setTimeout(resolve, 500));

      let filtered = [...DUMMY_HISTORY];

      // Apply filters
      if (filters.search) {
        const search = filters.search.toLowerCase();
        filtered = filtered.filter(
          (e) =>
            e.title.toLowerCase().includes(search) ||
            e.repoName.toLowerCase().includes(search)
        );
      }

      if (filters.repository) {
        filtered = filtered.filter(
          (e) => e.repoUrl === filters.repository
        );
      }

      // Apply date range filter
      const now = new Date();
      let cutoff: Date | null = null;
      switch (filters.dateRange) {
        case 'last_7_days':
          cutoff = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
          break;
        case 'last_30_days':
          cutoff = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
          break;
        case 'last_90_days':
          cutoff = new Date(now.getTime() - 90 * 24 * 60 * 60 * 1000);
          break;
      }

      if (cutoff) {
        filtered = filtered.filter(
          (e) => new Date(e.createdAt) >= cutoff!
        );
      }

      return {
        entries: filtered.slice(
          page * PAGE_SIZE,
          (page + 1) * PAGE_SIZE
        ),
        total: filtered.length,
      };
    },
  });

  return {
    entries: query.data?.entries ?? [],
    total: query.data?.total ?? 0,
    isLoading: query.isLoading,
    error: query.error,
    hasMore:
      (query.data?.total ?? 0) > (page + 1) * PAGE_SIZE,
    loadMore: () => setPage((p) => p + 1),
    page,
    setPage,
  };
}
