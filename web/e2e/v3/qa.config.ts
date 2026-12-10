// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { defineConfig, devices } from '@playwright/test'
import { homedir } from 'node:os'

/**
 * QA's v3 browser suite: each Robotics page's main task on the real app and the real models (read-only: it opens
 * Serve and Stop but never presses their start button), axe in light and dark, no console errors. Files end in
 * `.qa.ts`, so the default `smoke` project never collects them.
 *
 *   QA_URL=http://127.0.0.1:8760 npx playwright test -c e2e/v3/qa.config.ts
 *
 * Output (screenshots, traces, the JSON report) goes to $QA_EVIDENCE/pw/<run>/, never into the repository.
 */
process.env.QA_RUN_STAMP ??= new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z')
const evidence = process.env.QA_EVIDENCE ?? `${homedir()}/.local/state/tt-robotics-qa`
const runDir = `${evidence}/pw/${process.env.QA_RUN_STAMP}-v3`
process.env.QA_RUN_DIR ??= runDir

const desktop = { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } }

export default defineConfig({
  testDir: '.',
  testMatch: /\.qa\.ts$/,
  outputDir: `${runDir}/test-results`,
  timeout: 120_000,
  expect: { timeout: 20_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list'], ['json', { outputFile: `${runDir}/results.json` }]],
  use: { baseURL: process.env.QA_URL ?? 'http://127.0.0.1:8710', trace: 'retain-on-failure', screenshot: 'only-on-failure' },
  projects: [
    { name: 'light', use: { ...desktop, colorScheme: 'light' }, metadata: { theme: 'light' } },
    { name: 'dark', use: { ...desktop, colorScheme: 'dark' }, metadata: { theme: 'dark' } },
  ],
})
