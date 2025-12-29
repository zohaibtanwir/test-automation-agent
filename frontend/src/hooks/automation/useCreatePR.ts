import { useMutation } from '@tanstack/react-query';
import { bffApiClient } from '@/lib/api';
import type { CreatePRRequest, PullRequestInfo } from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

export function useCreatePR() {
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

      return bffApiClient('/api/automation/pr', {
        method: 'POST',
        body: JSON.stringify(request),
      });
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
