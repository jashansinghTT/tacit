// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { request } from './api/client'
import type { JobV2 } from './api/types'
import type { FieldProblem } from './robotics'

/*
 * The Datasets page's data (v3 CONTRACT 3: POST /dataset/validate and /dataset/convert → {job}, owner: data). The
 * card that owns them has not built them yet; these result shapes are ui's proposal to it (through the lead), in the
 * style of policy's CheckResult: a wrong field is {field, problem, expected, got}.
 */

/** How one field the policy's spec asks for is found in the dataset. */
export interface FieldMapping {
  /** the spec's field: `images.<camera>`, `state.<group>`, `actions.<group>`, `instruction`; null for a stream of the
   *  dataset this policy does not read */
  spec: string | null
  /** where the dataset has it (a LeRobot feature, a ROS 2 topic), or null when it has none */
  dataset: string | null
  ok: boolean
  /** false: recorded, but not read by this policy */
  used?: boolean
  note?: string | null
}

/** `tt robotics dataset validate PATH --model NAME --json` (exit 0 iff ok). */
export interface ValidationReport {
  ok: boolean
  path: string
  format: 'lerobot' | 'rosbag2' | (string & {})
  /** the running policy whose spec it was checked against */
  model: string
  contract: 'full' | 'reduced'
  episodes: number | null
  frames: number | null
  fps: number | null
  mapping: FieldMapping[]
  errors: FieldProblem[]
  notes: string[]
}

/** `tt robotics dataset convert SRC --to FORMAT [--out DST] --json`. */
export interface ConvertResult {
  ok: boolean
  src: string
  dst: string
  from: string
  to: string
  episodes: number
  frames: number
  notes: string[]
}

export const FORMATS: { value: 'lerobot' | 'rosbag2'; label: string }[] = [
  { value: 'lerobot', label: 'LeRobot' },
  { value: 'rosbag2', label: 'ROS 2 bag' },
]

export const data = {
  validate: (body: { path: string; model: string; format?: string }) => request<{ job: JobV2; command?: string }>('/api/robotics/dataset/validate', { method: 'POST', body }),
  convert: (body: { src: string; to: string; dst?: string }) => request<{ job: JobV2; command?: string }>('/api/robotics/dataset/convert', { method: 'POST', body }),
}
