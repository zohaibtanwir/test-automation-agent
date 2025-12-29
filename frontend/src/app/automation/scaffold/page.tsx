'use client';

import { ScaffoldForm } from '@/components/automation/ScaffoldForm';

export default function ScaffoldPage() {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Create New Automation Project</h1>
        <p className="text-gray-600 mt-1">
          Set up a new Playwright project from scratch
        </p>
      </div>

      {/* Scaffold Form */}
      <ScaffoldForm />
    </div>
  );
}
