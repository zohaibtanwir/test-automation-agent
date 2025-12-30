"""Project templates for scaffolding Playwright projects."""

from dataclasses import dataclass


@dataclass
class ProjectTemplates:
    """Templates for generating Playwright project files."""

    @staticmethod
    def package_json(project_name: str, package_manager: str) -> str:
        """Generate package.json content."""
        return f'''{{
  "name": "{project_name}",
  "version": "1.0.0",
  "description": "Playwright E2E test automation project",
  "scripts": {{
    "test": "playwright test",
    "test:headed": "playwright test --headed",
    "test:ui": "playwright test --ui",
    "test:debug": "playwright test --debug",
    "test:report": "playwright show-report",
    "lint": "eslint src tests --ext .ts",
    "lint:fix": "eslint src tests --ext .ts --fix",
    "format": "prettier --write src tests"
  }},
  "devDependencies": {{
    "@playwright/test": "^1.49.0",
    "@types/node": "^22.10.0",
    "typescript": "^5.7.0",
    "eslint": "^9.17.0",
    "@typescript-eslint/eslint-plugin": "^8.18.0",
    "@typescript-eslint/parser": "^8.18.0",
    "prettier": "^3.4.0"
  }},
  "engines": {{
    "node": ">=18"
  }}
}}
'''

    @staticmethod
    def playwright_config(base_url: str) -> str:
        """Generate playwright.config.ts content."""
        return f'''import {{ defineConfig, devices }} from '@playwright/test';

export default defineConfig({{
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: [
    ['html'],
    ['list'],
    ...(process.env.CI ? [['github'] as const] : []),
  ],
  use: {{
    baseURL: '{base_url}',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  }},
  projects: [
    {{
      name: 'chromium',
      use: {{ ...devices['Desktop Chrome'] }},
    }},
    {{
      name: 'firefox',
      use: {{ ...devices['Desktop Firefox'] }},
    }},
    {{
      name: 'webkit',
      use: {{ ...devices['Desktop Safari'] }},
    }},
  ],
}});
'''

    @staticmethod
    def tsconfig() -> str:
        """Generate tsconfig.json content."""
        return '''{
  "compilerOptions": {
    "target": "ES2022",
    "module": "NodeNext",
    "moduleResolution": "NodeNext",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "outDir": "./dist",
    "rootDir": ".",
    "declaration": true,
    "resolveJsonModule": true,
    "baseUrl": ".",
    "paths": {
      "@pages/*": ["src/pages/*"],
      "@fixtures/*": ["src/fixtures/*"],
      "@utils/*": ["src/utils/*"]
    }
  },
  "include": ["src/**/*", "tests/**/*"],
  "exclude": ["node_modules", "dist", "playwright-report", "test-results"]
}
'''

    @staticmethod
    def eslint_config() -> str:
        """Generate eslint.config.mjs content."""
        return '''import tseslint from '@typescript-eslint/eslint-plugin';
import tsparser from '@typescript-eslint/parser';

export default [
  {
    files: ['**/*.ts'],
    languageOptions: {
      parser: tsparser,
      parserOptions: {
        ecmaVersion: 'latest',
        sourceType: 'module',
      },
    },
    plugins: {
      '@typescript-eslint': tseslint,
    },
    rules: {
      '@typescript-eslint/no-unused-vars': 'error',
      '@typescript-eslint/explicit-function-return-type': 'warn',
      '@typescript-eslint/no-explicit-any': 'warn',
    },
  },
  {
    ignores: ['node_modules/', 'dist/', 'playwright-report/', 'test-results/'],
  },
];
'''

    @staticmethod
    def prettier_config() -> str:
        """Generate .prettierrc content."""
        return '''{
  "semi": true,
  "trailingComma": "es5",
  "singleQuote": true,
  "printWidth": 100,
  "tabWidth": 2
}
'''

    @staticmethod
    def gitignore() -> str:
        """Generate .gitignore content."""
        return '''# Dependencies
node_modules/

# Build
dist/

# Playwright
playwright-report/
playwright/.cache/
test-results/

# IDE
.idea/
.vscode/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Environment
.env
.env.local

# Logs
*.log
npm-debug.log*
'''

    @staticmethod
    def readme(project_name: str, base_url: str) -> str:
        """Generate README.md content."""
        return f'''# {project_name}

Playwright E2E test automation project.

## Setup

```bash
npm install
npx playwright install
```

## Running Tests

```bash
# Run all tests
npm test

# Run tests in headed mode
npm run test:headed

# Run tests with UI
npm run test:ui

# Debug tests
npm run test:debug
```

## Project Structure

```
{project_name}/
├── src/
│   ├── pages/           # Page Object classes
│   ├── fixtures/        # Test fixtures
│   └── utils/           # Utility functions
├── tests/               # Test specifications
├── playwright.config.ts # Playwright configuration
└── package.json
```

## Configuration

- Base URL: `{base_url}`
- Browsers: Chromium, Firefox, WebKit

## Reports

After running tests, view the HTML report:

```bash
npm run test:report
```
'''

    @staticmethod
    def base_page() -> str:
        """Generate BasePage class."""
        return '''import { Page, Locator } from '@playwright/test';

/**
 * Base page class with common functionality for all page objects.
 */
export abstract class BasePage {
  readonly page: Page;

  constructor(page: Page) {
    this.page = page;
  }

  /**
   * Navigate to the page URL.
   */
  abstract goto(): Promise<void>;

  /**
   * Wait for the page to be fully loaded.
   */
  async waitForLoad(): Promise<void> {
    await this.page.waitForLoadState('networkidle');
  }

  /**
   * Get element by data-testid attribute.
   */
  protected getByTestId(testId: string): Locator {
    return this.page.getByTestId(testId);
  }

  /**
   * Take a screenshot with a descriptive name.
   */
  async takeScreenshot(name: string): Promise<void> {
    await this.page.screenshot({ path: `screenshots/${name}.png` });
  }
}
'''

    @staticmethod
    def sample_login_page(base_url: str) -> str:
        """Generate sample LoginPage class."""
        return '''import { Page, Locator, expect } from '@playwright/test';
import { BasePage } from './BasePage';

/**
 * Login page object for authentication flows.
 */
export class LoginPage extends BasePage {
  // Locators
  readonly usernameInput: Locator;
  readonly passwordInput: Locator;
  readonly loginButton: Locator;
  readonly errorMessage: Locator;

  constructor(page: Page) {
    super(page);
    this.usernameInput = page.getByTestId('username');
    this.passwordInput = page.getByTestId('password');
    this.loginButton = page.getByTestId('login-button');
    this.errorMessage = page.getByTestId('error-message');
  }

  async goto(): Promise<void> {
    await this.page.goto('/login');
    await this.waitForLoad();
  }

  /**
   * Fill in login credentials.
   */
  async fillCredentials(username: string, password: string): Promise<void> {
    await this.usernameInput.fill(username);
    await this.passwordInput.fill(password);
  }

  /**
   * Click the login button.
   */
  async clickLogin(): Promise<void> {
    await this.loginButton.click();
  }

  /**
   * Perform complete login flow.
   */
  async login(username: string, password: string): Promise<void> {
    await this.fillCredentials(username, password);
    await this.clickLogin();
  }

  /**
   * Assert error message is displayed.
   */
  async expectError(message: string): Promise<void> {
    await expect(this.errorMessage).toBeVisible();
    await expect(this.errorMessage).toContainText(message);
  }
}
'''

    @staticmethod
    def sample_home_page() -> str:
        """Generate sample HomePage class."""
        return '''import { Page, Locator, expect } from '@playwright/test';
import { BasePage } from './BasePage';

/**
 * Home page object for the main landing page.
 */
export class HomePage extends BasePage {
  // Locators
  readonly heading: Locator;
  readonly navigationMenu: Locator;
  readonly searchInput: Locator;
  readonly userMenu: Locator;

  constructor(page: Page) {
    super(page);
    this.heading = page.getByRole('heading', { level: 1 });
    this.navigationMenu = page.getByRole('navigation');
    this.searchInput = page.getByPlaceholder('Search');
    this.userMenu = page.getByTestId('user-menu');
  }

  async goto(): Promise<void> {
    await this.page.goto('/');
    await this.waitForLoad();
  }

  /**
   * Search for a term.
   */
  async search(term: string): Promise<void> {
    await this.searchInput.fill(term);
    await this.searchInput.press('Enter');
  }

  /**
   * Assert the page heading.
   */
  async expectHeading(text: string): Promise<void> {
    await expect(this.heading).toContainText(text);
  }

  /**
   * Check if user is logged in.
   */
  async isUserLoggedIn(): Promise<boolean> {
    return await this.userMenu.isVisible();
  }
}
'''

    @staticmethod
    def pages_index() -> str:
        """Generate pages index file."""
        return '''export { BasePage } from './BasePage';
export { LoginPage } from './LoginPage';
export { HomePage } from './HomePage';
'''

    @staticmethod
    def auth_fixture() -> str:
        """Generate authentication fixture."""
        return '''import { test as base } from '@playwright/test';
import { LoginPage } from '@pages/LoginPage';
import { HomePage } from '@pages/HomePage';

/**
 * Extended test fixtures with page objects.
 */
export const test = base.extend<{
  loginPage: LoginPage;
  homePage: HomePage;
}>({
  loginPage: async ({ page }, use) => {
    const loginPage = new LoginPage(page);
    await use(loginPage);
  },
  homePage: async ({ page }, use) => {
    const homePage = new HomePage(page);
    await use(homePage);
  },
});

export { expect } from '@playwright/test';
'''

    @staticmethod
    def sample_login_test() -> str:
        """Generate sample login test."""
        return '''import { test, expect } from '../src/fixtures/auth.fixture';

test.describe('Login functionality', () => {
  test.beforeEach(async ({ loginPage }) => {
    await loginPage.goto();
  });

  test('should display login form', async ({ loginPage }) => {
    await expect(loginPage.usernameInput).toBeVisible();
    await expect(loginPage.passwordInput).toBeVisible();
    await expect(loginPage.loginButton).toBeVisible();
  });

  test('should show error for invalid credentials', async ({ loginPage }) => {
    await loginPage.login('invalid@example.com', 'wrongpassword');
    await loginPage.expectError('Invalid credentials');
  });

  test('should login successfully with valid credentials', async ({ loginPage, page }) => {
    await loginPage.login('user@example.com', 'password123');
    // After successful login, should redirect to home
    await expect(page).toHaveURL('/');
  });
});
'''

    @staticmethod
    def sample_home_test() -> str:
        """Generate sample home page test."""
        return '''import { test, expect } from '../src/fixtures/auth.fixture';

test.describe('Home page', () => {
  test.beforeEach(async ({ homePage }) => {
    await homePage.goto();
  });

  test('should display main heading', async ({ homePage }) => {
    await expect(homePage.heading).toBeVisible();
  });

  test('should have navigation menu', async ({ homePage }) => {
    await expect(homePage.navigationMenu).toBeVisible();
  });

  test('should allow searching', async ({ homePage, page }) => {
    await homePage.search('test query');
    await expect(page).toHaveURL(/search/);
  });
});
'''

    @staticmethod
    def github_actions_workflow(package_manager: str) -> str:
        """Generate GitHub Actions CI workflow."""
        install_cmd = {
            "npm": "npm ci",
            "yarn": "yarn install --frozen-lockfile",
            "pnpm": "pnpm install --frozen-lockfile",
        }.get(package_manager, "npm ci")

        return f'''name: Playwright Tests

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    timeout-minutes: 60
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-node@v4
        with:
          node-version: 20
          cache: '{package_manager}'

      - name: Install dependencies
        run: {install_cmd}

      - name: Install Playwright Browsers
        run: npx playwright install --with-deps

      - name: Run Playwright tests
        run: npx playwright test

      - uses: actions/upload-artifact@v4
        if: ${{{{ !cancelled() }}}}
        with:
          name: playwright-report
          path: playwright-report/
          retention-days: 30
'''

    @staticmethod
    def dockerfile() -> str:
        """Generate Dockerfile for running tests."""
        return '''FROM mcr.microsoft.com/playwright:v1.49.0-noble

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci

# Copy source code
COPY . .

# Run tests
CMD ["npx", "playwright", "test"]
'''

    @staticmethod
    def docker_compose() -> str:
        """Generate docker-compose.yml."""
        return '''version: '3.8'

services:
  playwright:
    build: .
    volumes:
      - ./playwright-report:/app/playwright-report
      - ./test-results:/app/test-results
    environment:
      - CI=true
'''
