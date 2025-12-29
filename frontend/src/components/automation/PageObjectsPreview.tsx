'use client';

import { FileCode, ChevronDown, ChevronRight } from 'lucide-react';
import { useState } from 'react';
import { Skeleton } from '@/components/ui/Skeleton';
import type { PageObjectInfo } from '@/lib/automation/types';

interface PageObjectsPreviewProps {
  pageObjects: PageObjectInfo[];
  affectedPageObject?: string;
  isLoading: boolean;
}

export function PageObjectsPreview({
  pageObjects,
  affectedPageObject,
  isLoading,
}: PageObjectsPreviewProps) {
  const [expandedItems, setExpandedItems] = useState<Set<string>>(new Set());

  const toggleExpand = (name: string) => {
    const newExpanded = new Set(expandedItems);
    if (newExpanded.has(name)) {
      newExpanded.delete(name);
    } else {
      newExpanded.add(name);
    }
    setExpandedItems(newExpanded);
  };

  if (isLoading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3].map((i) => (
          <div key={i} className="flex items-center gap-3">
            <Skeleton className="w-5 h-5" />
            <Skeleton className="h-5 w-40" />
          </div>
        ))}
      </div>
    );
  }

  if (pageObjects.length === 0) {
    return (
      <div className="text-center py-6 text-gray-500">
        <FileCode className="w-10 h-10 mx-auto mb-2 opacity-50" />
        <p>No page objects detected</p>
        <p className="text-sm mt-1">
          Select a repository to see existing page objects
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {pageObjects.map((pageObject) => {
        const isExpanded = expandedItems.has(pageObject.name);
        const isAffected = pageObject.name === affectedPageObject;

        return (
          <div
            key={pageObject.name}
            className={`border rounded-lg overflow-hidden ${
              isAffected ? 'border-red-300 bg-red-50' : ''
            }`}
          >
            <button
              type="button"
              onClick={() => toggleExpand(pageObject.name)}
              className="w-full flex items-center gap-3 p-3 hover:bg-gray-50 transition-colors"
            >
              {isExpanded ? (
                <ChevronDown className="w-4 h-4 text-gray-400" />
              ) : (
                <ChevronRight className="w-4 h-4 text-gray-400" />
              )}
              <FileCode className="w-5 h-5 text-blue-500" />
              <span className="font-medium text-gray-900">{pageObject.name}</span>
              {isAffected && (
                <span className="ml-auto text-xs text-red-600 bg-red-100 px-2 py-0.5 rounded">
                  Will be extended
                </span>
              )}
            </button>

            {isExpanded && (
              <div className="px-4 pb-3 pt-1 border-t bg-gray-50">
                <div className="text-sm space-y-2">
                  <div>
                    <span className="text-gray-500">Path: </span>
                    <span className="font-mono text-gray-700">
                      {pageObject.path}
                    </span>
                  </div>
                  <div>
                    <span className="text-gray-500">Selectors: </span>
                    <span className="text-gray-700">
                      {pageObject.selectors.join(', ')}
                    </span>
                  </div>
                  <div>
                    <span className="text-gray-500">Methods: </span>
                    <span className="text-gray-700">
                      {pageObject.methods.join(', ')}
                    </span>
                  </div>
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
