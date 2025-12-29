'use client';

import { Check, RefreshCw } from 'lucide-react';
import { Select } from '@/components/ui/Select';
import { useRepositories } from '@/hooks/automation/useRepositories';
import { clsx } from 'clsx';

interface RepoSelectorProps {
  tokenId: string;
  value: string | null;
  onChange: (repoUrl: string) => void;
  onCreateNew: () => void;
  error?: string;
}

export function RepoSelector({
  tokenId,
  value,
  onChange,
  onCreateNew,
  error,
}: RepoSelectorProps) {
  const { repositories, isLoading, refetch } = useRepositories(tokenId);

  const options = repositories.map((repo) => ({
    value: repo.url,
    label: repo.fullName,
  }));

  const selectedRepo = repositories.find((r) => r.url === value);

  return (
    <div>
      <div className="flex items-end gap-2">
        <div className="flex-1">
          <Select
            label="Repository"
            value={value || ''}
            onChange={(e) => onChange(e.target.value)}
            options={options}
            placeholder={isLoading ? 'Loading repositories...' : 'Select a repository'}
            error={error}
            disabled={isLoading}
          />
        </div>
        <button
          type="button"
          onClick={() => refetch()}
          className="p-2 text-gray-500 hover:text-gray-700"
          title="Refresh repositories"
        >
          <RefreshCw className={clsx('w-4 h-4', isLoading && 'animate-spin')} />
        </button>
      </div>

      {selectedRepo && (
        <div className="mt-2 flex items-center gap-2 text-sm text-gray-600">
          {selectedRepo.hasCachedAnalysis && (
            <>
              <Check className="w-4 h-4 text-green-600" />
              <span className="text-green-600">Cached</span>
              <span>&bull;</span>
            </>
          )}
          <span>Playwright</span>
          <span>&bull;</span>
          <span>TypeScript</span>
        </div>
      )}

      <button
        type="button"
        onClick={onCreateNew}
        className="mt-2 text-sm text-red-600 hover:text-red-700"
      >
        Create new project
      </button>
    </div>
  );
}
