// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { execFileSync } from 'node:child_process'
import { existsSync, globSync, mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { chromium, type FullConfig } from '@playwright/test'

/**
 * Fake camera and microphone inputs for Chromium, generated from the mock sample clip; then a warm
 * Vite dev server, so no test is the first to load a lazy page.
 */
export default async function globalSetup(config: FullConfig) {
  makeMedia()
  await warmLazyModules(config)
}

function makeMedia() {
  const dir = fileURLToPath(new URL('./.media/', import.meta.url))
  mkdirSync(dir, { recursive: true })
  const video = `${dir}capture.mjpeg`
  const audio = `${dir}answer.wav`
  const sample = fileURLToPath(new URL('../public/mock/samples/sort.mp4', import.meta.url))
  if (!existsSync(video)) {
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', sample, '-vf', 'scale=960:540,fps=15', '-q:v', '6', video])
  }
  if (!existsSync(audio)) {
    // two seconds of tone (speech-like energy for the voice-activity cut-off), then silence
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=frequency=220:duration=2,volume=0.6', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-filter_complex', '[0][1]concat=n=2:v=0:a=1,atrim=0:4', '-ar', '48000', '-ac', '1', audio])
  }
}

/** The lazily loaded modules: the pages, and the 3D views they load on demand. */
const LAZY = ['src/pages/**/*.tsx', 'src/components/skill/TwinViewer.tsx', 'src/components/pipeline/SimPreview.tsx', 'src/components/pipeline/WatchEpisode.tsx']

/**
 * A cold Vite dev server transforms a lazy page on its first request, and may re-optimize
 * dependencies and reload while it does; a test that is first to open such a page then fails with
 * "Failed to fetch dynamically imported module" (and passes on a rerun). Import every lazy module once
 * in a throwaway page before the tests start. The built app (TT_ROBOTICS_E2E_BASE) has nothing to warm.
 */
async function warmLazyModules(config: FullConfig) {
  const base = config.projects[0]?.use.baseURL
  if (!base) return
  const vite = await fetch(new URL('/@vite/client', base))
    .then((r) => r.ok)
    .catch(() => false)
  if (!vite) return
  const root = fileURLToPath(new URL('../', import.meta.url))
  const paths = globSync(LAZY, { cwd: root })
    .filter((f) => !/\.test\.tsx$/.test(f))
    .map((f) => `/${f}`)
  const t0 = performance.now()
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage()
    let failed = paths
    for (let attempt = 0; attempt < 4 && failed.length; attempt++) {
      // the first load of a cold server transforms the whole app: allow it time on a busy box
      const loaded = await page
        .goto(base, { timeout: 180_000 })
        .then(() => true)
        .catch(() => false)
      if (!loaded) continue
      failed = await page
        .evaluate(async (urls) => {
          const r = await Promise.allSettled(urls.map((u) => import(/* @vite-ignore */ u)))
          return urls.filter((_, i) => r[i].status === 'rejected')
        }, failed)
        // Vite reloaded the page mid-way (new dependencies optimized): go again
        .catch(() => failed)
    }
    if (failed.length) console.warn(`warm-up: ${failed.length} of ${paths.length} lazy modules did not load: ${failed.join(', ')}`)
    else console.log(`warm-up: ${paths.length} lazy modules loaded in ${((performance.now() - t0) / 1000).toFixed(1)} s`)
  } finally {
    await browser.close()
  }
}
