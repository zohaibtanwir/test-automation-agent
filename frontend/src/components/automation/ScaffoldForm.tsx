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
import type { ScaffoldRequest } from '@/lib/automation/types';

const packageManagerOptions = [
  { value: 'npm', label: 'npm' },
  { value: 'yarn', label: 'yarn' },
  { value: 'pnpm', label: 'pnpm' },
];

export function ScaffoldForm() {
  const [tokenId, setTokenId] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isAddTokenModalOpen, setIsAddTokenModalOpen] = useState(false);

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
    setIsSubmitting(true);
    try {
      // TODO: Implement scaffold logic
      console.log('Scaffolding project:', data);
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

      {/* Submit */}
      <div className="flex justify-center">
        <Button type="submit" isLoading={isSubmitting} className="px-8 py-3">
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
