// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { defineConfig, devices } from '@playwright/test'
import { fileURLToPath } from 'node:url'

/**
 * Smoke and screenshot suites. By default they run against the in-app mock backend
 * (VITE_TT_ROBOTICS_MOCK=1 dev server on 5719, or TT_ROBOTICS_E2E_PORT). Set TT_ROBOTICS_E2E_BASE (for example http://127.0.0.1:8710
 * for the built app on the real stack, or http://127.0.0.1:5710 for the dev server) to run the
 * same tests against the real backend.
 */
const real = process.env.TT_ROBOTICS_E2E_BASE
// Each worktree's mock dev server needs its own port (ui 5719, qa 5729, …): TT_ROBOTICS_E2E_PORT picks it.
const port = Number(process.env.TT_ROBOTICS_E2E_PORT ?? 5719)
const base = real ?? `http://127.0.0.1:${port}`
const media = fileURLToPath(new URL('./e2e/.media/', import.meta.url))

export default defineConfig({
  testDir: './e2e',
  timeout: real ? 120_000 : 60_000,
  expect: { timeout: real ? 20_000 : 10_000 },
  fullyParallel: false,
  workers: 2,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  globalSetup: './e2e/global-setup.ts',
  use: {
    baseURL: base,
    trace: 'retain-on-failure',
    viewport: { width: 1440, height: 900 },
    launchOptions: {
      args: [
        '--enable-unsafe-swiftshader',
        '--use-fake-device-for-media-stream',
        '--use-fake-ui-for-media-stream',
        `--use-file-for-fake-video-capture=${media}capture.mjpeg`,
        `--use-file-for-fake-audio-capture=${media}answer.wav`,
        '--autoplay-policy=no-user-gesture-required',
      ],
    },
    permissions: ['camera', 'microphone'],
  },
  projects: [
    // learn and exchange have their own configs (e2e/*.config.ts) and run against the real stack;
    // flows.spec.ts is the SPEC section 9 suite for the real stack (scripts/e2e/ui.sh), so the mock run skips it
    { name: 'smoke', testIgnore: real ? /(screenshots|learn|exchange)\.spec\.ts/ : /(screenshots|learn|exchange|flows)\.spec\.ts/, use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } },
    { name: 'screenshots', testMatch: /screenshots\.spec\.ts/, use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } },
  ],
  webServer: real
    ? undefined
    : {
        command: `npx vite --port ${port} --strictPort`,
        env: { VITE_TT_ROBOTICS_MOCK: '1' },
        url: base,
        // A server already on the port may be another worktree's, and the run would test its code: by
        // default the run fails instead. TT_ROBOTICS_E2E_REUSE=1 reuses one you started from this worktree.
        reuseExistingServer: process.env.TT_ROBOTICS_E2E_REUSE === '1',
        timeout: 60_000,
      },
})
