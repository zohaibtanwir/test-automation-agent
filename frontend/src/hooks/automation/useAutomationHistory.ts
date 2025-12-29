import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { bffApiClient } from '@/lib/api';
import { DUMMY_HISTORY } from '@/lib/automation/dummy-data';
import type { HistoryEntry, HistoryFilters } from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';
const PAGE_SIZE = 10;

export function useAutomationHistory(filters: HistoryFilters) {
  const [page, setPage] = useState(0);

  const query = useQuery({
    queryKey: ['automation-history', filters, page],
    queryFn: async (): Promise<{
      entries: HistoryEntry[];
      total: number;
    }> => {
      if (USE_DUMMY_DATA) {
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
      }

      const params = new URLSearchParams({
        limit: PAGE_SIZE.toString(),
        offset: (page * PAGE_SIZE).toString(),
        ...(filters.search && { search: filters.search }),
        ...(filters.repository && { repository: filters.repository }),
        ...(filters.dateRange && { dateRange: filters.dateRange }),
      });

      return bffApiClient(`/api/automation/history?${params}`);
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
