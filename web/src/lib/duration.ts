// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

/**
 * tt-cli's durations: `420ms`, `5.0s`, `3m 34s`, `1h 02m`. By default they are shown only past
 * 0.8 s (below that the step was instant, and a number is noise); pass `min: 0` to always show.
 */
export function formatDuration(ms: number | null | undefined, { min = 800 }: { min?: number } = {}): string | null {
  if (ms == null || !Number.isFinite(ms) || ms < min) return null
  if (ms < 1000) return `${Math.round(ms)}ms`
  const s = ms / 1000
  if (s < 60) return `${s.toFixed(1)}s`
  const total = Math.round(s)
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const sec = total % 60
  if (h > 0) return `${h}h ${String(m).padStart(2, '0')}m`
  return `${m}m ${String(sec).padStart(2, '0')}s`
}
