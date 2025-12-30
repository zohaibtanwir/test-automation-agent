import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { apiClient } from '@/lib/api';
import { DUMMY_GENERATION_RESULT } from '@/lib/automation/dummy-data';
import type {
  GenerateAutomationRequest,
  GenerationResult,
} from '@/lib/automation/types';

const USE_DUMMY_DATA = process.env.NEXT_PUBLIC_USE_DUMMY_DATA === 'true';

interface GenerationStatus {
  progress: number;
  currentStep: string;
  steps: {
    name: string;
    status: 'pending' | 'running' | 'completed' | 'error';
  }[];
}

interface BackendGenerationResponse {
  request_id: string;
  success: boolean;
  files: Array<{
    path: string;
    content: string;
    file_type: string;
    change_type: string;
    description: string;
  }>;
  page_objects_created: number;
  page_objects_modified: number;
  test_specs_created: number;
  test_specs_modified: number;
  fixtures_created: number;
  tokens_used: number;
  generation_time_ms: number;
  error?: string;
}

export function useGenerateAutomation(tokenId: string | null) {
  const [progress, setProgress] = useState<GenerationStatus | null>(null);

  const mutation = useMutation({
    mutationFn: async (
      request: GenerateAutomationRequest
    ): Promise<GenerationResult> => {
      if (USE_DUMMY_DATA) {
        // Simulate progress
        const steps = [
          'Analyzing repository structure',
          'Processing screenshots',
          'Generating test data fixtures',
          'Generating page objects',
          'Generating test specs',
          'Validating code',
        ];

        for (let i = 0; i < steps.length; i++) {
          setProgress({
            progress: ((i + 1) / steps.length) * 100,
            currentStep: steps[i],
            steps: steps.map((name, idx) => ({
              name,
              status:
                idx < i ? 'completed' : idx === i ? 'running' : 'pending',
            })),
          });
          await new Promise((resolve) => setTimeout(resolve, 1000));
        }

        await new Promise((resolve) => setTimeout(resolve, 500));
        return DUMMY_GENERATION_RESULT;
      }

      if (!tokenId) {
        throw new Error('Token ID is required');
      }

      // Note: Screenshots are not currently supported by the backend API
      const response = await apiClient<BackendGenerationResponse>('/api/generate', {
        method: 'POST',
        headers: {
          'X-Token-Id': tokenId,
        },
        body: JSON.stringify({
          repository_url: request.repoUrl,
          branch: request.baseBranch,
          test_cases: [{
            id: 'tc-1',
            title: 'Generated Test',
            content: request.testCases,
            format: request.testCaseFormat || 'traditional',
            tags: [],
          }],
        }),
      });

      if (!response.success) {
        throw new Error(response.error || 'Generation failed');
      }

      // Transform backend response to frontend format
      return {
        success: true,
        files: response.files.map((f) => ({
          path: f.path,
          content: f.content,
          fileType: f.file_type as 'page_object' | 'test_spec' | 'fixture' | 'config',
          changeType: f.change_type as 'new' | 'modified',
          description: f.description,
        })),
        pageObjectsCreated: response.page_objects_created,
        pageObjectsModified: response.page_objects_modified,
        testSpecsCreated: response.test_specs_created,
        testSpecsModified: response.test_specs_modified,
        fixturesCreated: response.fixtures_created,
        tokensUsed: response.tokens_used,
        generationTimeMs: response.generation_time_ms,
      };
    },
    onSettled: () => {
      setProgress(null);
    },
  });

  return {
    generate: mutation.mutate,
    generateAsync: mutation.mutateAsync,
    result: mutation.data,
    isGenerating: mutation.isPending,
    error: mutation.error,
    progress,
    reset: mutation.reset,
  };
}
