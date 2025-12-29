'use client';

import { useState } from 'react';
import { Plus, ExternalLink } from 'lucide-react';
import { TokenManager } from '@/components/automation/TokenManager';
import { AddTokenModal } from '@/components/automation/AddTokenModal';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

export default function GitHubTokensPage() {
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">GitHub Tokens</h1>
        <p className="text-gray-600 mt-1">
          Manage your GitHub Personal Access Tokens for test automation.
          Tokens are encrypted and stored securely.
        </p>
      </div>

      {/* Token Manager */}
      <Card className="p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold">Your Tokens</h2>
          <Button onClick={() => setIsAddModalOpen(true)}>
            <Plus className="w-4 h-4 mr-2" />
            Add Token
          </Button>
        </div>
        <TokenManager />
      </Card>

      {/* Help Section */}
      <Card className="p-6 bg-blue-50 border-blue-200">
        <h3 className="text-lg font-semibold text-blue-900 mb-3">
          How to create a GitHub Personal Access Token
        </h3>
        <ol className="list-decimal list-inside space-y-2 text-blue-800">
          <li>Go to GitHub → Settings → Developer Settings</li>
          <li>Click Personal Access Tokens → Tokens (classic)</li>
          <li>Generate new token with &apos;repo&apos; scope</li>
          <li>Copy the token and add it here</li>
        </ol>
        <a
          href="https://github.com/settings/tokens"
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center mt-4 text-blue-600 hover:text-blue-800"
        >
          Open GitHub Token Settings
          <ExternalLink className="w-4 h-4 ml-1" />
        </a>
      </Card>

      {/* Add Token Modal */}
      <AddTokenModal
        isOpen={isAddModalOpen}
        onClose={() => setIsAddModalOpen(false)}
      />
    </div>
  );
}
