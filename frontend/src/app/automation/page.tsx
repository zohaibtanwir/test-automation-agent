'use client';

import { useState } from 'react';
import { Wand2, FileCode, GitPullRequest, AlertCircle, CheckCircle } from 'lucide-react';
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
import { apiClient } from '@/lib/api';

interface GeneratedFile {
  path: string;
  content: string;
  file_type: string;
  change_type: string;
  description: string;
}

interface GenerationResponse {
  request_id: string;
  success: boolean;
  files: GeneratedFile[];
  page_objects_created: number;
  page_objects_modified: number;
  test_specs_created: number;
  test_specs_modified: number;
  fixtures_created: number;
  tokens_used: number;
  generation_time_ms: number;
  error?: string;
}

interface PRCreateResponse {
  success: boolean;
  pr_number?: number;
  pr_url?: string;
  branch_name: string;
  files_committed: number;
  error?: string;
}

function parseTestCases(text: string): Array<{ id: string; title: string; content: string; format: string; tags: string[] }> {
  const testCases: Array<{ id: string; title: string; content: string; format: string; tags: string[] }> = [];

  // Check if it's Gherkin format
  if (text.includes('Scenario:') || text.includes('Feature:')) {
    // Parse Gherkin scenarios
    const scenarioRegex = /(?:@[\w-]+\s*)*Scenario(?:\s+Outline)?:\s*(.+?)(?=(?:@[\w-]+\s*)*Scenario(?:\s+Outline)?:|Feature:|$)/gis;
    let match;
    let idx = 0;

    while ((match = scenarioRegex.exec(text)) !== null) {
      const fullMatch = match[0].trim();
      const titleMatch = fullMatch.match(/Scenario(?:\s+Outline)?:\s*(.+)/i);
      const title = titleMatch ? titleMatch[1].split('\n')[0].trim() : `Test Case ${idx + 1}`;

      // Extract tags
      const tagMatches = fullMatch.match(/@[\w-]+/g) || [];

      testCases.push({
        id: `tc-${idx + 1}`,
        title,
        content: fullMatch,
        format: 'gherkin',
        tags: tagMatches.map(t => t.substring(1)), // Remove @ prefix
      });
      idx++;
    }
  }

  // If no Gherkin scenarios found, treat as a single traditional test case
  if (testCases.length === 0 && text.trim().length > 0) {
    testCases.push({
      id: 'tc-1',
      title: 'Test Case',
      content: text.trim(),
      format: 'traditional',
      tags: [],
    });
  }

  return testCases;
}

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
  const [isCreatingPR, setIsCreatingPR] = useState(false);
  const [isAddTokenModalOpen, setIsAddTokenModalOpen] = useState(false);
  const [generationResult, setGenerationResult] = useState<GenerationResponse | null>(null);
  const [prResult, setPrResult] = useState<PRCreateResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<GeneratedFile | null>(null);

  const handleGenerate = async () => {
    if (!tokenId || !repoUrl || !baseBranch || !testCases) {
      setError('Please fill in all required fields');
      return;
    }

    setIsGenerating(true);
    setError(null);
    setGenerationResult(null);
    setPrResult(null);

    try {
      const parsedTestCases = parseTestCases(testCases);

      if (parsedTestCases.length === 0) {
        setError('No test cases found. Please enter test cases in Gherkin or traditional format.');
        return;
      }

      const response = await apiClient<GenerationResponse>('/api/generate', {
        method: 'POST',
        headers: {
          'X-Token-Id': tokenId,
        },
        body: JSON.stringify({
          repository_url: repoUrl,
          branch: baseBranch,
          test_cases: parsedTestCases,
        }),
      });

      setGenerationResult(response);

      if (response.success && response.files.length > 0) {
        setSelectedFile(response.files[0]);
      }

      if (!response.success) {
        setError(response.error || 'Generation failed');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate code');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleCreatePR = async () => {
    if (!tokenId || !repoUrl || !baseBranch || !generationResult?.files.length) {
      return;
    }

    setIsCreatingPR(true);
    setError(null);

    try {
      const response = await apiClient<PRCreateResponse>('/api/pr', {
        method: 'POST',
        headers: {
          'X-Token-Id': tokenId,
        },
        body: JSON.stringify({
          repository_url: repoUrl,
          base_branch: baseBranch,
          branch_name: featureBranch || `test/automation-${Date.now()}`,
          title: 'Add generated test automation scripts',
          description: `## Generated Test Automation\n\nThis PR adds automated test scripts generated from test cases.\n\n### Files Added\n${generationResult.files.map(f => `- \`${f.path}\`: ${f.description}`).join('\n')}\n\n---\nGenerated with Test Automation Agent`,
          files: generationResult.files.map(f => ({
            path: f.path,
            content: f.content,
            change_type: f.change_type,
          })),
        }),
      });

      setPrResult(response);

      if (!response.success) {
        setError(response.error || 'Failed to create PR');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create PR');
    } finally {
      setIsCreatingPR(false);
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

      {/* Error Display */}
      {error && (
        <Card className="p-4 bg-red-50 border-red-200">
          <div className="flex items-center gap-2 text-red-700">
            <AlertCircle className="w-5 h-5" />
            <span>{error}</span>
          </div>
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

      {/* Generation Results */}
      {generationResult?.success && generationResult.files.length > 0 && (
        <Card className="p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <CheckCircle className="w-5 h-5 text-green-600" />
              Generated Files ({generationResult.files.length})
            </h2>
            <div className="text-sm text-gray-500">
              {generationResult.generation_time_ms.toFixed(0)}ms | {generationResult.tokens_used} tokens
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* File List */}
            <div className="space-y-2">
              {generationResult.files.map((file, idx) => (
                <button
                  key={idx}
                  onClick={() => setSelectedFile(file)}
                  className={`w-full text-left p-3 rounded-lg border transition-colors ${
                    selectedFile?.path === file.path
                      ? 'border-red-500 bg-red-50'
                      : 'border-gray-200 hover:border-gray-300'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <FileCode className="w-4 h-4 text-gray-500" />
                    <span className="font-mono text-sm truncate">{file.path}</span>
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    {file.file_type} • {file.change_type}
                  </div>
                </button>
              ))}
            </div>

            {/* File Preview */}
            <div className="lg:col-span-2">
              {selectedFile && (
                <div className="border rounded-lg overflow-hidden">
                  <div className="bg-gray-100 px-4 py-2 border-b">
                    <span className="font-mono text-sm">{selectedFile.path}</span>
                    {selectedFile.description && (
                      <p className="text-xs text-gray-500 mt-1">{selectedFile.description}</p>
                    )}
                  </div>
                  <pre className="p-4 overflow-auto max-h-96 text-sm bg-gray-50">
                    <code>{selectedFile.content}</code>
                  </pre>
                </div>
              )}
            </div>
          </div>

          {/* Summary Stats */}
          <div className="mt-4 pt-4 border-t flex flex-wrap gap-4 text-sm text-gray-600">
            {generationResult.page_objects_created > 0 && (
              <span>Page Objects: +{generationResult.page_objects_created}</span>
            )}
            {generationResult.test_specs_created > 0 && (
              <span>Test Specs: +{generationResult.test_specs_created}</span>
            )}
            {generationResult.fixtures_created > 0 && (
              <span>Fixtures: +{generationResult.fixtures_created}</span>
            )}
          </div>

          {/* Create PR Button */}
          {!prResult?.success && (
            <div className="mt-6 flex justify-center">
              <Button
                onClick={handleCreatePR}
                disabled={isCreatingPR}
                variant="secondary"
                className="px-6"
              >
                <GitPullRequest className="w-4 h-4 mr-2" />
                {isCreatingPR ? 'Creating PR...' : 'Create Pull Request'}
              </Button>
            </div>
          )}

          {/* PR Success */}
          {prResult?.success && prResult.pr_url && (
            <div className="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
              <div className="flex items-center gap-2 text-green-700">
                <CheckCircle className="w-5 h-5" />
                <span>Pull Request created successfully!</span>
              </div>
              <a
                href={prResult.pr_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-green-600 hover:underline mt-2 inline-block"
              >
                View PR #{prResult.pr_number} →
              </a>
            </div>
          )}
        </Card>
      )}

      {/* Add Token Modal */}
      <AddTokenModal
        isOpen={isAddTokenModalOpen}
        onClose={() => setIsAddTokenModalOpen(false)}
      />
    </div>
  );
}
