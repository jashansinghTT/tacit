// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { addToast } from '@tenstorrent/vesper/toast'
import { Typography } from '@tenstorrent/vesper/typography'
import type { JobFailure, JobV2, PipelineStep } from '@/lib/api/types'
import { ApiError } from '@/lib/api/client'
import { copyText } from '@/lib/clipboard'
import { formatDuration } from '@/lib/duration'
import { isFinal, useCancelJob, useCommandPreview, useJobFeed, useRunStep } from '@/lib/jobs'
import { formatLogLine } from '@/lib/log'
import { markSeen } from '@/lib/seen'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { JobLogModal } from './JobLogModal'
import { StepPanel, type ChecklistRow, type StepParam, type StepStatus } from './StepPanel'

// ------------------------------------------------------------------------------------ params
type ParamSpec = Omit<StepParam, 'name' | 'value'> & { toApi?: (v: string | number | boolean) => unknown; fromApi?: (v: unknown) => string | number | boolean }

/**
 * How each known run param is edited. Unknown params, and ids the step sets itself, are not shown. A dataset's
 * `source` is scripted only in this build (human and mix answer 501), so it is not offered either.
 */
const PARAMS: Record<string, ParamSpec> = {
  preset: { label: 'Preset', type: 'enum', options: [{ value: 'quick', label: 'quick' }, { value: 'realistic', label: 'realistic' }] },
  episodes: { label: 'Episodes', type: 'int', min: 1, max: 100_000 },
  seed: { label: 'Seed', type: 'int', min: 0 },
  steps: { label: 'Steps', type: 'int', min: 100, max: 1_000_000 },
  seeds: { label: 'Seeds', type: 'int', min: 1, max: 10 },
  policy: { label: 'Policy', type: 'enum', options: [{ value: 'bc-mlp-noisy', label: 'bc-mlp-noisy' }, { value: 'bc-mlp', label: 'bc-mlp' }] },
  baseline: { label: 'Baseline', type: 'enum', options: [{ value: 'scripted', label: 'scripted' }, { value: 'none', label: 'none' }] },
  format: {
    label: 'Format',
    type: 'enum',
    // GR00T is not available (DECISIONS 37); MCAP and ONNX need the robot extra (a 501 says so)
    options: [
      { value: 'lerobot', label: 'LeRobot v3' },
      { value: 'lerobot-v21', label: 'LeRobot v2.1' },
      { value: 'mcap', label: 'ROS 2 MCAP' },
      { value: 'onnx', label: 'ONNX (the policy)' },
      { value: 'npz', label: 'npz' },
    ],
  },
  port: { label: 'Port', type: 'int', min: 1024, max: 65535 },
}

/** A trained run or the scripted expert: GR00T and replay targets are not in this build yet (they answer 501). */
function targetSpec(defaultTarget: unknown): ParamSpec {
  const opts = [String(defaultTarget), 'scripted'].filter((v, i, a) => a.indexOf(v) === i)
  return { label: 'Policy to evaluate', type: 'enum', options: opts.map((v) => ({ value: v, label: v === 'scripted' ? 'scripted expert' : v })) }
}

function paramsOf(step: PipelineStep, values: Record<string, unknown>): StepParam[] {
  const out: StepParam[] = []
  for (const [name, def] of Object.entries(step.run?.params ?? {})) {
    // ids the step chose itself (an export's source dataset) are not edited here
    if (step.key === 'export' && name === 'source') continue
    const spec = name === 'target' && step.key === 'eval' ? targetSpec(def) : PARAMS[name]
    if (!spec) continue
    const v = values[name] ?? def
    out.push({ ...spec, name, value: spec.fromApi ? spec.fromApi(v) : (v as string | number | boolean) })
  }
  return out
}

// -------------------------------------------------------------------------------- job → panel
/** "HaMeR@0" → chip 0, "MediaPipe@cpu" → CPU, grouped: "MediaPipe on CPU · HaMeR · Gaze-LLE on chip 0". */
export function modelsWhere(models: string[] | undefined): string | null {
  if (!models?.length) return null
  const groups = new Map<string, string[]>()
  for (const m of models) {
    const [name, where = ''] = m.split('@')
    const place = where === 'cpu' ? 'CPU' : /^\d+$/.test(where) ? `chip ${where}` : where
    groups.set(place, [...(groups.get(place) ?? []), name])
  }
  return [...groups.entries()].map(([place, names]) => (place ? `${names.join(' · ')} on ${place}` : names.join(' · '))).join(' · ')
}

const STAGE_STATE: Record<string, ChecklistRow['state']> = { pending: 'pending', queued: 'pending', running: 'active', done: 'done', failed: 'failed', skipped: 'skipped', cancelled: 'failed' }

export function checklistOf(job: JobV2, counts: Record<string, { done: number; total: number; unit: string }>): ChecklistRow[] {
  return job.stages.map((s) => {
    const c = counts[s.name]
    const counter = c && c.unit !== 'fraction' && s.status === 'running' ? `${c.done.toLocaleString()}/${c.total.toLocaleString()} ${c.unit}` : null
    const detail = [s.status === 'running' ? counter : s.detail, modelsWhere(s.models)].filter(Boolean).join(' · ')
    return { key: s.name, label: s.label ?? s.name, state: STAGE_STATE[s.status] ?? 'pending', detail: detail || null, skipReason: s.status === 'skipped' ? s.detail : null, ms: s.ms ?? null }
  })
}

function useNow(active: boolean) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (!active) return
    const t = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(t)
  }, [active])
  return now
}

export const asFailure = (e: JobV2['error']): JobFailure | null => (e == null ? null : typeof e === 'string' ? { cause: e } : e)

export interface StepResult {
  /** The one-line result shown on a folded panel (default: the step's summary). */
  line?: ReactNode
  /** Everything else, shown when the panel is open and the step is done. */
  body?: ReactNode
  /** What the step works on, shown whenever the panel is open (not only once it ran). */
  input?: ReactNode
}

/**
 * A backend pipeline step (CONTRACT 2) as a step panel: the command it gives (or the backend's
 * preview of it with edited params, DECISIONS 25), Run with the edited params, Cancel, and the
 * job's checklist, counted progress, live log and failure card.
 */
export function PipelineStepPanel({
  step,
  index,
  skillId,
  next,
  needs,
  result,
  summary,
  statusLabels,
  menu: extraMenu = [],
  adjustParams,
}: {
  step: PipelineStep
  index: number
  /** The skill the step belongs to; null for the box's steps. */
  skillId: string | null
  next?: boolean
  /** What a step without a command waits for ("03 Build a dataset"). */
  needs?: string | null
  result?: (step: PipelineStep, job: JobV2 | null) => StepResult
  summary?: ReactNode
  /** Words for the states, e.g. Serving or Down for a model group. */
  statusLabels?: Partial<Record<StepStatus, string>>
  menu?: { text: string; onSelect: () => void }[]
  /** Params that follow others (an ONNX export takes a training run as its source, the rest a dataset). */
  adjustParams?: (params: Record<string, unknown>) => Record<string, unknown>
}) {
  const navigate = useNavigate()
  const [edits, setEdits] = useState<Record<string, unknown>>({})
  /** Why the last Run did not start, and what the backend says to do instead. */
  const [refusal, setRefusal] = useState<{ message: string; next: string | null } | null>(null)
  /** Jobs this panel started: a failure of one is announced even if it failed before we saw it run. */
  const startedHere = useRef(new Set<string>())
  const [startedJob, setStartedJob] = useState<string | null>(null)
  const [logOpen, setLogOpen] = useState(false)
  const runStep = useRunStep()
  const cancel = useCancelJob()

  // Follow the job the step names, or the one this panel just started (until the step catches up).
  // A step may stop naming a job it ran (a cancelled task check): keep showing the last one seen.
  const [seenJob, setSeenJob] = useState<string | null>(null)
  useEffect(() => {
    if (step.job_id) setSeenJob(step.job_id)
  }, [step.job_id])
  const jobId = startedJob && startedJob !== step.job_id && runStep.isSuccess ? startedJob : (step.job_id ?? seenJob)
  useEffect(() => {
    if (startedJob && step.job_id === startedJob) setStartedJob(null)
  }, [step.job_id, startedJob])
  const feed = useJobFeed(jobId, jobId != null && startedHere.current.has(jobId))
  const job = feed.job && feed.job.id === jobId ? feed.job : null

  const defaults = step.run?.params
  const edited = Object.keys(edits).some((k) => JSON.stringify(edits[k]) !== JSON.stringify(defaults?.[k]))
  const runParams = useMemo(() => {
    const p = { ...(defaults ?? {}), ...edits }
    return adjustParams ? adjustParams(p) : p
  }, [defaults, edits, adjustParams])
  const preview = useCommandPreview(skillId, step.key, edited && skillId ? runParams : null)

  // The panel's state: the live job when there is one, else the step's own. A step waits when the
  // backend says so (DECISIONS 34) or has no command yet (its input does not exist).
  const waits = step.status === 'waiting' || (step.status === 'idle' && (!step.command || (!step.run && /^needs\b/i.test(step.summary))))
  let status: StepStatus = waits ? 'waiting' : (step.status as StepStatus)
  if (job && !isFinal(job.status)) status = job.status === 'cancelling' ? 'running' : (job.status as StepStatus)
  else if (job && (job.status === 'failed' || job.status === 'cancelled') && step.status !== 'running' && step.status !== 'queued' && step.status !== 'waiting') status = job.status
  // the job's own snapshot is fresher than a step that still says it runs
  else if (job && job.id === step.job_id && (step.status === 'running' || step.status === 'queued')) status = job.status as StepStatus
  // a job this panel follows finished while the step itself names none (the run-all panel)
  else if (job && job.status === 'done' && step.status === 'idle' && !step.job_id) status = 'done'
  if (runStep.isPending) status = 'queued'
  const active = status === 'running' || status === 'queued'
  const now = useNow(active)

  const stage = job?.stages.find((s) => s.name === job.stage)
  const count = job?.stage ? feed.progress[job.stage] : undefined
  const startedAt = job?.started_at ? Date.parse(job.started_at) : null
  const finishedAt = job?.finished_at ? Date.parse(job.finished_at) : null
  const took = startedAt && finishedAt ? formatDuration(finishedAt - startedAt) : null
  let detail: string | null = null
  if (job?.status === 'cancelling') detail = 'cancelling…'
  else if (status === 'running') {
    const counter = count && count.unit !== 'fraction' ? `${count.done.toLocaleString()}/${count.total.toLocaleString()} ${count.unit}` : null
    detail = [stage?.label ?? stage?.name, counter, startedAt ? formatDuration(now - startedAt, { min: 0 }) : null].filter(Boolean).join(' · ')
  } else if (status === 'queued') detail = 'waiting for its turn'
  else if (status === 'done' && took) detail = `in ${took}`

  const res = result?.(step, job) ?? {}
  const command = preview.command ?? step.command

  const run = async () => {
    if (!step.run) return
    const body: Record<string, unknown> = {}
    for (const [k, v] of Object.entries(runParams)) body[k] = PARAMS[k]?.toApi && typeof v !== 'object' ? PARAMS[k].toApi!(v as string) : v
    setRefusal(null)
    try {
      const out = await runStep.mutateAsync({ run: step.run, params: body, step })
      startedHere.current.add(out.job_id)
      setStartedJob(out.job_id)
      setEdits({})
    } catch (e) {
      // a refusal (501 not in this build, 409 not ready) says what to do instead: keep it on the panel
      const next = e instanceof ApiError && typeof e.detail.next_step === 'string' ? e.detail.next_step : null
      setRefusal({ message: e instanceof ApiError ? e.message : String(e), next })
    }
  }
  const copyLog = async () => {
    const how = await copyText(feed.lines.map(formatLogLine).join('\n'))
    if (how === 'failed' || how === 'selected') addToast({ variant: 'danger', timeout: false, content: "Couldn't copy the log. Open the full log and select it." })
  }

  return (
    <>
      <StepPanel
        stepKey={step.key === 'serve' ? `serve-${step.group ?? index}` : step.key}
        index={index}
        title={step.title}
        summary={summary ?? step.description}
        runsOn={step.runs_on}
        status={status}
        statusLabel={statusLabels?.[status]}
        next={next}
        needs={needs}
        detail={detail}
        command={command}
        commandNote={
          !step.command || !edited
            ? undefined
            : preview.pending
              ? 'Updating the command for your settings…'
              : preview.error || !preview.command
                ? 'This edit is not shown in the command above; the job records the exact command it runs.'
                : [
                  'With your settings. The job records the exact command it runs.',
                  preview.unrendered.length ? `${preview.unrendered.join(', ')} ${preview.unrendered.length === 1 ? 'goes' : 'go'} to the job but ${preview.unrendered.length === 1 ? 'has' : 'have'} no flag here.` : '',
                ]
                  .filter(Boolean)
                  .join(' ')
        }
        params={step.run ? paramsOf(step, edits) : undefined}
        onParamChange={(name, v) => {
          setRefusal(null)
          setEdits((e) => ({ ...e, [name]: v }))
        }}
        checklist={job ? checklistOf(job, feed.progress) : undefined}
        progress={count && count.unit !== 'fraction' && status === 'running' ? count : null}
        log={jobId ? feed.lines : undefined}
        error={status === 'failed' ? asFailure(job?.error ?? null) ?? (step.summary ? { cause: step.summary } : null) : null}
        errorLive={feed.failedWhileWatching}
        resultLine={status === 'waiting' ? null : (res.line ?? (step.summary || null))}
        result={status === 'done' ? res.body : undefined}
        input={res.input}
        jobId={jobId}
        lastRunCommand={job && isFinal(job.status) ? job.cli : null}
        notice={
          refusal && (
            <Admonition variant="warning" role="alert" data-testid={`step-${step.key}-refusal`}>
              <div className="flex flex-col gap-vesper-2">
                <Typography as="span" variant="copy-sm">
                  {step.title} did not start: {refusal.message}
                </Typography>
                {refusal.next &&
                  (/^tt\s/.test(refusal.next) ? (
                    <CommandBlock command={refusal.next} label="Next step" testId={`step-${step.key}-next-step`} />
                  ) : (
                    <Typography as="span" variant="copy-sm" data-testid={`step-${step.key}-next-step`}>
                      Instead: {refusal.next}.
                    </Typography>
                  ))}
              </div>
            </Admonition>
          )
        }
        duration={took}
        starting={runStep.isPending}
        onRun={step.run && step.command ? run : undefined}
        onRetry={step.run && step.command ? run : undefined}
        onCancel={jobId && !isFinal(job?.status) && job?.status !== 'cancelling' ? () => cancel.mutate(jobId) : undefined}
        onFullLog={
          jobId
            ? () => {
                setLogOpen(true)
                if (job?.status === 'failed') markSeen(jobId)
              }
            : undefined
        }
        onCopyLog={feed.lines.length ? copyLog : undefined}
        menu={[
          ...extraMenu,
          ...(jobId ? [{ text: 'View full log', onSelect: () => setLogOpen(true) }, { text: 'Open in Runs', onSelect: () => navigate(`/runs?job=${jobId}`) }] : []),
          ...(feed.lines.length ? [{ text: 'Copy log', onSelect: () => void copyLog() }] : []),
          ...(edited ? [{ text: 'Reset to defaults', onSelect: () => setEdits({}) }] : []),
        ]}
      />
      {jobId && (
        <JobLogModal
          open={logOpen}
          onOpenChange={setLogOpen}
          title={step.title}
          description={job?.cli ?? step.command ?? jobId}
          lines={feed.lines}
          live={feed.live}
          focusLine={job?.status === 'failed' ? (asFailure(job.error)?.log_line ?? null) : null}
          logsCommand={step.logs_command}
        />
      )}
    </>
  )
}
