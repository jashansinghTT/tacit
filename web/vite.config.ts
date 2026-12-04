// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { readFileSync, rmSync } from 'node:fs'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const backend = process.env.TT_ROBOTICS_BACKEND ?? 'http://127.0.0.1:8710'
const mock = process.env.VITE_TT_ROBOTICS_MOCK === '1'

/** The real build ships without the mock-mode media in public/mock. */
function stripMockMedia(): Plugin {
  let outDir = 'dist'
  return {
    name: 'tt-robotics-strip-mock-media',
    apply: 'build',
    configResolved(c) {
      outDir = c.build.outDir
    },
    closeBundle() {
      if (!mock) rmSync(fileURLToPath(new URL(`${outDir}/mock`, `file://${process.cwd()}/`)), { recursive: true, force: true })
    },
  }
}

/** The third-party notices ship with the app as /notices.txt, linked from Settings → About. */
function notices(): Plugin {
  const file = fileURLToPath(new URL('./THIRD_PARTY_NOTICES.md', import.meta.url))
  return {
    name: 'tt-robotics-notices',
    configureServer(server) {
      server.middlewares.use('/notices.txt', (_req, res) => {
        res.setHeader('Content-Type', 'text/plain; charset=utf-8')
        res.end(readFileSync(file, 'utf8'))
      })
    },
    generateBundle() {
      this.emitFile({ type: 'asset', fileName: 'notices.txt', source: readFileSync(file, 'utf8') })
    },
  }
}

export default defineConfig({
  plugins: [react(), tailwindcss(), stripMockMedia(), notices()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  // Scan every source file at startup. Otherwise Vite finds each Vesper entry point the first time a
  // lazy route imports it, re-optimises and reloads the page mid-test.
  optimizeDeps: { entries: ['index.html', 'src/**/*.{ts,tsx}'] },
  server: {
    port: 5710,
    strictPort: true,
    host: '127.0.0.1',
    proxy: {
      '/api': { target: backend, changeOrigin: true },
      '/media': { target: backend, changeOrigin: true },
      '/sim': { target: backend, changeOrigin: true },
      '/ws': { target: backend, changeOrigin: true, ws: true },
    },
  },
  preview: { port: 5711, strictPort: true, host: '127.0.0.1' },
  build: {
    outDir: 'dist',
    chunkSizeWarningLimit: 1800,
    rollupOptions: {
      output: {
        // Assign packages precisely. A static list let Rollup park shared dependencies (scheduler,
        // clsx) in the three chunk, which made every first load preload it.
        manualChunks(id) {
          // Vite's preload helper and the CommonJS interop helpers are used by every lazy route
          if (id.includes('vite/preload-helper') || id.includes('commonjsHelpers')) return 'vendor'
          if (!id.includes('node_modules')) return undefined
          if (/node_modules\/(three|@react-three|three-stdlib|troika-[^/]+|camera-controls|maath|meshline|stats-gl|@monogrid)\//.test(id)) return 'three'
          // small helpers several chunks share (babel runtime, clsx, prop-types, react-is) live in vendor too
          if (/node_modules\/(react|react-dom|react-is|scheduler|react-router|react-router-dom|@remix-run|@tanstack|zustand|framer-motion|motion-dom|motion-utils|@babel\/runtime|clsx|prop-types|use-sync-external-store|tiny-invariant|eventemitter3)\//.test(id)) return 'vendor'
          return undefined
        },
      },
    },
  },
})
