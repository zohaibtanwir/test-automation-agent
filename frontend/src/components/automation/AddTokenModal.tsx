'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { useGitHubTokens } from '@/hooks/automation/useGitHubTokens';
import { addTokenSchema } from '@/lib/automation/validation';
import type { AddTokenRequest } from '@/lib/automation/types';

interface AddTokenModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function AddTokenModal({ isOpen, onClose }: AddTokenModalProps) {
  const { addToken, isAddingToken } = useGitHubTokens();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<AddTokenRequest>({
    resolver: zodResolver(addTokenSchema),
  });

  const onSubmit = async (data: AddTokenRequest) => {
    setError(null);
    try {
      await addToken(data, {
        onSuccess: () => {
          reset();
          onClose();
        },
        onError: (err: Error) => {
          setError(err.message);
        },
      });
    } catch (err) {
      setError('Failed to add token');
    }
  };

  const handleClose = () => {
    reset();
    setError(null);
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={handleClose} title="Add GitHub Token">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <Input
          label="Token Name"
          placeholder="my-work-token"
          helperText="A friendly name to identify this token"
          error={errors.name?.message}
          {...register('name')}
        />

        <Input
          label="Personal Access Token"
          type="password"
          placeholder="ghp_xxxxxxxxxxxxxxxxxxxx"
          helperText="Paste your GitHub PAT (starts with ghp_)"
          error={errors.token?.message}
          {...register('token')}
        />

        <div className="bg-yellow-50 border border-yellow-200 rounded-md p-3">
          <p className="text-sm text-yellow-800">
            Required scope: <strong>repo</strong> (Full control of private
            repositories)
          </p>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-md p-3">
            <p className="text-sm text-red-600">{error}</p>
          </div>
        )}

        <div className="flex justify-end gap-3 pt-4 border-t">
          <Button type="button" variant="outline" onClick={handleClose}>
            Cancel
          </Button>
          <Button type="submit" isLoading={isAddingToken}>
            Validate & Save
          </Button>
        </div>
      </form>
    </Modal>
  );
}
