// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useQuery } from '@tanstack/react-query'
import { request } from './api/client'
import type { JobV2 } from './api/types'

/*
 * The Datasets page's data, as the data card built it (v3 CONTRACT 2-3, `robotics/data/api.py`): POST
 * /dataset/validate and /dataset/convert start the exact `tt robotics dataset validate|convert … --json` command as a
 * job (`job.cli`), its result the command's JSON; GET /finetune is `tt robotics finetune --list --json`. A dataset that
 * does not fit fails the job with the command's card (its detail lists every field) and, as every failed command job,
 * keeps `result: {}`. Paths are on the box, absolute or from `~`.
 */

/** One stream of a dataset: a LeRobot feature or a ROS 2 topic (a slice of one, with --map). */
export interface Stream {
  key: string
  kind: 'camera' | 'state' | 'action'
  name: string
  width: number | null
  height: number | null
  start: number | null
  end: number | null
  encoding: string | null
  fps: number | null
  source: string
}

/** What `dataset validate|convert` read: the format, its size, and its streams. */
export interface Dataset {
  path: string
  /** e.g. "LeRobot v2.1: 1 episode, 16 frames, 15 fps" */
  summary: string
  format: 'lerobot' | 'ros2' | (string & {})
  version: string | null
  episodes: number
  frames: number
  fps: number | null
  /** how its streams were told apart: "feature names", "meta/modality.json" or "topic names" */
  layout: string
  cameras: Stream[]
  state: Stream[]
  actions: Stream[]
  tasks: { count: number; examples: string[]; longest_chars: number }
  problems: string[]
  ignored: string[]
}

/** A policy field and the dataset stream paired with it. */
export interface FieldRow {
  field: string
  ok: boolean
  expected: string
  found: string
  source: string | null
  /** how the stream was paired: by name, the only one of its kind, or by --map */
  paired: 'name' | 'only one' | '--map' | null
}

/** policy's FieldError; data adds the fields "dataset" (layout) and "fps". `expected`/`got` may be numbers. */
export interface DataFieldError {
  field: string
  problem: string
  expected?: string | number | null
  got?: string | number | null
}

/** `tt robotics dataset validate PATH --model NAME --json` (exit 0 iff ok). */
export interface ValidationReport {
  ok: boolean
  command: string
  dataset: Dataset
  policy: { model: string; name: string; url: string; contract: 'full' | 'reduced'; takes: string }
  /** one per policy field, then the instruction */
  fields: FieldRow[]
  errors: DataFieldError[]
  /** the dataset's streams no policy field reads */
  unused: string[]
  notes: string[]
  /** --map pairs for missing fields, by the closest unused name (data slice 2; a suggestion only) */
  suggest?: string[]
}

/** `tt robotics dataset convert SRC DST --to FORMAT --json`: dst is read back after writing. */
export interface ConvertResult {
  ok: boolean
  to: string
  src: Dataset
  dst: Dataset
  episodes: number
  frames: number
  dropped: number
  problems: string[]
  /** each source stream and the name it has in the copy */
  names: Record<string, string>
  elapsed_s: number | null
  notes: string[]
  command: string
  /** what to run next: validate the copy */
  next: string | null
}

/** A model family and whether it can be fine-tuned here (`finetune --list --json`). */
export interface Family {
  name: string
  models: string[]
  params_b: number | null
  /** the hardware a job would need, an estimate with its method */
  needs: string
  meanwhile: string
  available: boolean
  backend: string | null
  framework: string | null
  why_not: string | null
}

/** What `convert --to` writes. */
export const FORMATS: { value: 'lerobot' | 'lerobot-v21' | 'mcap'; label: string }[] = [
  { value: 'lerobot', label: 'LeRobot v3.0' },
  { value: 'lerobot-v21', label: 'LeRobot v2.1' },
  { value: 'mcap', label: 'ROS 2 bag (MCAP)' },
]

const obj = (r: unknown): r is Record<string, unknown> => typeof r === 'object' && r !== null
export const isValidationReport = (r: unknown): r is ValidationReport => obj(r) && typeof r.ok === 'boolean' && Array.isArray(r.fields) && obj(r.dataset) && obj(r.policy)
export const isConvertResult = (r: unknown): r is ConvertResult => obj(r) && obj(r.dst) && typeof r.episodes === 'number'

export const data = {
  validate: (body: { path: string; model?: string; spec?: string; map?: string[] }) => request<{ job: JobV2; command?: string }>('/api/robotics/dataset/validate', { method: 'POST', body }),
  convert: (body: { src: string; to: string; dst?: string }) => request<{ job: JobV2; command?: string }>('/api/robotics/dataset/convert', { method: 'POST', body }),
  finetune: () => request<{ families: Family[]; why_not: string; command: string }>('/api/robotics/finetune'),
}

export function useFinetune() {
  return useQuery({ queryKey: ['robotics', 'finetune'], queryFn: data.finetune, retry: false, staleTime: 5 * 60_000 })
}
