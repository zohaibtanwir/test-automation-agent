'use client';

import { useState } from 'react';
import { clsx } from 'clsx';

type TestCaseFormat = 'gherkin' | 'traditional';
type TabType = 'manual' | 'from_agent' | 'paste';

interface TestCaseInputProps {
  value: string;
  onChange: (value: string) => void;
  format: TestCaseFormat;
  onFormatChange: (format: TestCaseFormat) => void;
  fromTestCasesAgent?: {
    testCaseId: string;
    content: string;
  };
  error?: string;
}

const tabs: { id: TabType; label: string }[] = [
  { id: 'manual', label: 'Manual Entry' },
  { id: 'from_agent', label: 'From Test Cases' },
  { id: 'paste', label: 'Paste Gherkin' },
];

export function TestCaseInput({
  value,
  onChange,
  format,
  onFormatChange,
  fromTestCasesAgent,
  error,
}: TestCaseInputProps) {
  const [activeTab, setActiveTab] = useState<TabType>('manual');

  // Count scenarios in the test cases
  const scenarioCount = (value.match(/Scenario:/gi) || []).length;

  return (
    <div>
      {/* Tabs */}
      <div className="flex border-b">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={clsx(
              'px-4 py-2 text-sm font-medium border-b-2 -mb-px transition-colors',
              activeTab === tab.id
                ? 'border-red-600 text-red-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            )}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="mt-4">
        {activeTab === 'manual' && (
          <textarea
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder={`Feature: User Login

  Scenario: Successful login with valid credentials
    Given I am on the login page
    When I enter valid email "user@example.com"
    And I enter valid password "password123"
    And I click the login button
    Then I should be redirected to the dashboard
    And I should see "Welcome" message`}
            className={clsx(
              'w-full h-64 px-4 py-3 font-mono text-sm border rounded-md resize-none',
              'focus:outline-none focus:ring-2 focus:ring-red-500',
              error ? 'border-red-500' : 'border-gray-300'
            )}
          />
        )}

        {activeTab === 'from_agent' && (
          <div className="h-64 flex items-center justify-center border border-dashed border-gray-300 rounded-md bg-gray-50">
            <div className="text-center text-gray-500">
              <p className="font-medium">Coming Soon</p>
              <p className="text-sm mt-1">
                Import test cases from the Test Cases Agent
              </p>
            </div>
          </div>
        )}

        {activeTab === 'paste' && (
          <textarea
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder="Paste your Gherkin feature file content here..."
            className={clsx(
              'w-full h-64 px-4 py-3 font-mono text-sm border rounded-md resize-none',
              'focus:outline-none focus:ring-2 focus:ring-red-500',
              error ? 'border-red-500' : 'border-gray-300'
            )}
          />
        )}
      </div>

      {/* Status */}
      <div className="mt-2 flex items-center justify-between">
        <div className="text-sm text-gray-500">
          {scenarioCount > 0 ? (
            <span className="text-green-600">
              {scenarioCount} scenario{scenarioCount !== 1 ? 's' : ''} detected
            </span>
          ) : (
            <span>No scenarios detected</span>
          )}
        </div>
        {error && <p className="text-sm text-red-600">{error}</p>}
      </div>
    </div>
  );
}
