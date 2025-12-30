'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Button } from '@/components/ui/Button';
import { TokenSelector } from '@/components/automation/TokenSelector';
import { AddTokenModal } from '@/components/automation/AddTokenModal';
import { scaffoldSchema } from '@/lib/automation/validation';
import { apiClient } from '@/lib/api';
import type { ScaffoldRequest, ScaffoldResult } from '@/lib/automation/types';

const packageManagerOptions = [
  { value: 'npm', label: 'npm' },
  { value: 'yarn', label: 'yarn' },
  { value: 'pnpm', label: 'pnpm' },
];

export function ScaffoldForm() {
  const [tokenId, setTokenId] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isAddTokenModalOpen, setIsAddTokenModalOpen] = useState(false);
  const [result, setResult] = useState<ScaffoldResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ScaffoldRequest>({
    resolver: zodResolver(scaffoldSchema),
    defaultValues: {
      packageManager: 'npm',
      includeCI: true,
      includeSampleTests: true,
      includeDocker: false,
    },
  });

  const onSubmit = async (data: ScaffoldRequest) => {
    if (!tokenId) {
      setError('Please select a GitHub token');
      return;
    }

    setIsSubmitting(true);
    setError(null);
    setResult(null);

    try {
      const response = await apiClient<ScaffoldResult>('/api/scaffold', {
        method: 'POST',
        headers: {
          'X-Token-Id': tokenId,
        },
        body: JSON.stringify({
          project_name: data.projectName,
          base_url: data.baseUrl,
          package_manager: data.packageManager,
          repository_url: data.repoUrl,
          branch_name: 'main',
          include_ci: data.includeCI,
          include_sample_tests: data.includeSampleTests,
          include_docker: data.includeDocker,
        }),
      });

      if (response.success) {
        setResult(response);
      } else {
        setError(response.error || 'Scaffold failed');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to scaffold project');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      {/* Project Configuration */}
      <Card className="p-6">
        <h2 className="text-lg font-semibold mb-4">Project Configuration</h2>
        <div className="space-y-4">
          <Input
            label="Project Name"
            placeholder="my-e2e-tests"
            error={errors.projectName?.message}
            {...register('projectName')}
          />
          <Input
            label="Base URL"
            placeholder="https://staging.example.com"
            error={errors.baseUrl?.message}
            {...register('baseUrl')}
          />
          <Select
            label="Package Manager"
            options={packageManagerOptions}
            error={errors.packageManager?.message}
            {...register('packageManager')}
          />

          <div className="space-y-3 pt-4">
            <p className="text-sm font-medium text-gray-700">Include:</p>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                className="rounded border-gray-300 text-red-600 focus:ring-red-500"
                {...register('includeCI')}
              />
              <span className="text-sm text-gray-700">
                GitHub Actions CI workflow
              </span>
            </label>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                className="rounded border-gray-300 text-red-600 focus:ring-red-500"
                {...register('includeSampleTests')}
              />
              <span className="text-sm text-gray-700">
                Sample page objects and tests
              </span>
            </label>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                className="rounded border-gray-300 text-red-600 focus:ring-red-500"
                {...register('includeDocker')}
              />
              <span className="text-sm text-gray-700">Docker support</span>
            </label>
          </div>
        </div>
      </Card>

      {/* Target Repository */}
      <Card className="p-6">
        <h2 className="text-lg font-semibold mb-4">Target Repository</h2>
        <div className="space-y-4">
          <TokenSelector
            value={tokenId}
            onChange={setTokenId}
            onAddNew={() => setIsAddTokenModalOpen(true)}
          />
          <Input
            label="Repository URL"
            placeholder="https://github.com/org/repo"
            helperText="Repository must be empty or newly created"
            error={errors.repoUrl?.message}
            {...register('repoUrl')}
          />
        </div>
      </Card>

      {/* Error Display */}
      {error && (
        <Card className="p-4 bg-red-50 border-red-200">
          <p className="text-red-600">{error}</p>
        </Card>
      )}

      {/* Success Display */}
      {result && result.success && (
        <Card className="p-6 bg-green-50 border-green-200">
          <h3 className="text-lg font-semibold text-green-800 mb-2">
            Project Created Successfully!
          </h3>
          <div className="space-y-2 text-green-700">
            <p><strong>Files created:</strong> {result.files_created}</p>
            <p><strong>Branch:</strong> {result.branch_name}</p>
            <p>
              <a
                href={result.repository_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-green-600 underline hover:text-green-800"
              >
                View Repository
              </a>
            </p>
          </div>
        </Card>
      )}

      {/* Submit */}
      <div className="flex justify-center">
        <Button type="submit" isLoading={isSubmitting} className="px-8 py-3" disabled={!tokenId}>
          Create Project
        </Button>
      </div>

      {/* Add Token Modal */}
      <AddTokenModal
        isOpen={isAddTokenModalOpen}
        onClose={() => setIsAddTokenModalOpen(false)}
      />
    </form>
  );
}
