import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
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

export function useGenerateAutomation() {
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

      // Real API call
      const formData = new FormData();
      formData.append(
        'data',
        JSON.stringify({
          testCases: request.testCases,
          testCaseFormat: request.testCaseFormat,
          testCaseSourceId: request.testCaseSourceId,
          tokenId: request.tokenId,
          repoUrl: request.repoUrl,
          baseBranch: request.baseBranch,
          featureBranch: request.featureBranch,
          createNewBranch: request.createNewBranch,
          useTestDataAgent: request.useTestDataAgent,
        })
      );

      request.screenshots.forEach((file, i) => {
        formData.append(`screenshot_${i}`, file);
      });

      const response = await fetch('/api/automation/generate', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Generation failed');
      }

      return response.json();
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
