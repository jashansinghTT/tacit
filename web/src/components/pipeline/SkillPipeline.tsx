import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Button } from '@tenstorrent/vesper/button'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { addToast } from '@tenstorrent/vesper/toast'
import { Typography } from '@tenstorrent/vesper/typography'
import type { PipelineStep, Skill } from '@/lib/api/types'
import { ApiError } from '@/lib/api/client'
import { v2 } from '@/lib/api/v2'
import { summarizeBox, useBoxStatus } from '@/lib/box'
import { usePipeline, useRunStep, useSkillPipeline } from '@/lib/jobs'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { PipelineStepPanel } from '@/components/step/PipelineStepPanel'
import { MONO_STATUS } from '@/components/step/status'
import { DatasetResult, EvalResult, ExportResult, ProcessResult, TaskResult, TrainResult } from './StepResults'

/** What a step without a command waits for (CONTRACT 2: `command` is null until its input exists). */
const NEEDS: Record<string, string> = { task: 'skill', dataset: 'task', train: 'dataset', eval: 'train', export: 'dataset', deploy: 'train' }

const active = (s: PipelineStep) => s.status === 'running' || s.status === 'queued'
const runnable = (s: PipelineStep) => Boolean(s.run && s.command) && s.status !== 'done' && s.status !== 'skipped' && !active(s)

/** The box in one line: are the models this pipeline needs serving? */
function BoxLine() {
  const box = useBoxStatus()
  const pipeline = usePipeline()
  const s = summarizeBox(box.data, box.isError, pipeline.data)
  const state = s.health === 'ok' ? 'ready' : s.health === 'offline' ? 'error' : s.health === 'loading' ? 'queued' : 'progress'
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

/**
 * "Run remaining steps": runs the next runnable step, waits for it, and goes on until none is left
 * or one fails (design brief 10.6). It runs in the page, so leaving the page stops it after the
 * current step; the step itself keeps running on the box.
 */
function useRunRemaining(steps: PipelineStep[] | undefined) {
  const [on, setOn] = useState(false)
  const started = useRef<Set<string>>(new Set())
  const runStep = useRunStep()
  useEffect(() => {
    if (!on || !steps || runStep.isPending) return
    if (steps.some(active)) return
    if (steps.some((s) => started.current.has(s.key) && (s.status === 'failed' || s.status === 'cancelled'))) {
      setOn(false)
      return
    }
    const next = steps.find(runnable)
    if (!next || started.current.has(next.key)) {
      setOn(false)
      return
    }
    started.current.add(next.key)
    runStep.mutateAsync({ run: next.run!, params: next.run!.params, step: next }).catch((e) => {
      setOn(false)
      addToast({ variant: 'danger', timeout: false, content: `${next.title} did not start: ${e instanceof ApiError ? e.message : String(e)}` })
    })
  }, [on, steps, runStep])
  return {
    running: on,
    start: () => {
      started.current = new Set()
      setOn(true)
    },
    stop: () => setOn(false),
  }
}

export function SkillPipeline({ skill }: { skill: Skill }) {
  const pipe = useSkillPipeline(skill.id)
  const steps = pipe.data
  const sig = (steps ?? []).map((s) => `${s.key}:${s.status}:${s.job_id ?? ''}`).join('|')
  const robot = useQuery({
    queryKey: ['v2', 'robot', skill.id, sig],
    queryFn: () => v2.robot(skill.id),
    enabled: Boolean(steps?.some((s) => s.key !== 'skill' && s.status !== 'idle')),
    placeholderData: keepPreviousData,
    retry: false,
  })
  const remaining = useRunRemaining(steps)

  if (pipe.isLoading) return <div className="flex flex-col gap-vesper-4">{[0, 1, 2].map((i) => <Skeleton key={i} height={120} className="rounded-vesper-2" />)}</div>
  if (!steps) return null

  const o = robot.data
  const nextIndex = steps.findIndex(runnable)
  const anyRunnable = nextIndex >= 0
  const indexOf = (key: string) => steps.findIndex((s) => s.key === key)
  const needs = (s: PipelineStep) => {
    const k = NEEDS[s.key]
    const i = k ? indexOf(k) : -1
    return !s.command && i >= 0 ? `${String(i + 1).padStart(2, '0')} ${steps[i].title}` : null
  }
  const runAll = (steps[0] as PipelineStep & { run_all_command?: string }).run_all_command

  return (
    <div className="flex flex-col gap-vesper-4" data-testid="skill-pipeline">
      <BoxLine />
      <div className="flex flex-wrap items-center gap-vesper-3">
        {remaining.running ? (
          <Button type="button" variant="tertiary" size="sm" onClick={remaining.stop} data-testid="run-remaining-stop">
            Stop after this step
          </Button>
        ) : (
          <Button type="button" variant="subtle" size="sm" disabled={!anyRunnable || steps.some(active)} onClick={remaining.start} data-testid="run-remaining">
            Run remaining steps
          </Button>
        )}
        <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
          {remaining.running
            ? 'Running the steps in order; it stops at the first failure.'
            : anyRunnable
              ? `Runs ${steps[nextIndex].title.toLowerCase()} and the steps after it, in order, and stops at the first failure.`
              : steps.some(active)
                ? 'A step is running.'
                : 'Nothing left to run.'}
        </Typography>
      </div>
      {runAll && <CommandBlock command={runAll} label="Run-all command" note="Does the same from a terminal on the box." />}
      {steps.map((s, i) => (
        <PipelineStepPanel
          key={s.key}
          step={s}
          index={i + 1}
          skillId={skill.id}
          next={i === nextIndex}
          needs={needs(s)}
          result={() => {
            switch (s.key) {
              case 'skill':
                return { line: s.summary, body: skill.status === 'ready' ? <ProcessResult skill={skill} /> : undefined }
              case 'task':
                return { body: <TaskResult check={o?.task?.check} /> }
              case 'dataset':
                return { body: <DatasetResult ds={o?.datasets?.[0]} /> }
              case 'train':
                return { body: <TrainResult run={o?.runs?.find((r) => r.status === 'done') ?? o?.runs?.[0]} live={active(s)} /> }
              case 'eval':
                return { body: <EvalResult ev={o?.evals?.find((e) => e.status === 'done')} /> }
              case 'export':
                return { body: <ExportResult ex={o?.exports?.[0]} /> }
              default:
                return {}
            }
          }}
        />
      ))}
    </div>
  )
}
