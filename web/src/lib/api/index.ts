// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { request, requestBinary } from './client'
import { TTRoboticsSocket } from './socket'
import type * as T from './types'
import { normalizeAudit, normalizeBox, normalizeSkill, normalizeSummary } from './normalize'

export * from './types'
export { ApiError, MOCK, mediaUrl } from './client'
export { TTRoboticsSocket } from './socket'

function qs(params: Record<string, string | number | boolean | undefined | null>) {
  const p = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') p.set(k, String(v))
  }
  const s = p.toString()
  return s ? `?${s}` : ''
}

export const api = {
  health: () => request<T.Health>('/api/health'),
  box: () => request<T.BoxStatus>('/api/box').then(normalizeBox),
  users: () => request<T.User[]>('/api/users'),
  samples: () => request<T.Sample[]>('/api/samples'),
  /** VGGT verification of a sample clip (cached by the backend). */
  sampleVerify: (id: string) => request<T.SampleVerification>(`/api/samples/${id}/verify`),

  skills: (filter: { status?: string; expert_id?: string } = {}) =>
    request<T.SkillSummary[]>(`/api/skills${qs(filter)}`).then((l) => l.map(normalizeSummary)),
  skill: (id: string) => request<T.Skill>(`/api/skills/${id}`).then(normalizeSkill),
  /** `expert` (a name) and `consent` (truthy) per CONTRACT 2b. */
  createSkill: (body: ({ source: 'sample'; sample_id: string } | { source: 'live' }) & { title?: string; expert?: string; consent?: boolean }) =>
    request<{ skill_id: string; status: T.SkillStatus }>('/api/skills', { method: 'POST', body }),
  uploadSkill: (file: File, title?: string, people: { expert?: string; consent?: boolean } = {}) => {
    const form = new FormData()
    form.append('file', file)
    if (title) form.append('title', title)
    if (people.expert) form.append('expert', people.expert)
    if (people.consent) form.append('consent', 'true')
    return request<{ skill_id: string; status: T.SkillStatus }>('/api/skills', { method: 'POST', form })
  },
  patchSkill: (id: string, body: Partial<Pick<T.Skill, 'title' | 'summary' | 'steps' | 'qa'>>) =>
    request<T.Skill>(`/api/skills/${id}`, { method: 'PATCH', body }).then(normalizeSkill),
  /** The expert answers a pending why-question after capture, by voice or text. */
  answer: (id: string, input: { audio?: Blob; text?: string; step_index?: number; question?: string }) => {
    const form = new FormData()
    if (input.audio) form.append('file', input.audio, 'answer.wav')
    if (input.text) form.append('text', input.text)
    if (input.step_index !== undefined) form.append('step_index', String(input.step_index))
    if (input.question) form.append('question', input.question)
    return request<{ text: string; skill: T.Skill }>(`/api/skills/${id}/answer`, { method: 'POST', form }).then((r) => ({
      text: r.text,
      skill: normalizeSkill(r.skill),
    }))
  },
  deleteSkill: (id: string) => request<{ ok: boolean }>(`/api/skills/${id}`, { method: 'DELETE' }),
  tracks: (id: string) => request<T.Tracks>(`/api/skills/${id}/tracks`),
  twin: (id: string) => request<T.Twin>(`/api/skills/${id}/twin`),
  pointcloud: async (url: string) => {
    const { buffer, headers } = await requestBinary(url)
    const n = Number(headers.get('X-Points') ?? buffer.byteLength / 24)
    return { points: new Float32Array(buffer, 0, Math.min(n, buffer.byteLength / 24) * 6), count: n }
  },
  process: (id: string) => request<{ job_id: string }>(`/api/skills/${id}/process`, { method: 'POST' }),
  verify: (id: string) => request<{ job_id: string }>(`/api/skills/${id}/verify`, { method: 'POST' }),

  job: <R = Record<string, unknown>>(id: string) => request<T.Job<R>>(`/api/jobs/${id}`),

  /** Compare a worker's recorded run with the expert's skill (quality and safety). */
  startAudit: (skillId: string, file: File, worker: string) => {
    const form = new FormData()
    form.append('file', file)
    form.append('worker', worker)
    return request<{ job_id: string; audit_id: string }>(`/api/skills/${skillId}/audit`, { method: 'POST', form })
  },
  audits: (skillId: string) => request<T.AuditListItem[]>(`/api/skills/${skillId}/audits`),
  audit: (skillId: string, auditId: string) => request<T.Audit>(`/api/skills/${skillId}/audits/${auditId}`).then(normalizeAudit),

  tts: (text: string, lang = 'en') =>
    request<T.TtsResponse>('/api/speech/tts', { method: 'POST', body: { text, voice: 'default', lang } }),
  stt: (file: Blob, name = 'speech.wav') => {
    const form = new FormData()
    form.append('file', file, name)
    return request<T.SttResponse>('/api/speech/stt', { method: 'POST', form })
  },

  robotScene: () => request<T.RobotScene>('/api/robot/scene'),
  robot: (skillId: string) => request<T.RobotInfo>(`/api/robot/${skillId}`),
  train: (skillId: string, demos = 200, epochs = 30) =>
    request<{ job_id: string }>(`/api/robot/${skillId}/train`, { method: 'POST', body: { demos, epochs } }),
  evaluate: (skillId: string, trials = 20, seed = 0) =>
    request<{ job_id: string }>(`/api/robot/${skillId}/evaluate`, { method: 'POST', body: { trials, seed } }),
  run: (skillId: string, mode: T.RunMode, seed = 3) =>
    request<{ run_id: string }>(`/api/robot/${skillId}/run`, {
      method: 'POST',
      body: { mode, seed, realtime: true },
    }),
}

export const sockets = {
  job: (id: string) => new TTRoboticsSocket<T.Job, never>(`/ws/jobs/${id}`),
  capture: (skillId: string) => new TTRoboticsSocket<T.CaptureServerMsg, T.CaptureClientMsg>(`/ws/capture/${skillId}`),
  learn: (sessionId: string) => new TTRoboticsSocket<T.LearnServerMsg, T.LearnClientMsg>(`/ws/learn/${sessionId}`),
  robot: (runId: string) => new TTRoboticsSocket<T.RobotServerMsg, never>(`/ws/robot/${runId}`),
}
