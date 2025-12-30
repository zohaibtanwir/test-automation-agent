import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { DUMMY_REPO_ANALYSIS } from '@/lib/automation/dummy-data';
import type { RepoAnalysis } from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

interface BackendAnalysisResponse {
  repo_url: string;
  branch: string;
  commit_sha: string;
  analyzed_at: string;
  framework: string;
  language: string;
  structure: {
    root_dir: string;
    pages_dir: string;
    tests_dir: string;
    fixtures_dir: string;
    utils_dir: string;
  };
  conventions: {
    selector_strategy: string;
    page_object_pattern: string;
    import_style: string;
    file_naming: string;
    test_naming: string;
  };
  page_objects: Array<{
    name: string;
    path: string;
    class_name: string;
    selectors: string[];
    methods: string[];
  }>;
  from_cache: boolean;
}

function transformAnalysis(data: BackendAnalysisResponse): RepoAnalysis {
  return {
    repoUrl: data.repo_url,
    branch: data.branch,
    commitSha: data.commit_sha,
    analyzedAt: data.analyzed_at,
    framework: data.framework,
    language: data.language,
    structure: {
      rootDir: data.structure.root_dir,
      pagesDir: data.structure.pages_dir,
      testsDir: data.structure.tests_dir,
      fixturesDir: data.structure.fixtures_dir,
      utilsDir: data.structure.utils_dir,
    },
    conventions: {
      selectorStrategy: data.conventions.selector_strategy,
      pageObjectPattern: data.conventions.page_object_pattern,
      importStyle: data.conventions.import_style,
      fileNaming: data.conventions.file_naming,
      testNaming: data.conventions.test_naming,
    },
    pageObjects: data.page_objects.map((po) => ({
      name: po.name,
      path: po.path,
      className: po.class_name,
      selectors: po.selectors,
      methods: po.methods,
    })),
    fromCache: data.from_cache,
  };
}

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
      const response = await apiClient<BackendAnalysisResponse>('/api/repos/analyze', {
        method: 'POST',
        headers: {
          'X-Token-Id': tokenId,
        },
        body: JSON.stringify({
          repository_url: repoUrl,
          branch: branch,
          force_refresh: false,
        }),
      });
      return { analysis: transformAnalysis(response) };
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
      const response = await apiClient<BackendAnalysisResponse>('/api/repos/analyze', {
        method: 'POST',
        headers: {
          'X-Token-Id': tokenId,
        },
        body: JSON.stringify({
          repository_url: repoUrl,
          branch: branch,
          force_refresh: true,
        }),
      });
      return { analysis: transformAnalysis(response) };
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
