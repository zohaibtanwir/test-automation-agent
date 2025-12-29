import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { bffApiClient } from '@/lib/api';
import { DUMMY_REPO_ANALYSIS } from '@/lib/automation/dummy-data';
import type { RepoAnalysis } from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

export function useRepoAnalysis(
  tokenId: string | null,
  repoUrl: string | null,
  branch: string | null
) {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ['repo-analysis', tokenId, repoUrl, branch],
    queryFn: async (): Promise<{ analysis: RepoAnalysis }> => {
      if (!tokenId || !repoUrl || !branch) {
        throw new Error('Missing required parameters');
      }
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 800));
        return { analysis: DUMMY_REPO_ANALYSIS };
      }
      return bffApiClient('/api/automation/analyze', {
        method: 'POST',
        body: JSON.stringify({ tokenId, repoUrl, branch }),
      });
    },
    enabled: !!tokenId && !!repoUrl && !!branch,
    staleTime: 10 * 60 * 1000, // 10 minutes
  });

  const refreshMutation = useMutation({
    mutationFn: async (): Promise<{ analysis: RepoAnalysis }> => {
      if (!tokenId || !repoUrl || !branch) {
        throw new Error('Missing required parameters');
      }
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 1500));
        return { analysis: DUMMY_REPO_ANALYSIS };
      }
      return bffApiClient('/api/automation/analyze', {
        method: 'POST',
        body: JSON.stringify({ tokenId, repoUrl, branch, forceRefresh: true }),
      });
    },
    onSuccess: (data) => {
      queryClient.setQueryData(
        ['repo-analysis', tokenId, repoUrl, branch],
        data
      );
    },
  });

  return {
    analysis: query.data?.analysis ?? null,
    isLoading: query.isLoading,
    error: query.error,
    refresh: refreshMutation.mutate,
    isRefreshing: refreshMutation.isPending,
  };
}
