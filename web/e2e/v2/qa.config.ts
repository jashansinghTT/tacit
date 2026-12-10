// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { defineConfig, devices } from '@playwright/test'
import { fileURLToPath } from 'node:url'

/**
 * QA's v2 browser suite: the "Done means" UI checks and the design rubric's mechanical checks, in light
 * and dark. Files end in `.qa.ts` so the default `smoke` project never collects them.
 *
 *   TT_ROBOTICS_E2E_BASE=http://127.0.0.1:8710 npx playwright test -c e2e/v2/qa.config.ts   # the real stack
 *   QA_MOCK=1 npx playwright test -c e2e/v2/qa.config.ts                              # the mock, on :5729
 *   QA_MOCK=1 QA_WEB_DIR=<a worktree>/web npx playwright test -c e2e/v2/qa.config.ts   # review a branch
 *
 * Output (screenshots, traces, the JSON report) goes to $QA_EVIDENCE/pw/<run>/ (default: this checkout's
 * .orchestration/v2/evidence/qa), never into the app's source.
 */
process.env.QA_RUN_STAMP ??= new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z')
const repo = fileURLToPath(new URL('../../../', import.meta.url))   // web/e2e/v2/ -> the checkout's root
const evidence = process.env.QA_EVIDENCE ?? `${repo}.orchestration/v2/evidence/qa`
const runDir = `${evidence}/pw/${process.env.QA_RUN_STAMP}-${process.env.QA_MOCK ? 'mock' : 'real'}`
process.env.QA_RUN_DIR ??= runDir

const mockPort = Number(process.env.QA_PORT ?? 5729)
const base = process.env.TT_ROBOTICS_E2E_BASE ?? (process.env.QA_MOCK ? `http://127.0.0.1:${mockPort}` : 'http://127.0.0.1:8710')
const webDir = process.env.QA_WEB_DIR ?? fileURLToPath(new URL('../../', import.meta.url))

const desktop = { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } }

export default defineConfig({
  testDir: '.',
  testMatch: /\.qa\.ts$/,
  outputDir: `${runDir}/test-results`,
  timeout: process.env.QA_MOCK ? 60_000 : 180_000,
  expect: { timeout: process.env.QA_MOCK ? 10_000 : 20_000 },
  fullyParallel: false,
  workers: 2,
  retries: 0,
  reporter: [['list'], ['json', { outputFile: `${runDir}/results.json` }]],
  use: { baseURL: base, trace: 'retain-on-failure', screenshot: 'only-on-failure' },
  projects: [
    { name: 'light', use: { ...desktop, colorScheme: 'light' }, metadata: { theme: 'light' } },
    { name: 'dark', use: { ...desktop, colorScheme: 'dark' }, metadata: { theme: 'dark' } },
  ],
  webServer: process.env.QA_MOCK
    ? {
        command: `npx vite --port ${mockPort} --strictPort`,
        cwd: webDir,
        env: { VITE_TT_ROBOTICS_MOCK: '1' },
        url: base,
        reuseExistingServer: true,
        timeout: 90_000,
      }
    : undefined,
})
