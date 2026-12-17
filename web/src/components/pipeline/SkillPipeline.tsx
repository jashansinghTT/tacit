// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useCallback } from 'react'
import { Link } from 'react-router-dom'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Typography } from '@tenstorrent/vesper/typography'
import type { PipelineStep, Skill } from '@/lib/api/types'
import { v2 } from '@/lib/api/v2'
import { summarizeBox, useBoxStatus } from '@/lib/box'
import { isFinal, useJobs, usePipeline, useSkillPipeline } from '@/lib/jobs'
import { PipelineStepPanel } from '@/components/step/PipelineStepPanel'
import { MONO_STATUS } from '@/components/step/status'
import { DatasetResult, DeployStatus, EvalResult, ExportResult, ProcessResult, TaskOverview, TaskResult, TrainResult } from './StepResults'

/** What a step without a command waits for (CONTRACT 2: `command` is null until its input exists). */
const NEEDS: Record<string, string> = { task: 'skill', dataset: 'task', train: 'dataset', eval: 'train', export: 'dataset', deploy: 'train' }

const active = (s: PipelineStep) => s.status === 'running' || s.status === 'queued'
const runnable = (s: PipelineStep) => Boolean(s.run && s.command) && s.status !== 'done' && s.status !== 'skipped' && s.status !== 'waiting' && !active(s)

/** The box in one line: are the models this pipeline needs serving? */
function BoxLine() {
  const box = useBoxStatus()
  const pipeline = usePipeline()
  const s = summarizeBox(box.data, box.isError, pipeline.data)
  const state = s.health === 'ok' ? 'ready' : s.health === 'offline' ? 'error' : s.health === 'loading' ? 'queued' : s.health === 'idle' ? 'cancelled' : 'progress'
  return (
    <div className="flex flex-wrap items-center gap-x-vesper-3 gap-y-vesper-1 rounded-vesper-2 border border-vesper-border-tertiary bg-vesper-background-primary px-vesper-4 py-vesper-3" data-testid="pipeline-box">
      <StatusIndicator as="span" state={state} animated={state === 'progress'} label={s.label} className={MONO_STATUS} />
      <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
        {s.note ? `${s.note}.` : 'Every model group is serving.'} The skill step uses chips 0-2; the robot steps run on the CPU.
      </Typography>
      <TextButton as={Link} to="/box" size="sm" variant="subtle" className="ml-auto">
        Open Box
      </TextButton>
    </div>
  )
}

export function SkillPipeline({ skill }: { skill: Skill }) {
  const pipe = useSkillPipeline(skill.id)
  const steps = pipe.data
  const runAll = steps?.find((s) => s.key === 'skill')?.run_all
  // the newest run job of this skill: after a reload the run panel still follows it (or keeps its result)
  const runs = useJobs({ kind: 'run', skill_id: skill.id, limit: 1 }, { enabled: Boolean(runAll) })
  const lastRun = runs.data?.[0] ?? null
  const sig = (steps ?? []).map((s) => `${s.key}:${s.status}:${s.job_id ?? ''}`).join('|')
  const robot = useQuery({
    queryKey: ['v2', 'robot', skill.id, sig],
    queryFn: () => v2.robot(skill.id),
    // the task step shows the robot program once the skill is processed; the rest once a step ran
    enabled: skill.status === 'ready' || Boolean(steps?.some((s) => s.key !== 'skill' && s.status !== 'idle')),
    placeholderData: keepPreviousData,
    retry: false,
  })

  // an ONNX export takes the newest trained run as its source; the other formats the newest dataset
  const newestRun = robot.data?.runs?.find((r) => r.status === 'done')?.id ?? null
  const newestDataset = robot.data?.datasets?.find((d) => d.status === 'done')?.id ?? null
  const exportSource = useCallback(
    (p: Record<string, unknown>) => {
      const source = p.format === 'onnx' ? newestRun : newestDataset
      return source ? { ...p, source } : p
    },
    [newestRun, newestDataset],
  )

  if (pipe.isLoading) return <div className="flex flex-col gap-vesper-4">{[0, 1, 2].map((i) => <Skeleton key={i} height={120} className="rounded-vesper-2" />)}</div>
  if (!steps) return null

  const o = robot.data
  const nextIndex = steps.findIndex(runnable)
  const indexOf = (key: string) => steps.findIndex((s) => s.key === key)
  const needs = (s: PipelineStep) => {
    // the backend says what a waiting step needs (DECISIONS 34: "Needs 01: process the video")
    if (/^needs\b/i.test(s.summary)) return s.summary.replace(/^needs:?\s*/i, '').replace(/^(\d+):\s*/, '$1 ')
    const k = NEEDS[s.key]
    const i = k ? indexOf(k) : -1
    return !s.command && i >= 0 ? `${String(i + 1).padStart(2, '0')} ${steps[i].title}` : null
  }
  // a run started while a step is going would trip over it: the run waits for that step
  const runGoing = lastRun != null && !isFinal(lastRun.status)
  const busy = runGoing ? null : steps.find(active)
  const busyNeeds = busy ? `${String(indexOf(busy.key) + 1).padStart(2, '0')} ${busy.title} to finish` : null

  return (
    <div className="flex flex-col gap-vesper-4" data-testid="skill-pipeline">
      <BoxLine />
      {/* one server-side job for what is left (DECISIONS 29); hidden until the app offers it */}
      {runAll && (
        <PipelineStepPanel
          step={{
            key: 'run',
            title: 'Run remaining steps',
            description: 'Runs the steps that are left, in order, as one job, and stops at the first failure. Each step also shows its own progress below.',
            command: runAll.command,
            argv: runAll.argv,
            runs_on: 'cpu',
            status: busy ? 'waiting' : lastRun ? (lastRun.status === 'cancelling' ? 'running' : lastRun.status) : 'idle',
            job_id: busy ? null : (lastRun?.id ?? null),
            summary: '',
            run: runAll.run,
            logs_command: null,
            cancel_command: null,
          }}
          index={0}
          skillId={skill.id}
          needs={busyNeeds}
        />
      )}
      {steps.map((s, i) => (
        <PipelineStepPanel
          key={s.key}
          step={s}
          index={i + 1}
          skillId={skill.id}
          next={i === nextIndex}
          needs={needs(s)}
          adjustParams={s.key === 'export' ? exportSource : undefined}
          result={() => {
            switch (s.key) {
              case 'skill':
                return { line: s.summary, body: skill.status === 'ready' ? <ProcessResult skill={skill} /> : undefined }
              case 'task':
                return {
                  body: <TaskResult check={o?.task?.check} />,
                  // the program and the scene, and their preview, before the first check too
                  input: <TaskOverview skillId={skill.id} program={o?.program} summary={o?.task?.summary} />,
                }
              case 'dataset':
                return { body: <DatasetResult ds={o?.datasets?.[0]} /> }
              case 'train':
                return { body: <TrainResult run={o?.runs?.find((r) => r.status === 'done') ?? o?.runs?.[0]} live={active(s)} /> }
              case 'eval':
                return { body: <EvalResult ev={o?.evals?.find((e) => e.status === 'done')} skillId={skill.id} /> }
              case 'export':
                return { body: <ExportResult ex={o?.exports?.[0]} /> }
              case 'deploy':
                return { input: <DeployStatus skillId={skill.id} busy={active(s)} /> }
              default:
                return {}
            }
          }}
        />
      ))}
    </div>
  )
}
