'use client';

import { Key, Trash2 } from 'lucide-react';
import { useGitHubTokens } from '@/hooks/automation/useGitHubTokens';
import { Button } from '@/components/ui/Button';
import { Skeleton } from '@/components/ui/Skeleton';

export function TokenManager() {
  const { tokens, isLoading, deleteToken } = useGitHubTokens();

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[1, 2].map((i) => (
          <div key={i} className="flex items-center gap-4 p-4 border rounded-lg">
            <Skeleton className="w-10 h-10 rounded-full" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-4 w-40" />
              <Skeleton className="h-3 w-64" />
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (tokens.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        <Key className="w-12 h-12 mx-auto mb-3 opacity-50" />
        <p>No tokens added yet</p>
        <p className="text-sm">Add a GitHub token to get started</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {tokens.map((token) => (
        <div
          key={token.id}
          className="flex items-center gap-4 p-4 border rounded-lg hover:bg-gray-50"
        >
          <div className="w-10 h-10 rounded-full bg-gray-100 flex items-center justify-center">
            <Key className="w-5 h-5 text-gray-600" />
          </div>
          <div className="flex-1">
            <p className="font-medium text-gray-900">{token.name}</p>
            <p className="text-sm text-gray-500">
              Scopes: {token.scopes.join(', ')} &bull;{' '}
              {token.lastUsedAt
                ? `Last used: ${new Date(token.lastUsedAt).toLocaleDateString()}`
                : 'Never used'}
            </p>
            <p className="text-xs text-gray-400">
              Created: {new Date(token.createdAt).toLocaleDateString()}
            </p>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              if (confirm('Are you sure you want to delete this token?')) {
                deleteToken(token.id);
              }
            }}
            className="text-red-600 hover:text-red-700 hover:bg-red-50"
          >
            <Trash2 className="w-4 h-4" />
          </Button>
        </div>
      ))}
    </div>
  );
}
