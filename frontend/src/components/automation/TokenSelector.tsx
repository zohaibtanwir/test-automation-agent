'use client';

import { Plus } from 'lucide-react';
import { Select } from '@/components/ui/Select';
import { useGitHubTokens } from '@/hooks/automation/useGitHubTokens';

interface TokenSelectorProps {
  value: string | null;
  onChange: (tokenId: string) => void;
  onAddNew: () => void;
  error?: string;
}

export function TokenSelector({
  value,
  onChange,
  onAddNew,
  error,
}: TokenSelectorProps) {
  const { tokens, isLoading } = useGitHubTokens();

  const options = tokens.map((token) => ({
    value: String(token.id),
    label: token.name,
  }));

  return (
    <div>
      <div className="flex items-end gap-2">
        <div className="flex-1">
          <Select
            label="GitHub Token"
            value={value || ''}
            onChange={(e) => onChange(e.target.value)}
            options={options}
            placeholder={isLoading ? 'Loading...' : 'Select a token'}
            error={error}
            disabled={isLoading}
          />
        </div>
        <button
          type="button"
          onClick={onAddNew}
          className="flex items-center gap-1 px-3 py-2 text-sm text-red-600 hover:text-red-700"
        >
          <Plus className="w-4 h-4" />
          Add new token
        </button>
      </div>
    </div>
  );
}
