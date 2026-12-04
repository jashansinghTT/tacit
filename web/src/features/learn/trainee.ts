// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useMemo } from 'react'
import { create } from 'zustand'
import { useProgress, type ProgressEntry } from '@/lib/api/learn'
import { useUsers } from '@/lib/api/queries'

const KEY = 'tt-robotics.trainee'

function read(): string | null {
  try {
    return localStorage.getItem(KEY) || null
  } catch {
    return null
  }
}

/** Names compare the way the backend files them (people.ensure_person): case and spacing do not matter. */
export const sameName = (a: string, b: string) => tidy(a).toLowerCase() === tidy(b).toLowerCase()
export const tidy = (name: string) => name.split(/\s+/).filter(Boolean).join(' ')

interface TraineeState {
  /** Who is learning on this terminal; their sessions and progress are saved under this name. */
  name: string | null
  setName: (name: string | null) => void
}

/**
 * The trainee, chosen on the Lessons page and remembered in this browser (design brief 9: a plant
 * terminal is shared by real people with names, so there are no personas).
 */
export const useTrainee = create<TraineeState>((set) => ({
  name: read(),
  setName: (raw) => {
    const name = raw ? tidy(raw) : null
    try {
      if (name) localStorage.setItem(KEY, name)
      else localStorage.removeItem(KEY)
    } catch {
      /* storage unavailable: the name lasts for this tab */
    }
    set({ name })
  },
}))

/** The names seen on this box: everyone with saved progress, every trainee the box knows, and the current one. */
export function useTraineeNames(): string[] {
  const progress = useProgress()
  const users = useUsers()
  const current = useTrainee((s) => s.name)
  return useMemo(() => {
    const out: string[] = []
    const add = (n: string | null | undefined) => {
      if (n && tidy(n) && !out.some((x) => sameName(x, n))) out.push(tidy(n))
    }
    for (const r of progress.data ?? []) add(r.trainee.name)
    for (const u of users.data ?? []) if (u.role === 'trainee') add(u.name)
    add(current)
    return out.sort((a, b) => a.localeCompare(b))
  }, [progress.data, users.data, current])
}

export interface TraineeProgress {
  steps_done: number
  steps_total: number
  best_score: number | null
  quiz_score: number | null
  passed: boolean
  certificate: string | null
  updated_at: string
}

const better = (a: number | null | undefined, b: number | null | undefined) => (a == null ? (b ?? null) : b == null ? a : Math.max(a, b))

/** Two records for the same person and lesson as one: the most steps, the best match, passed if either passed. */
function merge(prev: TraineeProgress | undefined, r: ProgressEntry): TraineeProgress {
  return {
    steps_done: Math.max(prev?.steps_done ?? 0, r.steps_done),
    steps_total: Math.max(prev?.steps_total ?? 0, r.steps_total),
    best_score: better(prev?.best_score, r.best_score),
    quiz_score: better(prev?.quiz_score, r.quiz_score),
    passed: Boolean(prev?.passed || r.passed),
    certificate: prev?.certificate ?? r.certificate ?? null,
    updated_at: !prev || r.updated_at > prev.updated_at ? r.updated_at : prev.updated_at,
  }
}

/**
 * One trainee's progress per lesson. A name can have more than one record (an id from before
 * names were free text, and the one the name maps to now), so records for the same lesson merge.
 */
export function progressByLesson(rows: ProgressEntry[] | undefined, name: string | null): Map<string, TraineeProgress> {
  const out = new Map<string, TraineeProgress>()
  if (!name) return out
  for (const r of rows ?? []) if (sameName(r.trainee.name, name)) out.set(r.skill_id, merge(out.get(r.skill_id), r))
  return out
}

export interface ProgressLine extends TraineeProgress {
  name: string
  skill_id: string
  skill_title: string
}

/** Everyone's progress, one line per person and lesson (records merged as above), newest first. */
export function progressLines(rows: ProgressEntry[] | undefined): ProgressLine[] {
  const out = new Map<string, ProgressLine>()
  for (const r of rows ?? []) {
    const key = `${tidy(r.trainee.name).toLowerCase()}\u0000${r.skill_id}`
    const prev = out.get(key)
    out.set(key, { ...merge(prev, r), name: prev?.name ?? tidy(r.trainee.name), skill_id: r.skill_id, skill_title: prev?.skill_title || r.skill_title || r.skill_id })
  }
  return [...out.values()].sort((a, b) => (a.updated_at < b.updated_at ? 1 : a.updated_at > b.updated_at ? -1 : 0))
}

interface AskState {
  /** A lesson needs a name before it can save anything (a practice session or the quiz). */
  open: boolean
  /** What the trainee was doing when the name was asked for; it carries on once a name is chosen. */
  then: (() => void) | null
  setOpen: (open: boolean) => void
  /** A name was chosen in the dialog: close it and carry on. */
  picked: () => void
}

/** Opens the "Who is learning?" dialog from anywhere in the player. */
export const useTraineeAsk = create<AskState>((set, get) => ({
  open: false,
  then: null,
  setOpen: (open) => set(open ? { open } : { open, then: null }),
  picked: () => {
    const then = get().then
    set({ open: false, then: null })
    then?.()
  },
}))

/** Runs `fn` now when a trainee is chosen; otherwise asks for a name first and runs it after. */
export function withTrainee(fn: () => void): void {
  if (useTrainee.getState().name) {
    fn()
    return
  }
  useTraineeAsk.setState({ open: true, then: fn })
}
