import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { DUMMY_REPOSITORIES } from '@/lib/automation/dummy-data';
import type { Repository } from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

interface BackendRepo {
  full_name: string;
  name: string;
  owner: string;
  default_branch: string;
  private: boolean;
  description: string | null;
  clone_url: string;
}

export function useRepositories(tokenId: string | null) {
  const query = useQuery({
    queryKey: ['repositories', tokenId],
    queryFn: async (): Promise<Repository[]> => {
      if (!tokenId) {
        return [];
      }
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return DUMMY_REPOSITORIES;
      }
      const repos = await apiClient<BackendRepo[]>('/api/repos', {
        headers: {
          'X-Token-Id': tokenId,
        },
      });
      // Transform backend format to frontend format
      return repos.map((repo) => ({
        url: `https://github.com/${repo.full_name}`,
        name: repo.name,
        fullName: repo.full_name,
        defaultBranch: repo.default_branch,
        hasCachedAnalysis: false,
      }));
    },
    enabled: !!tokenId,
  });

  return {
    repositories: query.data ?? [],
    isLoading: query.isLoading,
    error: query.error,
    refetch: query.refetch,
  };
}
