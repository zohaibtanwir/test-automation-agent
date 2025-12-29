'use client';

import { useState } from 'react';
import { Wand2 } from 'lucide-react';
import { TokenSelector } from '@/components/automation/TokenSelector';
import { AddTokenModal } from '@/components/automation/AddTokenModal';
import { RepoSelector } from '@/components/automation/RepoSelector';
import { BranchSelector } from '@/components/automation/BranchSelector';
import { TestCaseInput } from '@/components/automation/TestCaseInput';
import { ScreenshotUploader } from '@/components/automation/ScreenshotUploader';
import { PageObjectsPreview } from '@/components/automation/PageObjectsPreview';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { useAutomationStore } from '@/stores/automationStore';

export default function AutomationPage() {
  const {
    tokenId,
    repoUrl,
    baseBranch,
    featureBranch,
    testCases,
    screenshots,
    setTokenId,
    setRepoUrl,
    setBaseBranch,
    setFeatureBranch,
    setTestCases,
    addScreenshot,
    removeScreenshot,
  } = useAutomationStore();

  const [isGenerating, setIsGenerating] = useState(false);
  const [isAddTokenModalOpen, setIsAddTokenModalOpen] = useState(false);

  const handleGenerate = async () => {
    setIsGenerating(true);
    try {
      // TODO: Implement generation logic
      console.log('Generating automation scripts...');
    } finally {
      setIsGenerating(false);
    }
  };

  const canGenerate =
    tokenId && repoUrl && baseBranch && featureBranch && testCases.length > 20;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Generate Test Automation</h1>
        <p className="text-gray-600 mt-1">
          Transform test cases into executable Playwright scripts
        </p>
      </div>

      {/* Test Cases Section */}
      <Card className="p-6">
        <h2 className="text-lg font-semibold mb-4">Test Cases</h2>
        <TestCaseInput
          value={testCases}
          onChange={setTestCases}
          format="gherkin"
          onFormatChange={() => {}}
        />
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Repository Configuration */}
        <Card className="p-6">
          <h2 className="text-lg font-semibold mb-4">Target Repository</h2>
          <div className="space-y-4">
            <TokenSelector
              value={tokenId}
              onChange={setTokenId}
              onAddNew={() => setIsAddTokenModalOpen(true)}
            />
            {tokenId && (
              <RepoSelector
                tokenId={tokenId}
                value={repoUrl}
                onChange={setRepoUrl}
                onCreateNew={() => {}}
              />
            )}
            {tokenId && repoUrl && (
              <BranchSelector
                tokenId={tokenId}
                repoUrl={repoUrl}
                value={baseBranch}
                onChange={setBaseBranch}
                onCreateNew={() => {}}
              />
            )}
            {baseBranch && (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  New Branch Name
                </label>
                <input
                  type="text"
                  value={featureBranch}
                  onChange={(e) => setFeatureBranch(e.target.value)}
                  placeholder="test/feature-name"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                />
              </div>
            )}
          </div>
        </Card>

        {/* Screenshots Section */}
        <Card className="p-6">
          <h2 className="text-lg font-semibold mb-4">Screenshots (Optional)</h2>
          <ScreenshotUploader
            screenshots={screenshots}
            onChange={(files) => {
              // Clear and add new files
              files.forEach((file) => addScreenshot(file));
            }}
          />
        </Card>
      </div>

      {/* Page Objects Preview */}
      {repoUrl && (
        <Card className="p-6">
          <h2 className="text-lg font-semibold mb-4">Detected Page Objects</h2>
          <PageObjectsPreview
            pageObjects={[]}
            isLoading={false}
          />
        </Card>
      )}

      {/* Generate Button */}
      <div className="flex justify-center">
        <Button
          onClick={handleGenerate}
          disabled={!canGenerate || isGenerating}
          className="px-8 py-3 text-lg"
        >
          <Wand2 className="w-5 h-5 mr-2" />
          {isGenerating ? 'Generating...' : 'Generate Automation Scripts'}
        </Button>
      </div>

      {/* Add Token Modal */}
      <AddTokenModal
        isOpen={isAddTokenModalOpen}
        onClose={() => setIsAddTokenModalOpen(false)}
      />
    </div>
  );
}
