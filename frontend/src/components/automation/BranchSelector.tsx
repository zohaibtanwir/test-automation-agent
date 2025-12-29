'use client';

import { useState } from 'react';
import { Plus, Check } from 'lucide-react';
import { Select } from '@/components/ui/Select';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { useBranches } from '@/hooks/automation/useBranches';

interface BranchSelectorProps {
  tokenId: string;
  repoUrl: string;
  value: string | null;
  onChange: (branch: string) => void;
  onCreateNew: (branchName: string, baseBranch: string) => void;
  error?: string;
}

export function BranchSelector({
  tokenId,
  repoUrl,
  value,
  onChange,
  onCreateNew,
  error,
}: BranchSelectorProps) {
  const { branches, isLoading } = useBranches(tokenId, repoUrl);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [newBranchName, setNewBranchName] = useState('');

  const options = branches.map((branch) => ({
    value: branch.name,
    label: `${branch.name}${branch.isDefault ? ' (default)' : ''}`,
  }));

  const selectedBranch = branches.find((b) => b.name === value);

  const handleCreateBranch = () => {
    if (newBranchName && value) {
      onCreateNew(newBranchName, value);
      setIsModalOpen(false);
      setNewBranchName('');
    }
  };

  return (
    <div>
      <div className="flex items-end gap-2">
        <div className="flex-1">
          <Select
            label="Base Branch"
            value={value || ''}
            onChange={(e) => onChange(e.target.value)}
            options={options}
            placeholder={isLoading ? 'Loading branches...' : 'Select a branch'}
            error={error}
            disabled={isLoading}
          />
        </div>
        <button
          type="button"
          onClick={() => setIsModalOpen(true)}
          className="flex items-center gap-1 px-3 py-2 text-sm text-red-600 hover:text-red-700"
        >
          <Plus className="w-4 h-4" />
          Create new
        </button>
      </div>

      {selectedBranch?.hasCachedAnalysis && (
        <div className="mt-2 flex items-center gap-2 text-sm text-green-600">
          <Check className="w-4 h-4" />
          <span>Analysis cached</span>
        </div>
      )}

      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Create New Branch"
      >
        <div className="space-y-4">
          <Input
            label="Branch Name"
            value={newBranchName}
            onChange={(e) => setNewBranchName(e.target.value)}
            placeholder="feature/my-feature"
          />
          <p className="text-sm text-gray-500">
            Will be created from: <strong>{value || 'main'}</strong>
          </p>
          <div className="flex justify-end gap-3 pt-4 border-t">
            <Button variant="outline" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreateBranch} disabled={!newBranchName}>
              Create Branch
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
