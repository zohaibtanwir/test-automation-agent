import { useQuery } from '@tanstack/react-query';
import { bffApiClient } from '@/lib/api';
import { DUMMY_BRANCHES } from '@/lib/automation/dummy-data';
import type { Branch } from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

export function useBranches(tokenId: string | null, repoUrl: string | null) {
  const query = useQuery({
    queryKey: ['branches', tokenId, repoUrl],
    queryFn: async (): Promise<{ branches: Branch[] }> => {
      if (!tokenId || !repoUrl) {
        return { branches: [] };
      }
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return { branches: DUMMY_BRANCHES };
      }
      return bffApiClient(
        `/api/github/branches?tokenId=${tokenId}&repoUrl=${encodeURIComponent(repoUrl)}`
      );
    },
    enabled: !!tokenId && !!repoUrl,
  });

  return {
    branches: query.data?.branches ?? [],
    isLoading: query.isLoading,
    error: query.error,
    refetch: query.refetch,
  };
}
