// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { defineConfig, mergeConfig } from 'vitest/config'
import viteConfig from './vite.config'

// Unit tests for the pure helpers and hooks (`npm test`). Playwright owns e2e/*.spec.ts.
export default mergeConfig(
  viteConfig,
  defineConfig({
    test: { include: ['src/**/*.test.{ts,tsx}'], environment: 'jsdom' },
  }),
)
