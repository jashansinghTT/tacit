// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useSyncExternalStore } from 'react'

/**
 * Failed jobs whose log someone has opened. The sidebar's Runs dot turns red after a failure nobody
 * has opened yet (design brief 6), and clears once its log is opened (in Runs or in a step panel).
 */
const KEY = 'tt-robotics.seen-failures'
const listeners = new Set<() => void>()

function read(): string[] {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '[]') as string[]
  } catch {
    return []
  }
}

let cache = read()

export function markSeen(jobId: string) {
  if (cache.includes(jobId)) return
  cache = [...cache, jobId].slice(-300)
  try {
    localStorage.setItem(KEY, JSON.stringify(cache))
  } catch {
    /* storage unavailable: it stays seen for this page */
  }
  listeners.forEach((l) => l())
}

export function useSeenFailures(): string[] {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l)
      return () => listeners.delete(l)
    },
    () => cache,
    () => cache,
  )
}
