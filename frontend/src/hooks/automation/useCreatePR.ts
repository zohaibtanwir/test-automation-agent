import { useMutation } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import type { CreatePRRequest, PullRequestInfo } from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

interface BackendPRResponse {
  success: boolean;
  pr_number?: number;
  pr_url?: string;
  branch_name: string;
  files_committed: number;
  error?: string;
}

export function useCreatePR(tokenId: string | null) {
  const mutation = useMutation({
    mutationFn: async (request: CreatePRRequest): Promise<PullRequestInfo> => {
      if (USE_DUMMY_DATA) {
        await new Promise((resolve) => setTimeout(resolve, 2000));
        return {
          created: true,
          url: 'https://github.com/acme/e2e-tests/pull/142',
          number: 142,
          branch: 'test/apply-coupon',
          baseBranch: 'develop',
        };
      }

      if (!tokenId) {
        throw new Error('Token ID is required');
      }

      const response = await apiClient<BackendPRResponse>('/api/pr', {
        method: 'POST',
        headers: {
          'X-Token-Id': tokenId,
        },
        body: JSON.stringify({
          repository_url: request.repoUrl,
          base_branch: request.baseBranch,
          branch_name: request.branch,
          title: request.title,
          description: request.description,
          files: request.files.map((f) => ({
            path: f.path,
            content: f.content,
            change_type: f.changeType || 'added',
          })),
          draft: request.draft || false,
        }),
      });

      if (!response.success) {
        throw new Error(response.error || 'Failed to create PR');
      }

      return {
        created: true,
        url: response.pr_url || '',
        number: response.pr_number || 0,
        branch: response.branch_name,
        baseBranch: request.baseBranch,
      };
    },
  });

  return {
    createPR: mutation.mutate,
    createPRAsync: mutation.mutateAsync,
    prInfo: mutation.data,
    isCreatingPR: mutation.isPending,
    error: mutation.error,
    reset: mutation.reset,
  };
}
