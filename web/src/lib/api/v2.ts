// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { request } from './client'
import { TTRoboticsSocket } from './socket'
import type {
  CommandPreview,
  DatasetManifest,
  DeployInfo,
  EvalInfo,
  ExportInfo,
  JobLogPage,
  JobMessage,
  JobV2,
  PipelineStep,
  RobotOverview,
  Skill,
  StepRun,
  TrainMetricRow,
  TrainRunInfo,
} from './types'

function qs(params: Record<string, string | number | undefined | null>) {
  const p = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null && v !== '') p.set(k, String(v))
  const s = p.toString()
  return s ? `?${s}` : ''
}

export interface JobFilter {
  kind?: string
  skill_id?: string
  status?: string
  limit?: number
}

/** The v2 API (CONTRACT 2 and 3). The v1 routes stay in `api` until their pages are rebuilt. */
export const v2 = {
  jobs: (f: JobFilter = {}) => request<JobV2[]>(`/api/jobs${qs({ ...f })}`),
  job: (id: string) => request<JobV2>(`/api/jobs/${id}`),
  jobLog: (id: string, after = 0, limit = 1000) => request<JobLogPage>(`/api/jobs/${id}/log${qs({ after, limit })}`),
  cancelJob: (id: string) => request<JobV2>(`/api/jobs/${id}/cancel`, { method: 'POST' }),

  pipeline: () => request<PipelineStep[]>('/api/pipeline'),
  skillPipeline: (skillId: string) => request<PipelineStep[]>(`/api/skills/${skillId}/pipeline`),
  /** The command a step would run with edited params, rendered by the backend (DECISIONS 25). */
  preview: (body: { skill_id: string | null; key: string; params: Record<string, unknown> }) =>
    request<CommandPreview>('/api/pipeline/preview', { method: 'POST', body }),
  /** Runs a step: its `run` call with the (edited) params. Answers with at least the job id. */
  runStep: (run: StepRun, params: Record<string, unknown>) =>
    request<{ job_id: string; command?: string } & Record<string, unknown>>(run.path, { method: run.method === 'GET' ? 'GET' : 'POST', body: params }),

  robot: (skillId: string) => request<RobotOverview>(`/api/v2/robot/${skillId}`),
  dataset: (id: string) => request<DatasetManifest>(`/api/v2/robot/datasets/${id}`),
  trainRun: (id: string) => request<TrainRunInfo>(`/api/v2/robot/runs/${id}`),
  trainMetrics: (id: string) => request<{ rows: TrainMetricRow[] }>(`/api/v2/robot/runs/${id}/metrics`),
  evaluation: (id: string) => request<EvalInfo>(`/api/v2/robot/evals/${id}`),
  exportInfo: (id: string) => request<ExportInfo>(`/api/v2/robot/exports/${id}`),
  deploy: () => request<DeployInfo | null>('/api/v2/robot/deploy'),
  /** Closed-loop episodes against the deployed server, as a `soak` job (`tt robotics demo deploy <run> --soak 30m`). */
  soakDeploy: (minutes: number) => request<{ job_id: string }>('/api/v2/robot/deploy/soak', { method: 'POST', body: { minutes } }),
  /** Stops the policy server the app started (`tt robotics demo deploy --stop`). */
  stopDeploy: () => request<unknown>('/api/v2/robot/deploy', { method: 'DELETE' }),
  /** Re-runs one evaluated episode for the arm viewer (DECISIONS 38); stream it from `ws`. */
  watchEpisode: (evalId: string, body: { split: string; seed: number; arm: string; realtime?: boolean }) =>
    request<{ run_id: string; ws: string; episode: Record<string, unknown> }>(`/api/v2/robot/evals/${evalId}/watch`, { method: 'POST', body: { realtime: true, ...body } }),
  /** An eval's `episodes_url`: every episode as CSV (parse with `parseEpisodes`). */
  episodesCsv: (url: string) => request<string>(url),

  /** CONTRACT 2b: `{expert: "Name"}` or `{consent: {motion_data, by?}}` (plus the v1 fields). */
  patchSkill: (id: string, body: { title?: string; expert?: string; consent?: { motion_data: boolean; by?: string | null } }) =>
    request<Skill>(`/api/skills/${id}`, { method: 'PATCH', body }),
}

export const jobSocket = (id: string) => new TTRoboticsSocket<JobMessage, never>(`/ws/jobs/${id}`)
