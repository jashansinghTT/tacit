// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { FailureAction, JobFailure, LogLine } from '@/lib/api/types'

/** Lines kept in memory per log (design brief 10.8). */
export const LOG_MAX_LINES = 5000

const LEVEL_WORD: Record<string, string> = { info: 'INFO', warn: 'WARNING', warning: 'WARNING', error: 'ERROR', debug: 'DEBUG', trace: 'TRACE', fatal: 'FATAL' }

export function levelWord(level: string): string {
  return LEVEL_WORD[level.toLowerCase()] ?? level.toUpperCase()
}

export function isErrorLevel(level: string) {
  return /^(error|fatal|critical)$/i.test(level)
}

export function isWarnLevel(level: string) {
  return /^warn(ing)?$/i.test(level)
}

function pad(n: number) {
  return String(n).padStart(2, '0')
}

/** `14:03:07`, local time. */
export function formatLogTime(t: number): string {
  const d = new Date(t * 1000)
  return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

/** TT Studio's job-log format, `[HH:MM:SS] LEVEL text`, so the same level and ANSI parsing works. */
export function formatLogLine(line: LogLine): string {
  return `[${formatLogTime(line.t)}] ${levelWord(line.level)} ${line.text}`
}

/**
 * Merges new lines into a log: ordered by `n`, no duplicates (a reconnecting socket replays some),
 * at most `max` lines (the oldest go first).
 */
export function mergeLines(existing: readonly LogLine[], incoming: readonly LogLine[], max = LOG_MAX_LINES): LogLine[] {
  if (incoming.length === 0) return existing as LogLine[]
  const last = existing.length ? existing[existing.length - 1].n : -Infinity
  let out: LogLine[]
  if (incoming.every((l, i) => l.n > last && (i === 0 || l.n > incoming[i - 1].n))) {
    out = [...existing, ...incoming]
  } else {
    const byN = new Map<number, LogLine>()
    for (const l of existing) byN.set(l.n, l)
    for (const l of incoming) byN.set(l.n, l)
    out = [...byN.values()].sort((a, b) => a.n - b.n)
  }
  return out.length > max ? out.slice(out.length - max) : out
}

/**
 * Follow the log while the reader is within `threshold` px of the bottom (design brief 10.8);
 * scrolling further up stops following until they jump back.
 */
export function isNearBottom(el: { scrollTop: number; scrollHeight: number; clientHeight: number }, threshold = 32): boolean {
  return el.scrollHeight - el.scrollTop - el.clientHeight <= threshold
}

/** A failure action as an object; a plain sentence with a `command` in backticks yields that command. */
export function normalizeAction(a: FailureAction | string): FailureAction {
  if (typeof a !== 'string') return a
  const cmd = /`([^`]+)`/.exec(a)?.[1]
  return { label: a.replace(/`/g, ''), kind: cmd ? 'command' : undefined, command: cmd ?? null }
}

export function failureActions(f: JobFailure): FailureAction[] {
  return (f.actions ?? []).map(normalizeAction)
}
