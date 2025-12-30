import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { DUMMY_BRANCHES } from '@/lib/automation/dummy-data';
import type { Branch } from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

interface BackendBranch {
  name: string;
  sha: string;
  is_default: boolean;
  protected: boolean;
}

function parseRepoFromUrl(url: string): { owner: string; repo: string } | null {
  const match = url.match(/github\.com\/([^/]+)\/([^/]+)/);
  if (match) {
    return { owner: match[1], repo: match[2].replace('.git', '') };
  }
  return null;
}

export function useBranches(tokenId: string | null, repoUrl: string | null) {
  const query = useQuery({
    queryKey: ['branches', tokenId, repoUrl],
    queryFn: async (): Promise<Branch[]> => {
      if (!tokenId || !repoUrl) {
        return [];
      }
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return DUMMY_BRANCHES;
      }
      const parsed = parseRepoFromUrl(repoUrl);
      if (!parsed) {
        return [];
      }
      const branches = await apiClient<BackendBranch[]>(
        `/api/repos/${parsed.owner}/${parsed.repo}/branches`,
        {
          headers: {
            'X-Token-Id': tokenId,
          },
        }
      );
      // Transform backend format to frontend format
      return branches.map((branch) => ({
        name: branch.name,
        commitSha: branch.sha,
        isDefault: branch.is_default,
        hasCachedAnalysis: false,
      }));
    },
    enabled: !!tokenId && !!repoUrl,
  });

  return {
    branches: query.data ?? [],
    isLoading: query.isLoading,
    error: query.error,
    refetch: query.refetch,
  };
}
