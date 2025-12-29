import { create } from 'zustand';
import type { GenerationResult, PullRequestInfo } from '@/lib/automation/types';

type CurrentStep = 'input' | 'generating' | 'results' | 'pr_created' | 'pr_failed';

interface AutomationState {
  // Form state
  testCases: string;
  testCaseFormat: 'gherkin' | 'traditional';
  tokenId: string | null;
  repoUrl: string | null;
  baseBranch: string | null;
  featureBranch: string;
  createNewBranch: boolean;
  screenshots: File[];
  useTestDataAgent: boolean;

  // UI state
  currentStep: CurrentStep;
  selectedFilePreview: string | null;

  // Results
  generationResult: GenerationResult | null;
  prInfo: PullRequestInfo | null;

  // Actions
  setTestCases: (value: string) => void;
  setTestCaseFormat: (format: 'gherkin' | 'traditional') => void;
  setTokenId: (id: string | null) => void;
  setRepoUrl: (url: string | null) => void;
  setBaseBranch: (branch: string | null) => void;
  setFeatureBranch: (branch: string) => void;
  setCreateNewBranch: (create: boolean) => void;
  addScreenshot: (file: File) => void;
  removeScreenshot: (index: number) => void;
  setUseTestDataAgent: (use: boolean) => void;
  setCurrentStep: (step: CurrentStep) => void;
  setSelectedFilePreview: (path: string | null) => void;
  setGenerationResult: (result: GenerationResult | null) => void;
  setPRInfo: (info: PullRequestInfo | null) => void;
  reset: () => void;
}

const initialState = {
  testCases: '',
  testCaseFormat: 'gherkin' as const,
  tokenId: null,
  repoUrl: null,
  baseBranch: null,
  featureBranch: '',
  createNewBranch: true,
  screenshots: [] as File[],
  useTestDataAgent: true,
  currentStep: 'input' as CurrentStep,
  selectedFilePreview: null,
  generationResult: null,
  prInfo: null,
};

export const useAutomationStore = create<AutomationState>((set) => ({
  ...initialState,

  setTestCases: (value) => set({ testCases: value }),
  setTestCaseFormat: (format) => set({ testCaseFormat: format }),
  setTokenId: (id) => set({ tokenId: id, repoUrl: null, baseBranch: null }),
  setRepoUrl: (url) => set({ repoUrl: url, baseBranch: null }),
  setBaseBranch: (branch) => set({ baseBranch: branch }),
  setFeatureBranch: (branch) => set({ featureBranch: branch }),
  setCreateNewBranch: (create) => set({ createNewBranch: create }),
  addScreenshot: (file) =>
    set((state) => ({ screenshots: [...state.screenshots, file] })),
  removeScreenshot: (index) =>
    set((state) => ({
      screenshots: state.screenshots.filter((_, i) => i !== index),
    })),
  setUseTestDataAgent: (use) => set({ useTestDataAgent: use }),
  setCurrentStep: (step) => set({ currentStep: step }),
  setSelectedFilePreview: (path) => set({ selectedFilePreview: path }),
  setGenerationResult: (result) => set({ generationResult: result }),
  setPRInfo: (info) => set({ prInfo: info }),
  reset: () => set(initialState),
}));
