import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: 'tests',
  use: { baseURL: 'http://localhost:4173' },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile', use: { ...devices['Pixel 7'] } },
  ],
  webServer: {
    command: 'python3 -m http.server 4173 --directory app',
    url: 'http://localhost:4173',
    reuseExistingServer: !process.env.CI,
  },
  reporter: [['list'], ['junit', { outputFile: 'test-results/junit.xml' }]],
});
