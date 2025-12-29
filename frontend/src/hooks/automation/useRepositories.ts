import { useQuery } from '@tanstack/react-query';
import { bffApiClient } from '@/lib/api';
import { DUMMY_REPOSITORIES } from '@/lib/automation/dummy-data';
import type { Repository } from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

export function useRepositories(tokenId: string | null) {
  const query = useQuery({
    queryKey: ['repositories', tokenId],
    queryFn: async (): Promise<{ repositories: Repository[] }> => {
      if (!tokenId) {
        return { repositories: [] };
      }
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return { repositories: DUMMY_REPOSITORIES };
      }
      return bffApiClient(`/api/github/repos?tokenId=${tokenId}`);
    },
    enabled: !!tokenId,
  });

  return {
    repositories: query.data?.repositories ?? [],
    isLoading: query.isLoading,
    error: query.error,
    refetch: query.refetch,
  };
}
