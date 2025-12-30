import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { DUMMY_TOKENS } from '@/lib/automation/dummy-data';
import type {
  GitHubToken,
  AddTokenRequest,
  AddTokenResponse,
} from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

export function useGitHubTokens() {
  const queryClient = useQueryClient();

  const tokensQuery = useQuery({
    queryKey: ['github-tokens'],
    queryFn: async (): Promise<GitHubToken[]> => {
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return DUMMY_TOKENS;
      }
      return apiClient('/api/tokens');
    },
  });

  const addTokenMutation = useMutation({
    mutationFn: async (data: AddTokenRequest): Promise<GitHubToken> => {
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 1000));
        const newToken: GitHubToken = {
          id: `token-${Date.now()}`,
          name: data.name,
          scopes: ['repo'],
          created_at: new Date().toISOString(),
          last_used_at: null,
        };
        return newToken;
      }
      return apiClient('/api/tokens', {
        method: 'POST',
        body: JSON.stringify(data),
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['github-tokens'] });
    },
  });

  const deleteTokenMutation = useMutation({
    mutationFn: async (tokenId: string): Promise<void> => {
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return;
      }
      return apiClient(`/api/tokens/${tokenId}`, {
        method: 'DELETE',
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['github-tokens'] });
    },
  });

  return {
    tokens: tokensQuery.data ?? [],
    isLoading: tokensQuery.isLoading,
    error: tokensQuery.error,
    addToken: addTokenMutation.mutateAsync,
    isAddingToken: addTokenMutation.isPending,
    deleteToken: deleteTokenMutation.mutate,
    isDeletingToken: deleteTokenMutation.isPending,
  };
}
