import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { bffApiClient } from '@/lib/api';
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
    queryFn: async (): Promise<{ tokens: GitHubToken[] }> => {
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return { tokens: DUMMY_TOKENS };
      }
      return bffApiClient('/api/github/tokens');
    },
  });

  const addTokenMutation = useMutation({
    mutationFn: async (data: AddTokenRequest): Promise<AddTokenResponse> => {
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 1000));
        return {
          success: true,
          tokenId: `token-${Date.now()}`,
          scopes: ['repo'],
        };
      }
      return bffApiClient('/api/github/tokens', {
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
      return bffApiClient(`/api/github/tokens/${tokenId}`, {
        method: 'DELETE',
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['github-tokens'] });
    },
  });

  return {
    tokens: tokensQuery.data?.tokens ?? [],
    isLoading: tokensQuery.isLoading,
    error: tokensQuery.error,
    addToken: addTokenMutation.mutateAsync,
    isAddingToken: addTokenMutation.isPending,
    deleteToken: deleteTokenMutation.mutate,
    isDeletingToken: deleteTokenMutation.isPending,
  };
}
