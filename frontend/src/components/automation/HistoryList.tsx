'use client';

import { Clock, GitBranch, FileCode, ExternalLink, Download } from 'lucide-react';
import { useAutomationHistory } from '@/hooks/automation/useAutomationHistory';
import { Skeleton } from '@/components/ui/Skeleton';
import { Card } from '@/components/ui/Card';
import type { HistoryFilters } from '@/lib/automation/types';

interface HistoryListProps {
  filters: HistoryFilters;
}

export function HistoryList({ filters }: HistoryListProps) {
  const { entries, isLoading, hasMore, loadMore } = useAutomationHistory(filters);

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[1, 2, 3].map((i) => (
          <Card key={i} className="p-4">
            <div className="flex items-center gap-4">
              <Skeleton className="w-16 h-16 rounded" />
              <div className="flex-1 space-y-2">
                <Skeleton className="h-5 w-64" />
                <Skeleton className="h-4 w-48" />
                <Skeleton className="h-3 w-32" />
              </div>
            </div>
          </Card>
        ))}
      </div>
    );
  }

  if (entries.length === 0) {
    return (
      <div className="text-center py-12 text-gray-500">
        <Clock className="w-12 h-12 mx-auto mb-3 opacity-50" />
        <p className="font-medium">No history yet</p>
        <p className="text-sm mt-1">
          Generate some automation scripts to see your history here
        </p>
      </div>
    );
  }

  // Group entries by date
  const groupedEntries = entries.reduce(
    (groups, entry) => {
      const date = new Date(entry.createdAt).toLocaleDateString('en-US', {
        month: 'long',
        day: 'numeric',
        year: 'numeric',
      });
      if (!groups[date]) {
        groups[date] = [];
      }
      groups[date].push(entry);
      return groups;
    },
    {} as Record<string, typeof entries>
  );

  return (
    <div className="space-y-6">
      {Object.entries(groupedEntries).map(([date, dateEntries]) => (
        <div key={date}>
          <h3 className="text-sm font-medium text-gray-500 mb-3">{date}</h3>
          <div className="space-y-3">
            {dateEntries.map((entry) => (
              <Card key={entry.id} className="p-4 hover:shadow-md transition-shadow">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-sm text-gray-500">
                        {new Date(entry.createdAt).toLocaleTimeString('en-US', {
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </span>
                      <span className="font-medium text-gray-900">
                        {entry.title}
                      </span>
                    </div>
                    <div className="flex items-center gap-2 mt-1 text-sm text-gray-500">
                      <span>{entry.repoName}</span>
                      <span>&rarr;</span>
                      <GitBranch className="w-3 h-3" />
                      <span>{entry.branch}</span>
                    </div>
                    <div className="flex items-center gap-4 mt-2 text-xs text-gray-500">
                      <span className="flex items-center gap-1">
                        <FileCode className="w-3 h-3" />
                        {entry.testCount} tests
                      </span>
                      <span className="flex items-center gap-1">
                        {entry.fileCount} files
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded ${
                          entry.status === 'pr_created'
                            ? 'bg-green-100 text-green-700'
                            : entry.status === 'zip_downloaded'
                              ? 'bg-yellow-100 text-yellow-700'
                              : 'bg-red-100 text-red-700'
                        }`}
                      >
                        {entry.status === 'pr_created'
                          ? `PR #${entry.prNumber}`
                          : entry.status === 'zip_downloaded'
                            ? 'ZIP'
                            : 'Failed'}
                      </span>
                    </div>
                  </div>
                  <div>
                    {entry.prUrl ? (
                      <a
                        href={entry.prUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-1 text-sm text-red-600 hover:text-red-700"
                      >
                        View PR
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    ) : (
                      <button className="flex items-center gap-1 text-sm text-gray-600 hover:text-gray-700">
                        <Download className="w-3 h-3" />
                        Download
                      </button>
                    )}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </div>
      ))}

      {hasMore && (
        <div className="text-center pt-4">
          <button
            onClick={loadMore}
            className="text-red-600 hover:text-red-700 text-sm font-medium"
          >
            Load more
          </button>
        </div>
      )}
    </div>
  );
}
