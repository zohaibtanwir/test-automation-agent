# Test Automation Agent - UI PRD

## Overview

This document specifies the frontend implementation for the Test Automation Agent. It covers pages, components, state management, API routes, and dummy data for UI-first development.

> **Related Document:** For backend architecture, gRPC service definition, and system design, see: `test_automation_agent_prd.md`

---

## Standalone Development Approach

> **⚠️ Important:** This frontend is being developed as part of a **standalone project** to avoid disrupting ongoing demos of the QA Platform. After demos conclude, this will be merged into the main `qa-platform` frontend.

| Aspect | Standalone (Now) | After Merge |
|--------|------------------|-------------|
| Location | `/projects/test-automation-agent/frontend/` | `qa-platform/frontend/src/app/automation/` |
| Port | 3000 | 3002 (shared with qa-platform frontend) |
| Routing | `/automation`, `/settings/github-tokens` | Same routes, integrated into main app |
| Components | `frontend/src/components/automation/` | `frontend/src/components/automation/` |
| Hooks | `frontend/src/hooks/automation/` | `frontend/src/hooks/automation/` |

See [Merge Considerations](#merge-considerations) at the end of this document.

---

## Project Info

| Item | Value |
|------|-------|
| Location | `/Users/zohaibtanwir/projects/test-automation-agent/frontend/` |
| Framework | Next.js 14 (App Router) |
| Port | 3000 (dev) |
| State Management | React Query + Zustand |
| Forms | React Hook Form + Zod |
| Styling | Tailwind CSS (Macy's theme) |
| Icons | Lucide React |
| Backend | http://localhost:8095 (HTTP) / localhost:9005 (gRPC) |

---

## Pages Overview

| Route | Page | Description |
|-------|------|-------------|
| `/` | Home | Redirects to `/automation` |
| `/automation` | Generator | Main automation generation interface |
| `/automation/history` | History | View past generations |
| `/automation/scaffold` | Scaffold | Create new automation project |
| `/settings/github-tokens` | Token Management | Add/manage GitHub PATs |

---

## Directory Structure

```
/Users/zohaibtanwir/projects/test-automation-agent/frontend/
├── Dockerfile
├── package.json
├── next.config.js
├── tsconfig.json
├── tailwind.config.js
├── postcss.config.js
├── .env.local
│
├── public/
│   └── favicon.ico
│
├── src/
│   ├── app/
│   │   ├── layout.tsx              # Root layout with providers
│   │   ├── page.tsx                # Redirects to /automation
│   │   │
│   │   ├── automation/
│   │   │   ├── page.tsx            # Main generator page
│   │   │   ├── loading.tsx         # Loading skeleton
│   │   │   ├── history/
│   │   │   │   └── page.tsx        # History page
│   │   │   └── scaffold/
│   │   │       └── page.tsx        # Scaffold new project
│   │   │
│   │   ├── settings/
│   │   │   └── github-tokens/
│   │   │       └── page.tsx        # Token management
│   │   │
│   │   └── api/                    # BFF routes
│   │       ├── github/
│   │       │   ├── tokens/
│   │       │   │   ├── route.ts    # GET, POST tokens
│   │       │   │   └── [tokenId]/
│   │       │   │       └── route.ts # DELETE token
│   │       │   ├── repos/
│   │       │   │   └── route.ts    # GET repositories
│   │       │   └── branches/
│   │       │       └── route.ts    # GET branches
│   │       │
│   │       └── automation/
│   │           ├── generate/
│   │           │   └── route.ts    # POST generate
│   │           ├── analyze/
│   │           │   └── route.ts    # POST analyze repo
│   │           ├── pr/
│   │           │   └── route.ts    # POST create PR
│   │           ├── history/
│   │           │   └── route.ts    # GET history
│   │           └── scaffold/
│   │               └── route.ts    # POST scaffold
│   │
│   ├── components/
│   │   ├── ui/                     # Shared UI components
│   │   │   ├── Button.tsx
│   │   │   ├── Input.tsx
│   │   │   ├── Select.tsx
│   │   │   ├── Modal.tsx
│   │   │   ├── Card.tsx
│   │   │   ├── Badge.tsx
│   │   │   ├── Skeleton.tsx
│   │   │   └── Toast.tsx
│   │   │
│   │   ├── layout/
│   │   │   ├── Header.tsx          # Top navigation
│   │   │   ├── Sidebar.tsx         # Side navigation (optional)
│   │   │   └── PageContainer.tsx
│   │   │
│   │   └── automation/             # Automation-specific components
│   │       ├── TokenSelector.tsx
│   │       ├── TokenManager.tsx
│   │       ├── AddTokenModal.tsx
│   │       ├── RepoSelector.tsx
│   │       ├── BranchSelector.tsx
│   │       ├── CreateBranchModal.tsx
│   │       ├── TestCaseInput.tsx
│   │       ├── ScreenshotUploader.tsx
│   │       ├── PageObjectsPreview.tsx
│   │       ├── TestDataConfig.tsx
│   │       ├── GenerationProgress.tsx
│   │       ├── GenerationResults.tsx
│   │       ├── FilePreview.tsx
│   │       ├── ValidationStatus.tsx
│   │       ├── PRConfirmation.tsx
│   │       ├── PRFailureFallback.tsx
│   │       ├── HistoryList.tsx
│   │       ├── HistoryFilters.tsx
│   │       ├── HistoryEntry.tsx
│   │       ├── ScaffoldForm.tsx
│   │       └── CacheStatus.tsx
│   │
│   ├── hooks/
│   │   ├── useToast.ts             # Toast notifications
│   │   └── automation/
│   │       ├── useGitHubTokens.ts
│   │       ├── useRepositories.ts
│   │       ├── useBranches.ts
│   │       ├── useRepoAnalysis.ts
│   │       ├── useGenerateAutomation.ts
│   │       ├── useScaffoldProject.ts
│   │       ├── useAutomationHistory.ts
│   │       └── useCreatePR.ts
│   │
│   ├── stores/
│   │   └── automationStore.ts      # Zustand store
│   │
│   ├── lib/
│   │   ├── utils.ts                # General utilities
│   │   ├── api.ts                  # API client setup
│   │   └── automation/
│   │       ├── types.ts            # TypeScript types
│   │       ├── dummy-data.ts       # Dummy data for dev
│   │       ├── validation.ts       # Zod schemas
│   │       └── utils.ts            # Automation utilities
│   │
│   └── styles/
│       └── globals.css             # Global styles + Tailwind
│
└── tests/
    └── components/
        └── automation/
```

---

## Root Layout

```tsx
// src/app/layout.tsx

import { Inter } from 'next/font/google';
import { QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from '@/components/ui/Toast';
import { Header } from '@/components/layout/Header';
import { queryClient } from '@/lib/api';
import '@/styles/globals.css';

const inter = Inter({ subsets: ['latin'] });

export const metadata = {
  title: 'Test Automation Agent',
  description: 'Generate Playwright test scripts from test cases',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <QueryClientProvider client={queryClient}>
          <Header />
          <main className="container mx-auto px-4 py-8">
            {children}
          </main>
          <Toaster />
        </QueryClientProvider>
      </body>
    </html>
  );
}
```

---

## Header Component

```tsx
// src/components/layout/Header.tsx

import Link from 'next/link';
import { Settings, History, Wand2 } from 'lucide-react';

export function Header() {
  return (
    <header className="border-b bg-white">
      <div className="container mx-auto px-4">
        <div className="flex h-16 items-center justify-between">
          {/* Logo */}
          <Link href="/automation" className="flex items-center gap-2">
            <Wand2 className="h-6 w-6 text-red-600" />
            <span className="font-semibold text-lg">Test Automation Agent</span>
          </Link>

          {/* Navigation */}
          <nav className="flex items-center gap-6">
            <Link 
              href="/automation" 
              className="text-sm font-medium hover:text-red-600"
            >
              Generator
            </Link>
            <Link 
              href="/automation/history" 
              className="text-sm font-medium hover:text-red-600 flex items-center gap-1"
            >
              <History className="h-4 w-4" />
              History
            </Link>
            <Link 
              href="/settings/github-tokens" 
              className="text-sm font-medium hover:text-red-600 flex items-center gap-1"
            >
              <Settings className="h-4 w-4" />
              Settings
            </Link>
          </nav>
        </div>
      </div>
    </header>
  );
}
```

---

## Page 1: Token Management (`/settings/github-tokens`)

### Layout

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  🪄 Test Automation Agent          Generator   History   Settings           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  GitHub Tokens                                                              │
│                                                                              │
│  Manage your GitHub Personal Access Tokens for test automation.             │
│  Tokens are encrypted and stored securely.                                  │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Your Tokens                                          [+ Add Token]  │   │
│  ├─────────────────────────────────────────────────────────────────────┤   │
│  │                                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │ 🔑 acme-work-token                                              ││   │
│  │  │    Scopes: repo • Last used: 2 hours ago                       ││   │
│  │  │    Created: Dec 20, 2024                          [Edit] [Delete]│   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │                                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │ 🔑 personal-github                                              ││   │
│  │  │    Scopes: repo • Last used: 5 days ago                        ││   │
│  │  │    Created: Dec 15, 2024                          [Edit] [Delete]│   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  ℹ️  How to create a GitHub Personal Access Token                   │   │
│  │                                                                      │   │
│  │  1. Go to GitHub → Settings → Developer Settings                   │   │
│  │  2. Click Personal Access Tokens → Tokens (classic)                │   │
│  │  3. Generate new token with 'repo' scope                           │   │
│  │  4. Copy the token and add it here                                 │   │
│  │                                                                      │   │
│  │  [Open GitHub Token Settings →]                                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Add Token Modal

```
┌─────────────────────────────────────────────────────────────────┐
│  Add GitHub Token                                         [×]   │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Token Name *                                                    │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │ my-work-token                                                ││
│  └─────────────────────────────────────────────────────────────┘│
│  A friendly name to identify this token                         │
│                                                                  │
│  Personal Access Token *                                         │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │ ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx                     ││
│  └─────────────────────────────────────────────────────────────┘│
│  Paste your GitHub PAT (starts with ghp_)                       │
│                                                                  │
│  ⚠️  Required scope: repo (Full control of private repositories)│
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  [Cancel]                           [Validate & Save]       ││
│  └─────────────────────────────────────────────────────────────┘│
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Page 2: Main Generator (`/automation`)

### Layout

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  🪄 Test Automation Agent          Generator   History   Settings           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Generate Test Automation                                                    │
│  Transform test cases into executable Playwright scripts                    │
│                                                                              │
│  ╔═══════════════════════════════════════════════════════════════════════╗ │
│  ║  TEST CASES                                                            ║ │
│  ╠═══════════════════════════════════════════════════════════════════════╣ │
│  ║                                                                        ║ │
│  ║  ┌──────────────┬─────────────────┬──────────────┐                    ║ │
│  ║  │ Manual Entry │ From Test Cases │ Paste Gherkin│                    ║ │
│  ║  └──────────────┴─────────────────┴──────────────┘                    ║ │
│  ║                                                                        ║ │
│  ║  ┌─────────────────────────────────────────────────────────────────┐  ║ │
│  ║  │ Feature: Apply Coupon                                           │  ║ │
│  ║  │                                                                  │  ║ │
│  ║  │   Scenario: Apply valid percentage coupon                       │  ║ │
│  ║  │     Given customer has items in cart totaling $150             │  ║ │
│  ║  │     When customer applies coupon "SAVE20"                       │  ║ │
│  ║  │     Then cart total should be $120                              │  ║ │
│  ║  │                                                                  │  ║ │
│  ║  │   Scenario: Show error for expired coupon                       │  ║ │
│  ║  │     Given customer has items in cart                            │  ║ │
│  ║  │     When customer applies coupon "OLDCODE"                      │  ║ │
│  ║  │     Then error message "Coupon expired" is displayed           │  ║ │
│  ║  └─────────────────────────────────────────────────────────────────┘  ║ │
│  ║                                                                        ║ │
│  ║  ✓ 2 scenarios detected                                               ║ │
│  ╚═══════════════════════════════════════════════════════════════════════╝ │
│                                                                              │
│  ┌─────────────────────────────────┐  ┌─────────────────────────────────┐  │
│  │  TARGET REPOSITORY              │  │  SCREENSHOTS (Optional)         │  │
│  │                                 │  │                                 │  │
│  │  GitHub Token *                 │  │  ┌─────┐ ┌─────┐ ┌───────────┐ │  │
│  │  ┌───────────────────────────┐ │  │  │ 📷  │ │ 📷  │ │  + Add    │ │  │
│  │  │ acme-work-token        ▼ │ │  │  │cart │ │modal│ │  Image    │ │  │
│  │  └───────────────────────────┘ │  │  └─────┘ └─────┘ └───────────┘ │  │
│  │  [+ Add new token]             │  │                                 │  │
│  │                                 │  │  Drop images or click to upload │  │
│  │  Repository *                   │  │  Helps generate better selectors│  │
│  │  ┌───────────────────────────┐ │  │                                 │  │
│  │  │ acme/e2e-tests         ▼ │ │  └─────────────────────────────────┘  │
│  │  └───────────────────────────┘ │                                       │
│  │   ✓ Cached • Playwright • TS   │  ┌─────────────────────────────────┐  │
│  │   [🔄 Refresh]                 │  │  DETECTED PAGE OBJECTS          │  │
│  │                                 │  │                                 │  │
│  │  Branch *                       │  │  From repository analysis:      │  │
│  │  ┌───────────────────────────┐ │  │                                 │  │
│  │  │ develop                 ▼ │ │  │  📄 LoginPage.ts               │  │
│  │  └───────────────────────────┘ │  │     • login(email, password)   │  │
│  │  [+ Create new branch]         │  │     • getErrorMessage()        │  │
│  │                                 │  │                                 │  │
│  │  New Branch Name               │  │  📄 CartPage.ts                │  │
│  │  ┌───────────────────────────┐ │  │     • addItem(sku)             │  │
│  │  │ test/apply-coupon         │ │  │     • removeItem(index)        │  │
│  │  └───────────────────────────┘ │  │     • getTotal()               │  │
│  │                                 │  │                                 │  │
│  └─────────────────────────────────┘  │  📄 BasePage.ts                │  │
│                                       │     • navigate(path)           │  │
│  ┌─────────────────────────────────┐  │     • waitForLoad()            │  │
│  │  TEST DATA                      │  │                                 │  │
│  │                                 │  │  💡 CartPage will be extended  │  │
│  │  [✓] Generate via Test Data    │  │     with coupon methods         │  │
│  │      Agent                      │  │                                 │  │
│  │                                 │  └─────────────────────────────────┘  │
│  │  ⚠️ Requires QA Platform       │                                       │
│  │     agents to be running       │                                       │
│  │                                 │                                       │
│  │  Detected data needs:           │                                       │
│  │  • Customer (email, name)      │                                       │
│  │  • Cart (items, total: $150)   │                                       │
│  │  • Coupon (SAVE20, OLDCODE)    │                                       │
│  │                                 │                                       │
│  └─────────────────────────────────┘                                       │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                                                                      │   │
│  │                    [Generate Automation Scripts]                    │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Generation Progress State

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                                                                      │   │
│  │                    Generating Automation Scripts...                 │   │
│  │                                                                      │   │
│  │     ████████████████████░░░░░░░░░░░░░░░░░░░░  45%                  │   │
│  │                                                                      │   │
│  │     ✓ Analyzing repository structure                                │   │
│  │     ✓ Processing screenshots                                        │   │
│  │     ● Generating test data fixtures...                             │   │
│  │     ○ Generating page objects                                       │   │
│  │     ○ Generating test specs                                         │   │
│  │     ○ Validating code                                               │   │
│  │                                                                      │   │
│  │                         [Cancel]                                    │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Generation Results State

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│  ✅ Successfully Generated Automation Scripts                               │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Validation                                                          │   │
│  │  ✅ TypeScript compiled    ✅ ESLint passed    ✅ Imports resolved  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Generated Files                                        [Expand All] │   │
│  ├─────────────────────────────────────────────────────────────────────┤   │
│  │                                                                      │   │
│  │  📝 src/pages/CartPage.ts (modified)                                │   │
│  │     + couponInput, applyButton (selectors)                          │   │
│  │     + applyCoupon(), getCouponError() (methods)                     │   │
│  │                                                          [View Code] │   │
│  │  ─────────────────────────────────────────────────────────────────  │   │
│  │  📄 tests/cart/apply-coupon.spec.ts (new)                          │   │
│  │     2 test cases                                                    │   │
│  │                                                          [View Code] │   │
│  │  ─────────────────────────────────────────────────────────────────  │   │
│  │  📄 fixtures/coupon-test-data.ts (new)                             │   │
│  │     Test data from Test Data Agent                                  │   │
│  │                                                          [View Code] │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Code Preview                                                        │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │  📄 tests/cart/apply-coupon.spec.ts                            ││   │
│  │  ├─────────────────────────────────────────────────────────────────┤│   │
│  │  │  1  import { test, expect } from '@playwright/test';           ││   │
│  │  │  2  import { CartPage } from '../../src/pages/CartPage';       ││   │
│  │  │  3                                                              ││   │
│  │  │  4  test.describe('Apply Coupon', () => {                      ││   │
│  │  │  5    test('should apply valid percentage coupon', async ({   ││   │
│  │  │  6      // Given customer has items in cart totaling $150     ││   │
│  │  │  7      const cartPage = new CartPage(page);                   ││   │
│  │  │  8      ...                                                     ││   │
│  │  │  9    });                                                       ││   │
│  │  │ 10  });                                                         ││   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Create Pull Request                                                 │   │
│  │                                                                      │   │
│  │  Repository:   acme/e2e-tests                                       │   │
│  │  Base Branch:  develop                                               │   │
│  │  New Branch:   test/apply-coupon                                    │   │
│  │  PR Title:     Add automation for Apply Coupon feature              │   │
│  │                                                                      │   │
│  │  [Download ZIP]                          [Create Pull Request]      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### PR Success State

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                                                                      │   │
│  │                           🎉                                        │   │
│  │                                                                      │   │
│  │              Pull Request Created Successfully!                     │   │
│  │                                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────┐   │   │
│  │  │  PR #142: Add automation for Apply Coupon feature           │   │   │
│  │  │                                                              │   │   │
│  │  │  Branch: test/apply-coupon → develop                        │   │   │
│  │  │  Files:  3 changed (1 modified, 2 new)                      │   │   │
│  │  │  Tests:  2 test cases                                       │   │   │
│  │  └─────────────────────────────────────────────────────────────┘   │   │
│  │                                                                      │   │
│  │                    [View PR on GitHub →]                            │   │
│  │                                                                      │   │
│  │  ─────────────────────────────────────────────────────────────────  │   │
│  │                                                                      │   │
│  │  What's Next?                                                       │   │
│  │                                                                      │   │
│  │  1. Review the PR on GitHub                                        │   │
│  │  2. CI will automatically run the new tests                        │   │
│  │  3. Merge when tests pass and code is approved                     │   │
│  │                                                                      │   │
│  │  Run locally:                                                       │   │
│  │  ┌─────────────────────────────────────────────────────────────┐   │   │
│  │  │  git checkout test/apply-coupon                              │   │   │
│  │  │  npx playwright test tests/cart/apply-coupon.spec.ts        │   │   │
│  │  └─────────────────────────────────────────────────────────────┘   │   │
│  │                                                                      │   │
│  │  [Generate More Scripts]              [View History]                │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Page 3: History (`/automation/history`)

### Layout

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  🪄 Test Automation Agent          Generator   History   Settings           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Automation History                                                         │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  🔍 Search...              [All Repos ▼]      [Last 30 Days ▼]     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Summary                                                             │   │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                   │   │
│  │  │   12    │ │   35    │ │   92%   │ │  4,520  │                   │   │
│  │  │ Scripts │ │  Tests  │ │ PR Rate │ │ Tokens  │                   │   │
│  │  │Generated│ │Generated│ │         │ │  Used   │                   │   │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘                   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                                                                      │   │
│  │  📅 December 24, 2024                                               │   │
│  │                                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │  14:30  Apply Coupon Feature                           [View PR] ││   │
│  │  │         acme/e2e-tests → test/apply-coupon                      ││   │
│  │  │         📄 2 tests • 📁 3 files • ✅ PR #142                    ││   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │                                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │  10:15  User Profile Update                            [View PR] ││   │
│  │  │         acme/e2e-tests → test/profile-update                    ││   │
│  │  │         📄 3 tests • 📁 2 files • ✅ PR #140                    ││   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │                                                                      │   │
│  │  📅 December 23, 2024                                               │   │
│  │                                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │  16:45  Product Search                               [Download]  ││   │
│  │  │         acme/e2e-tests → test/product-search                    ││   │
│  │  │         📄 4 tests • 📁 2 files • ⚠️ ZIP (PR failed)           ││   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  [← Prev]  Page 1 of 3  [Next →]                                           │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Page 4: Scaffold (`/automation/scaffold`)

### Layout

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  🪄 Test Automation Agent          Generator   History   Settings           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Create New Automation Project                                              │
│  Set up a new Playwright project from scratch                               │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Project Configuration                                               │   │
│  │                                                                      │   │
│  │  Project Name *                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │ acme-e2e-tests                                                   ││   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │                                                                      │   │
│  │  Base URL *                                                          │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │ https://staging.acme.com                                         ││   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │                                                                      │   │
│  │  Package Manager                                                     │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │ npm                                                           ▼ ││   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │                                                                      │   │
│  │  Include:                                                            │   │
│  │  [✓] GitHub Actions CI workflow                                     │   │
│  │  [✓] ESLint + Prettier configuration                                │   │
│  │  [✓] Sample page objects (BasePage, LoginPage)                      │   │
│  │  [✓] Example test spec                                              │   │
│  │  [ ] Docker support                                                  │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Target Repository                                                   │   │
│  │                                                                      │   │
│  │  GitHub Token *                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │ acme-work-token                                               ▼ ││   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │                                                                      │   │
│  │  Repository URL *                                                    │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐│   │
│  │  │ https://github.com/acme/e2e-tests                               ││   │
│  │  └─────────────────────────────────────────────────────────────────┘│   │
│  │  ⚠️ Repository must be empty or newly created                       │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                                                                      │   │
│  │                       [Create Project]                              │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Components Specification

### TokenSelector

```tsx
interface TokenSelectorProps {
  value: string | null;
  onChange: (tokenId: string) => void;
  onAddNew: () => void;
  error?: string;
}

// Features:
// - Dropdown with saved tokens
// - Shows token name and last used date
// - "+ Add new token" option at bottom
// - Loading state while fetching tokens
```

### RepoSelector

```tsx
interface RepoSelectorProps {
  tokenId: string;
  value: string | null;
  onChange: (repoUrl: string) => void;
  onCreateNew: () => void;
  error?: string;
}

// Features:
// - Fetches repos accessible by token
// - Shows cache status (✓ Cached, framework, language)
// - "Enter URL manually" option
// - "Create new project" option (links to scaffold)
// - Loading state while fetching repos
```

### BranchSelector

```tsx
interface BranchSelectorProps {
  tokenId: string;
  repoUrl: string;
  value: string | null;
  onChange: (branch: string) => void;
  onCreateNew: (branchName: string, baseBranch: string) => void;
  error?: string;
}

// Features:
// - Fetches branches for selected repo
// - Shows default branch indicator
// - Shows cache status per branch
// - "+ Create new branch" button opens modal
// - Input for new branch name
```

### TestCaseInput

```tsx
interface TestCaseInputProps {
  value: string;
  onChange: (value: string) => void;
  format: 'gherkin' | 'traditional';
  onFormatChange: (format: 'gherkin' | 'traditional') => void;
  fromTestCasesAgent?: {
    testCaseId: string;
    content: string;
  };
  error?: string;
}

// Features:
// - Tabs: Manual Entry | From Test Cases Agent | Paste Gherkin
// - Textarea with monospace font
// - Shows detected scenario count
// - Auto-detects format from content
```

### ScreenshotUploader

```tsx
interface ScreenshotUploaderProps {
  screenshots: Screenshot[];
  onChange: (screenshots: Screenshot[]) => void;
  maxFiles?: number;
}

interface Screenshot {
  id: string;
  file: File;
  preview: string;
  description?: string;
}

// Features:
// - Drag and drop zone
// - Click to upload
// - Multiple file support
// - Preview thumbnails
// - Remove button per image
```

### PageObjectsPreview

```tsx
interface PageObjectsPreviewProps {
  pageObjects: PageObjectInfo[];
  affectedPageObject?: string;
  isLoading: boolean;
}

// Features:
// - Collapsible list of page objects
// - Shows methods and selectors
// - Highlights which will be extended
// - Loading skeleton while analyzing
```

### GenerationProgress

```tsx
interface GenerationProgressProps {
  status: GenerationStatus;
  onCancel: () => void;
}

interface GenerationStatus {
  progress: number;
  currentStep: string;
  steps: {
    name: string;
    status: 'pending' | 'running' | 'completed' | 'error';
  }[];
}

// Features:
// - Progress bar
// - Step checklist with status icons
// - Current step highlighted
// - Cancel button
```

### GenerationResults

```tsx
interface GenerationResultsProps {
  result: GenerationResult;
  onViewFile: (path: string) => void;
  onCreatePR: () => void;
  onDownloadZip: () => void;
}

// Features:
// - Validation status badges
// - File list with change type
// - View code button per file
// - Expand all / collapse all
```

### FilePreview

```tsx
interface FilePreviewProps {
  file: GeneratedFile;
  onClose: () => void;
}

// Features:
// - Syntax highlighted code (TypeScript)
// - Line numbers
// - File path header
// - Close button
// - Copy to clipboard button
```

---

## TypeScript Types

```typescript
// src/lib/automation/types.ts

// ============ Tokens ============

export interface GitHubToken {
  id: string;
  name: string;
  scopes: string[];
  createdAt: string;
  lastUsedAt: string | null;
}

export interface AddTokenRequest {
  name: string;
  token: string;
}

export interface AddTokenResponse {
  success: boolean;
  tokenId?: string;
  scopes?: string[];
  error?: string;
}

// ============ Repository ============

export interface Repository {
  url: string;
  name: string;
  fullName: string;
  defaultBranch: string;
  hasCachedAnalysis: boolean;
}

export interface Branch {
  name: string;
  commitSha: string;
  isDefault: boolean;
  hasCachedAnalysis: boolean;
}

export interface RepoAnalysis {
  repoUrl: string;
  branch: string;
  commitSha: string;
  analyzedAt: string;
  fromCache: boolean;
  framework: 'playwright' | 'cypress' | 'unknown';
  language: 'typescript' | 'javascript';
  structure: {
    pagesDir: string;
    testsDir: string;
    fixturesDir: string;
  };
  pageObjects: PageObjectInfo[];
  conventions: {
    selectorStrategy: string;
    pageObjectPattern: string;
    importStyle: string;
  };
}

export interface PageObjectInfo {
  name: string;
  path: string;
  className: string;
  selectors: string[];
  methods: string[];
}

// ============ Generation ============

export interface GenerateAutomationRequest {
  testCases: string;
  testCaseFormat: 'gherkin' | 'traditional';
  testCaseSourceId?: string;
  tokenId: string;
  repoUrl: string;
  baseBranch: string;
  featureBranch: string;
  createNewBranch: boolean;
  screenshots: File[];
  useTestDataAgent: boolean;
}

export interface GenerationResult {
  requestId: string;
  success: boolean;
  files: GeneratedFile[];
  validation: ValidationResult;
  testCount: number;
  tokensUsed: number;
  generationTimeMs: number;
}

export interface GeneratedFile {
  path: string;
  content: string;
  changeType: 'new' | 'modified';
  description: string;
}

export interface ValidationResult {
  passed: boolean;
  typescript: ValidationCheck;
  eslint: ValidationCheck;
  imports: ValidationCheck;
}

export interface ValidationCheck {
  passed: boolean;
  errors: ValidationError[];
}

export interface ValidationError {
  file: string;
  line: number;
  column: number;
  message: string;
  severity: 'error' | 'warning';
}

// ============ Pull Request ============

export interface CreatePRRequest {
  requestId: string;
}

export interface PullRequestInfo {
  created: boolean;
  url?: string;
  number?: number;
  branch: string;
  baseBranch: string;
  error?: string;
}

// ============ History ============

export interface HistoryEntry {
  id: string;
  createdAt: string;
  title: string;
  repoUrl: string;
  repoName: string;
  branch: string;
  testCount: number;
  fileCount: number;
  status: 'pr_created' | 'zip_downloaded' | 'failed';
  prUrl?: string;
  prNumber?: number;
  tokensUsed: number;
}

export interface HistoryFilters {
  search: string;
  repository: string | null;
  dateRange: 'last_7_days' | 'last_30_days' | 'last_90_days' | 'all';
}

export interface HistorySummary {
  totalScripts: number;
  totalTests: number;
  prSuccessRate: number;
  totalTokens: number;
}

// ============ Scaffold ============

export interface ScaffoldRequest {
  projectName: string;
  baseUrl: string;
  packageManager: 'npm' | 'yarn' | 'pnpm';
  includeCI: boolean;
  includeSampleTests: boolean;
  includeDocker: boolean;
  tokenId: string;
  repoUrl: string;
}

export interface ScaffoldResult {
  success: boolean;
  repoUrl?: string;
  error?: string;
}
```

---

## Zod Validation Schemas

```typescript
// src/lib/automation/validation.ts

import { z } from 'zod';

export const addTokenSchema = z.object({
  name: z
    .string()
    .min(1, 'Token name is required')
    .max(50, 'Token name must be less than 50 characters')
    .regex(/^[a-zA-Z0-9-_]+$/, 'Only letters, numbers, hyphens, and underscores'),
  token: z
    .string()
    .min(1, 'Token is required')
    .regex(/^ghp_[a-zA-Z0-9]{36,}$/, 'Invalid GitHub token format'),
});

export const generateAutomationSchema = z.object({
  testCases: z.string().min(20, 'Test cases must be at least 20 characters'),
  testCaseFormat: z.enum(['gherkin', 'traditional']),
  tokenId: z.string().min(1, 'Please select a GitHub token'),
  repoUrl: z.string().min(1, 'Please select a repository').url('Invalid URL'),
  baseBranch: z.string().min(1, 'Please select a branch'),
  featureBranch: z.string().min(1, 'Branch name is required'),
  useTestDataAgent: z.boolean(),
});

export const scaffoldSchema = z.object({
  projectName: z
    .string()
    .min(1, 'Project name is required')
    .regex(/^[a-z0-9-]+$/, 'Only lowercase letters, numbers, and hyphens'),
  baseUrl: z.string().min(1, 'Base URL is required').url('Invalid URL'),
  packageManager: z.enum(['npm', 'yarn', 'pnpm']),
  includeCI: z.boolean(),
  includeSampleTests: z.boolean(),
  includeDocker: z.boolean(),
  tokenId: z.string().min(1, 'Please select a GitHub token'),
  repoUrl: z.string().regex(/^https:\/\/github\.com\/[^/]+\/[^/]+$/, 'Invalid repo URL'),
});
```

---

## React Hooks

### useGitHubTokens

```typescript
// src/hooks/automation/useGitHubTokens.ts

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';

export function useGitHubTokens() {
  const queryClient = useQueryClient();

  const tokensQuery = useQuery({
    queryKey: ['github-tokens'],
    queryFn: () => fetch('/api/github/tokens').then(res => res.json()),
  });

  const addTokenMutation = useMutation({
    mutationFn: (data: AddTokenRequest) =>
      fetch('/api/github/tokens', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      }).then(res => res.json()),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['github-tokens'] });
    },
  });

  const deleteTokenMutation = useMutation({
    mutationFn: (tokenId: string) =>
      fetch(`/api/github/tokens/${tokenId}`, { method: 'DELETE' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['github-tokens'] });
    },
  });

  return {
    tokens: tokensQuery.data?.tokens ?? [],
    isLoading: tokensQuery.isLoading,
    addToken: addTokenMutation.mutate,
    isAddingToken: addTokenMutation.isPending,
    deleteToken: deleteTokenMutation.mutate,
  };
}
```

### useGenerateAutomation

```typescript
// src/hooks/automation/useGenerateAutomation.ts

import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';

export function useGenerateAutomation() {
  const [progress, setProgress] = useState<GenerationStatus | null>(null);

  const mutation = useMutation({
    mutationFn: async (request: GenerateAutomationRequest) => {
      const formData = new FormData();
      formData.append('data', JSON.stringify(request));
      request.screenshots.forEach((file, i) => {
        formData.append(`screenshot_${i}`, file);
      });

      const response = await fetch('/api/automation/generate', {
        method: 'POST',
        body: formData,
      });

      return response.json();
    },
  });

  return {
    generate: mutation.mutate,
    result: mutation.data,
    isGenerating: mutation.isPending,
    error: mutation.error,
    progress,
    reset: mutation.reset,
  };
}
```

---

## Zustand Store

```typescript
// src/stores/automationStore.ts

import { create } from 'zustand';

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
  currentStep: 'input' | 'generating' | 'results' | 'pr_created' | 'pr_failed';
  selectedFilePreview: string | null;

  // Results
  generationResult: GenerationResult | null;
  prInfo: PullRequestInfo | null;

  // Actions
  setTestCases: (value: string) => void;
  setTokenId: (id: string | null) => void;
  setRepoUrl: (url: string | null) => void;
  setBaseBranch: (branch: string | null) => void;
  setFeatureBranch: (branch: string) => void;
  addScreenshot: (file: File) => void;
  removeScreenshot: (index: number) => void;
  setCurrentStep: (step: AutomationState['currentStep']) => void;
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
  screenshots: [],
  useTestDataAgent: true,
  currentStep: 'input' as const,
  selectedFilePreview: null,
  generationResult: null,
  prInfo: null,
};

export const useAutomationStore = create<AutomationState>((set) => ({
  ...initialState,

  setTestCases: (value) => set({ testCases: value }),
  setTokenId: (id) => set({ tokenId: id, repoUrl: null, baseBranch: null }),
  setRepoUrl: (url) => set({ repoUrl: url, baseBranch: null }),
  setBaseBranch: (branch) => set({ baseBranch: branch }),
  setFeatureBranch: (branch) => set({ featureBranch: branch }),
  addScreenshot: (file) =>
    set((state) => ({ screenshots: [...state.screenshots, file] })),
  removeScreenshot: (index) =>
    set((state) => ({
      screenshots: state.screenshots.filter((_, i) => i !== index),
    })),
  setCurrentStep: (step) => set({ currentStep: step }),
  setGenerationResult: (result) => set({ generationResult: result }),
  setPRInfo: (info) => set({ prInfo: info }),
  reset: () => set(initialState),
}));
```

---

## API Routes (BFF)

### API Client Setup

```typescript
// src/lib/api.ts

import { QueryClient } from '@tanstack/react-query';

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      refetchOnWindowFocus: false,
    },
  },
});

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8095';

export async function apiClient<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.statusText}`);
  }

  return response.json();
}
```

### Token Routes

```typescript
// src/app/api/github/tokens/route.ts

import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8095';

export async function GET() {
  const response = await fetch(`${BACKEND_URL}/api/tokens`);
  const data = await response.json();
  return NextResponse.json(data);
}

export async function POST(request: NextRequest) {
  const body = await request.json();
  const response = await fetch(`${BACKEND_URL}/api/tokens`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  return NextResponse.json(data);
}
```

---

## Dummy Data

```typescript
// src/lib/automation/dummy-data.ts

import { GitHubToken, Repository, Branch, RepoAnalysis, GenerationResult, HistoryEntry } from './types';

export const DUMMY_TOKENS: GitHubToken[] = [
  {
    id: 'token-1',
    name: 'acme-work-token',
    scopes: ['repo'],
    createdAt: '2024-12-20T10:00:00Z',
    lastUsedAt: '2024-12-24T12:30:00Z',
  },
  {
    id: 'token-2',
    name: 'personal-github',
    scopes: ['repo'],
    createdAt: '2024-12-15T09:00:00Z',
    lastUsedAt: '2024-12-19T14:00:00Z',
  },
];

export const DUMMY_REPOSITORIES: Repository[] = [
  {
    url: 'https://github.com/acme/e2e-tests',
    name: 'e2e-tests',
    fullName: 'acme/e2e-tests',
    defaultBranch: 'main',
    hasCachedAnalysis: true,
  },
  {
    url: 'https://github.com/acme/api-tests',
    name: 'api-tests',
    fullName: 'acme/api-tests',
    defaultBranch: 'main',
    hasCachedAnalysis: false,
  },
];

export const DUMMY_BRANCHES: Branch[] = [
  { name: 'main', commitSha: 'abc123', isDefault: true, hasCachedAnalysis: true },
  { name: 'develop', commitSha: 'def456', isDefault: false, hasCachedAnalysis: true },
  { name: 'feature/checkout', commitSha: 'ghi789', isDefault: false, hasCachedAnalysis: false },
];

export const DUMMY_REPO_ANALYSIS: RepoAnalysis = {
  repoUrl: 'https://github.com/acme/e2e-tests',
  branch: 'develop',
  commitSha: 'def456',
  analyzedAt: '2024-12-24T10:00:00Z',
  fromCache: true,
  framework: 'playwright',
  language: 'typescript',
  structure: {
    pagesDir: 'src/pages',
    testsDir: 'tests',
    fixturesDir: 'src/fixtures',
  },
  pageObjects: [
    {
      name: 'LoginPage',
      path: 'src/pages/LoginPage.ts',
      className: 'LoginPage',
      selectors: ['emailInput', 'passwordInput', 'submitButton'],
      methods: ['login', 'getErrorMessage'],
    },
    {
      name: 'CartPage',
      path: 'src/pages/CartPage.ts',
      className: 'CartPage',
      selectors: ['cartItems', 'cartTotal', 'checkoutButton'],
      methods: ['addItem', 'removeItem', 'getTotal'],
    },
  ],
  conventions: {
    selectorStrategy: 'data-testid',
    pageObjectPattern: 'readonly',
    importStyle: 'relative',
  },
};

export const DUMMY_GENERATION_RESULT: GenerationResult = {
  requestId: 'gen-123',
  success: true,
  files: [
    {
      path: 'src/pages/CartPage.ts',
      changeType: 'modified',
      description: 'Added coupon selectors and methods',
      content: '// Generated code...',
    },
    {
      path: 'tests/cart/apply-coupon.spec.ts',
      changeType: 'new',
      description: '2 test cases',
      content: '// Generated code...',
    },
  ],
  validation: {
    passed: true,
    typescript: { passed: true, errors: [] },
    eslint: { passed: true, errors: [] },
    imports: { passed: true, errors: [] },
  },
  testCount: 2,
  tokensUsed: 3240,
  generationTimeMs: 12500,
};

export const DUMMY_HISTORY: HistoryEntry[] = [
  {
    id: 'hist-1',
    createdAt: '2024-12-24T14:30:00Z',
    title: 'Apply Coupon Feature',
    repoUrl: 'https://github.com/acme/e2e-tests',
    repoName: 'acme/e2e-tests',
    branch: 'test/apply-coupon',
    testCount: 2,
    fileCount: 3,
    status: 'pr_created',
    prUrl: 'https://github.com/acme/e2e-tests/pull/142',
    prNumber: 142,
    tokensUsed: 3240,
  },
  {
    id: 'hist-2',
    createdAt: '2024-12-23T16:45:00Z',
    title: 'Product Search',
    repoUrl: 'https://github.com/acme/e2e-tests',
    repoName: 'acme/e2e-tests',
    branch: 'test/product-search',
    testCount: 4,
    fileCount: 2,
    status: 'zip_downloaded',
    tokensUsed: 2450,
  },
];
```

---

## Environment Configuration

```bash
# .env.local

# Backend API
NEXT_PUBLIC_API_URL=http://localhost:8095
BACKEND_URL=http://localhost:8095

# Feature flags
NEXT_PUBLIC_USE_DUMMY_DATA=false
```

---

## Dependencies

```json
{
  "dependencies": {
    "next": "^14.0.0",
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "@tanstack/react-query": "^5.0.0",
    "zustand": "^4.4.0",
    "react-hook-form": "^7.48.0",
    "@hookform/resolvers": "^3.3.0",
    "zod": "^3.22.0",
    "lucide-react": "^0.294.0",
    "react-dropzone": "^14.2.0",
    "react-syntax-highlighter": "^15.5.0",
    "tailwindcss": "^3.3.0",
    "clsx": "^2.0.0",
    "tailwind-merge": "^2.0.0"
  },
  "devDependencies": {
    "typescript": "^5.0.0",
    "@types/react": "^18.2.0",
    "@types/node": "^20.0.0",
    "autoprefixer": "^10.4.0",
    "postcss": "^8.4.0"
  }
}
```

---

## Merge Considerations

### Files to Move

When merging into qa-platform frontend:

```bash
# Pages
src/app/automation/         → qa-platform/frontend/src/app/automation/
src/app/settings/github-tokens/ → qa-platform/frontend/src/app/settings/github-tokens/

# Components
src/components/automation/  → qa-platform/frontend/src/components/automation/

# Hooks
src/hooks/automation/       → qa-platform/frontend/src/hooks/automation/

# Stores
src/stores/automationStore.ts → qa-platform/frontend/src/stores/

# Lib
src/lib/automation/         → qa-platform/frontend/src/lib/automation/
```

### Potential Conflicts

Review these for deduplication:

| This Project | QA Platform | Resolution |
|--------------|-------------|------------|
| `components/ui/Button.tsx` | `components/ui/Button.tsx` | Use qa-platform's |
| `components/ui/Modal.tsx` | `components/ui/Modal.tsx` | Use qa-platform's |
| `hooks/useToast.ts` | `hooks/useToast.ts` | Use qa-platform's |
| `lib/api.ts` | `lib/api.ts` | Merge configurations |

### Import Path Updates

After merge, update imports:

```typescript
// Before (standalone)
import { Button } from '@/components/ui/Button';

// After (qa-platform) - if using shared components
import { Button } from '@/components/ui/Button';  // Same, but now shared
```

### Layout Integration

Remove standalone `Header.tsx` and integrate with qa-platform's existing navigation:

```typescript
// Add to qa-platform's navigation
{
  name: 'Automation',
  href: '/automation',
  icon: Wand2,
}
```

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Token add form | Validates before submit |
| Repo/branch load | < 2s |
| Generation progress | Updates every 2-3s |
| File preview | Syntax highlighting visible |
| PR creation feedback | < 5s after click |
| History page load | < 1s |
