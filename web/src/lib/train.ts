// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { request } from './api/client'
import type { JobV2 } from './api/types'
import { notInThisBuild, type SimResult } from './robotics'

/*
 * The Train page's data (v3 CONTRACT 2-3, train card): who holds each chip, the tasks tt_rsl_rl trains here, the runs,
 * and starting a run or playing a checkpoint as jobs that run the exact `tt robotics train|sim … --json` command.
 */

/** Who holds a chip: a model's container, another container, a process, a TT-Robotics run (claim) or unknown. */
export interface Holder {
  chip: number
  kind: 'model' | 'container' | 'process' | 'claim' | 'unknown'
  name: string
  pid: number | null
  since: string | null
  ours: boolean
  model?: string | null
}

export interface Chip {
  id: number
  free: boolean
  holder: Holder | null
  watchers: string[]
  card: string | null
  firmware: string | null
  temp_c: number | null
  power_w: number | null
}

export interface Task {
  name: string
  title: string
  env: string
  about: string
  num_envs: number
  num_steps: number
  iterations: number
  save_every: number
  /** tool components the task needs (base, tt, sim, g1) */
  needs: string[]
  /** what a trained run looks like, from tt_rsl_rl's own records */
  reference: string
}

export interface Tool {
  framework: string
  repo: string
  commit: string
  path: string
  components: Record<string, boolean>
}

export type RunState = 'starting' | 'running' | 'done' | 'stopped' | 'interrupted' | 'failed'

/** One training run (`run.json`; `train --json`). */
/** A model a run took off its chips (`train --take-chips`, train's take.py): how it ran and whether it came back. */
export interface Taken {
  name: string
  chips: number[]
  port: number | null
  /** running (before the run stopped it), stopped (during the run), restored, failed (not served again: see error) */
  state: 'running' | 'stopped' | 'restored' | 'failed' | (string & {})
  error: string | null
}

export interface TrainRun {
  id: string
  task: string
  framework: string
  commit: string
  backend: 'cpu' | 'tt' | (string & {})
  chips: number[]
  mesh: string | null
  /** what ran where, in words: "the CPU (upstream rsl_rl PPO, 8 threads)", "1 Blackhole chip (3; …)" */
  where: string
  state: RunState
  iteration: number
  iterations: number
  reward: number | null
  episode_length: number | null
  elapsed_s: number | null
  checkpoint: string | null
  num_envs: number
  num_steps: number
  seed: number
  dir: string
  log: string
  started_at: string | null
  /** what it took with --take-chips; null when it took nothing */
  taken?: Taken[] | null
  finished_at: string | null
  error: { exit_code?: number; type?: string; message: string; evidence?: string } | null
}

/** One row of a run's curve (GET /train/runs/{id}/metrics): iterations counted from 1, as the command shows them; the
 * first iterations, before any episode has ended, have no reward and are left out. */
export interface MetricRow {
  iteration: number
  wall_s: number
  reward: number
  episode_length: number | null
}

export interface TrainBody {
  task: string
  backend?: 'cpu' | 'tt'
  chips?: number[]
  iterations?: number
  envs?: number
  seed?: number
  /** stop the models on the named chips for the run and serve them again after (`--take-chips`) */
  take_chips?: boolean
}

export const train = {
  chips: () => request<{ chips: Chip[] }>('/api/robotics/chips'),
  tasks: () => request<{ tasks: Task[]; tool: Tool }>('/api/robotics/train/tasks'),
  runs: () => request<{ runs: TrainRun[] }>('/api/robotics/train/runs'),
  metrics: (id: string) => request<{ rows: MetricRow[] }>(`/api/robotics/train/runs/${encodeURIComponent(id)}/metrics`),
  start: (body: TrainBody) => request<{ job: JobV2 }>('/api/robotics/train', { method: 'POST', body }),
  play: (body: { checkpoint: string; episodes?: number }) => request<{ job: JobV2 }>('/api/robotics/sim', { method: 'POST', body }),
}

const missingOk = { retry: (n: number, e: unknown) => !notInThisBuild(e) && n < 2 }

/**
 * Whether this build's POST /train takes `take_chips` (train's take.py is on main before its API field): read from the
 * API's own schema, so the page never posts a field the backend would drop.
 */
export function useTrainTakesChips() {
  return useQuery({
    queryKey: ['train', 'takes-chips'],
    queryFn: async () => {
      const doc = await request<{ components?: { schemas?: Record<string, { properties?: Record<string, unknown> }> } }>('/openapi.json')
      return Boolean(doc.components?.schemas?.TrainBody?.properties?.take_chips)
    },
    retry: false,
    staleTime: 10 * 60_000,
  })
}

export function useChips() {
  return useQuery({ queryKey: ['train', 'chips'], queryFn: train.chips, ...missingOk, refetchInterval: (q) => (notInThisBuild(q.state.error) ? false : 5000) })
}

export function useTasks() {
  return useQuery({ queryKey: ['train', 'tasks'], queryFn: train.tasks, ...missingOk, staleTime: 60_000 })
}

/** The runs; polled faster while one is running. */
export function useRuns() {
  return useQuery({
    queryKey: ['train', 'runs'],
    queryFn: train.runs,
    ...missingOk,
    refetchInterval: (q) => (notInThisBuild(q.state.error) ? false : q.state.data?.runs.some((r) => r.state === 'running' || r.state === 'starting') ? 2000 : 10_000),
  })
}

/** A run's reward by iteration; re-read while it runs. */
export function useMetrics(id: string | null, live: boolean) {
  return useQuery({
    queryKey: ['train', 'metrics', id],
    queryFn: () => train.metrics(id!),
    enabled: Boolean(id),
    ...missingOk,
    placeholderData: keepPreviousData,
    refetchInterval: (q) => (live && !notInThisBuild(q.state.error) ? 2000 : false),
  })
}

// ---------------------------------------------------------------------------------------------- display

export const STATE_LABEL: Record<string, string> = { starting: 'Starting', running: 'Running', done: 'Done', stopped: 'Stopped', interrupted: 'Interrupted', failed: 'Failed' }

/** A finished train job's result is a TrainRun; a failed one keeps `{}`. */
export const isTrainRun = (r: unknown): r is TrainRun => typeof r === 'object' && r !== null && typeof (r as TrainRun).state === 'string' && typeof (r as TrainRun).task === 'string'

/** A video the browser can play is a URL; a SimResult may give a path on the box instead. */
export function playable(video: string | null | undefined): boolean {
  return Boolean(video && /^(https?:|\/(api|media|mock|sim)\/)/.test(video))
}

/** What a chip is doing, in a few words. */
export function holderLabel(h: Holder | null): string {
  if (!h) return 'Free'
  const what = h.kind === 'model' ? (h.model ?? h.name) : h.kind === 'claim' ? `a TT-Robotics run (${h.name})` : h.name
  return `Held by ${what}`
}

export type { SimResult }
