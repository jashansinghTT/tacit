// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useRef, useState, type DragEvent } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { Tag, type TagVariant } from '@tenstorrent/vesper/tag'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Typography } from '@tenstorrent/vesper/typography'
import { addToast } from '@tenstorrent/vesper/toast'
import { api, type Audit, type AuditStep, type Skill } from '@/lib/api'
import { ApiError } from '@/lib/api/client'
import { useAudit, useAudits } from '@/lib/api/queries'
import type { JobFailure, JobV2 } from '@/lib/api/types'
import { cn } from '@/lib/cn'
import { formatDuration } from '@/lib/duration'
import { fmtClock } from '@/lib/format'
import { isFinal, useCancelJob, useCommandPreview, useJobFeed } from '@/lib/jobs'
import { EmptyState } from '@/components/ui/EmptyPill'
import { FootageLine } from '@/components/media/FootageLine'
import { JobLogModal } from '@/components/step/JobLogModal'
import { modelsWhere } from '@/components/step/PipelineStepPanel'
import { StepPanel, type ChecklistRow } from '@/components/step/StepPanel'
import type { StepStatus } from '@/components/step/status'

const first = (name: string) => name.split(' ')[0] || name
const two = (n: number) => String(n).padStart(2, '0')
const when = (iso: string) => new Date(iso).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
const pct = (v: number | null | undefined) => (v == null ? '---' : `${Math.round(v * 100)}%`)

const STATUS: Record<AuditStep['status'], { label: string; variant: TagVariant }> = {
  done: { label: 'Done', variant: 'success-subtle' },
  out_of_order: { label: 'Out of order', variant: 'warning-subtle' },
  missing: { label: 'Missing', variant: 'danger-subtle' },
}

const STAGE_STATE: Record<string, ChecklistRow['state']> = { pending: 'pending', queued: 'pending', running: 'active', done: 'done', failed: 'failed', skipped: 'skipped', cancelled: 'failed' }

function checklistOf(job: JobV2): ChecklistRow[] {
  return job.stages.map((s) => ({
    key: s.name,
    label: s.label ?? s.name,
    state: STAGE_STATE[s.status] ?? 'pending',
    detail: [s.status === 'running' ? null : s.detail, modelsWhere(s.models)].filter(Boolean).join(' · ') || null,
    skipReason: s.status === 'skipped' ? s.detail : null,
    ms: s.ms ?? null,
  }))
}

const asFailure = (e: JobV2['error']): JobFailure | null => (e == null ? null : typeof e === 'string' ? { cause: e } : e)

/** The worker's recorded run: dropped or chosen, video files only. */
function VideoDrop({ file, onFile, disabled }: { file: File | null; onFile: (f: File | null) => void; disabled: boolean }) {
  const input = useRef<HTMLInputElement>(null)
  const [over, setOver] = useState(false)
  const [wrong, setWrong] = useState(false)
  const take = (f: File | undefined) => {
    if (!f) return
    setWrong(!f.type.startsWith('video/'))
    if (f.type.startsWith('video/')) onFile(f)
  }
  return (
    <div className="flex flex-col gap-vesper-2">
      <Typography as="span" variant="label-sm" className="text-vesper-text-secondary" aria-hidden>
        The worker's run
      </Typography>
      <button
        type="button"
        disabled={disabled}
        onClick={() => input.current?.click()}
        onDragOver={(e: DragEvent) => {
          e.preventDefault()
          setOver(true)
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e: DragEvent) => {
          e.preventDefault()
          setOver(false)
          take(e.dataTransfer.files?.[0])
        }}
        className={cn(
          'flex flex-col items-start gap-vesper-1 rounded-vesper-2 border border-dashed px-vesper-4 py-vesper-4 text-left outline-none transition-colors duration-vesper-fast focus-visible:shadow-vesper-focus-ring disabled:opacity-60',
          over ? 'border-vesper-border-accent-base bg-vesper-background-accent-subtle' : 'border-vesper-border-secondary hover:bg-vesper-tint-neutral-100',
        )}
        data-testid="audit-drop"
      >
        <Typography as="span" variant="copy-sm" className="text-vesper-text-primary">
          <span className="sr-only">The worker's run: </span>
          {file ? file.name : 'Drop the run video here, or choose a file'}
        </Typography>
        <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
          {file ? `${(file.size / 1e6).toFixed(1)} MB` : 'MP4 or MOV, recorded on the line from about the same angle as the expert. It stays on this box.'}
        </Typography>
      </button>
      <input ref={input} type="file" accept="video/*" className="hidden" onChange={(e) => take(e.target.files?.[0])} data-testid="audit-file" />
      {wrong && (
        <Typography variant="copy-xs" role="alert" className="text-vesper-text-error">
          That is not a video file.
        </Typography>
      )}
    </div>
  )
}

/** The expert's gaze targets for the step, each marked by whether the worker looked there too. */
function GazeCell({ g }: { g: AuditStep['gaze_check'] }) {
  if (!g || (!g.expert_looked_at.length && !g.worker_looked_at.length)) return <span className="text-vesper-text-tertiary">---</span>
  const seen = new Set(g.worker_looked_at)
  const extra = g.worker_looked_at.filter((x) => !g.expert_looked_at.includes(x))
  return (
    <span className="flex flex-col gap-vesper-1">
      <span className="flex flex-wrap items-center gap-vesper-1">
        {g.expert_looked_at.map((t) => {
          const ok = !g.worker_looked_at.length ? null : seen.has(t)
          return (
            <Tag key={t} size="sm" variant={ok === null ? 'default' : ok ? 'success-subtle' : 'warning-subtle'}>
              {t}
              <span className="sr-only">{ok === null ? '' : ok ? ': the worker looked here too' : ': the worker did not look here'}</span>
            </Tag>
          )
        })}
      </span>
      {extra.length > 0 && (
        <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
          worker also: {extra.join(', ')}
        </Typography>
      )}
    </span>
  )
}

function SideVideo({ label, src, seekTo, seekKey, testId }: { label: string; src: string | null | undefined; seekTo: number | null; seekKey: number; testId: string }) {
  const ref = useRef<HTMLVideoElement>(null)
  useEffect(() => {
    const v = ref.current
    if (!v || seekTo === null) return
    v.currentTime = seekTo
    void v.play().catch(() => undefined)
  }, [seekTo, seekKey])
  return (
    <figure className="flex min-w-0 flex-col gap-vesper-2">
      <figcaption>
        <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
          {label}
        </Typography>
      </figcaption>
      <div className="relative aspect-video overflow-hidden rounded-vesper-2 bg-tt-robotics-media">
        {src ? (
          <video ref={ref} src={src} className="size-full object-contain" controls muted playsInline preload="metadata" aria-label={label} data-testid={testId} />
        ) : (
          <span className="absolute inset-0 grid place-items-center font-vesper-mono text-[0.75rem] text-vesper-static-white/80">No video</span>
        )}
      </div>
    </figure>
  )
}

const cell = 'px-vesper-3 py-vesper-3 align-top'

/** One audit: the narrative, the counts, both videos side by side and the step table. */
function AuditReport({ skill, audit }: { skill: Skill; audit: Audit }) {
  const [seek, setSeek] = useState<{ expert: number | null; worker: number | null; key: number }>({ expert: null, worker: null, key: 0 })
  const s = audit.summary
  const go = (st: AuditStep) => setSeek((k) => ({ expert: skill.steps.find((x) => x.index === st.index)?.t_start ?? null, worker: st.run_t, key: k.key + 1 }))
  return (
    <section className="flex flex-col gap-vesper-6" aria-labelledby="audit-report-title" data-testid="audit-report">
      <div className="flex flex-col gap-vesper-3">
        <div className="flex flex-wrap items-baseline justify-between gap-vesper-3">
          <Typography as="h2" id="audit-report-title" variant="heading-xs">
            {audit.worker}'s run
          </Typography>
          <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary">
            {when(audit.created_at)} · against {skill.expert.name}
          </Typography>
        </div>
        <div className="flex flex-wrap items-center gap-vesper-2" data-testid="audit-summary">
          <Typography as="span" variant="heading-sm" className="mr-vesper-2 font-vesper-mono tabular-nums">
            {pct(s?.score)}
            <span className="sr-only"> match with the expert</span>
          </Typography>
          {s && (
            <>
              <Tag size="sm" variant="success-subtle">
                {s.done} done
              </Tag>
              <Tag size="sm" variant={s.out_of_order ? 'warning-subtle' : 'default'}>
                {s.out_of_order} out of order
              </Tag>
              <Tag size="sm" variant={s.missing ? 'danger-subtle' : 'default'}>
                {s.missing} missing
              </Tag>
              <Tag size="sm" variant={s.gaze_checks_ok < s.steps_total - s.missing ? 'warning-subtle' : 'default'}>
                {s.gaze_checks_ok} of {s.steps_total - s.missing} gaze checks passed
              </Tag>
            </>
          )}
        </div>
        <Typography variant="copy-sm" className="max-w-3xl text-vesper-text-primary" data-testid="audit-narrative">
          {audit.narrative ?? 'No narrative for this audit.'}
        </Typography>
      </div>

      <div className="grid gap-vesper-4 md:grid-cols-2">
        <SideVideo label={`${audit.worker}'s run`} src={audit.video} seekTo={seek.worker} seekKey={seek.key} testId="audit-video-worker" />
        <div className="flex min-w-0 flex-col gap-vesper-2">
          <SideVideo label={`${skill.expert.name}, the expert`} src={skill.source.video} seekTo={seek.expert} seekKey={seek.key} testId="audit-video-expert" />
          <FootageLine skill={skill} />
        </div>
      </div>

      <div className="overflow-x-auto rounded-vesper-4 bg-vesper-background-secondary p-vesper-4">
        <table className="w-full min-w-[48rem] border-separate border-spacing-0" aria-label={`Step by step: ${audit.worker} against ${skill.expert.name}`} data-testid="audit-steps">
          <thead>
            <tr>
              {['Step', 'Status', 'Match', 'Time, expert vs worker', 'Gaze: where the expert looked', ''].map((h, i) => (
                <th key={h || i} scope="col" className="border-b border-vesper-border-secondary px-vesper-3 pb-vesper-3 text-left font-normal">
                  <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
                    {h || <span className="sr-only">Jump</span>}
                  </Typography>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="[&>tr:first-child>td]:pt-vesper-4">
            {audit.steps.map((st) => {
              const meta = STATUS[st.status] ?? STATUS.done
              const slow = st.expert_seconds && st.run_seconds ? st.run_seconds / st.expert_seconds > 1.5 : false
              return (
                <tr key={st.index} className="odd:[&>td]:bg-vesper-tint-neutral-200 [&>td:first-child]:rounded-l-vesper-2 [&>td:last-child]:rounded-r-vesper-2" data-testid={`audit-step-${st.index}`} data-status={st.status}>
                  <td className={cell}>
                    <Typography as="span" variant="copy-sm" className="flex gap-vesper-2">
                      <span className="font-vesper-mono text-vesper-text-tertiary">{two(st.index)}</span>
                      {st.title}
                    </Typography>
                  </td>
                  <td className={cell}>
                    <Tag size="sm" variant={meta.variant}>
                      {meta.label}
                    </Tag>
                  </td>
                  <td className={cell}>
                    <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                      {pct(st.score)}
                    </Typography>
                  </td>
                  <td className={cell}>
                    <Typography as="span" variant="copy-sm-mono" className="whitespace-nowrap tabular-nums">
                      {st.expert_seconds?.toFixed(1) ?? '---'} s vs <span className={slow ? 'text-vesper-text-warning' : undefined}>{st.run_seconds?.toFixed(1) ?? '---'} s</span>
                      {slow && <span className="sr-only"> (slower than the expert)</span>}
                    </Typography>
                  </td>
                  <td className={cell}>
                    <GazeCell g={st.gaze_check} />
                  </td>
                  <td className={cn(cell, 'text-right')}>
                    <TextButton size="sm" variant="subtle" onClick={() => go(st)} aria-label={`Play step ${st.index} in both videos`}>
                      {st.run_t !== null ? fmtClock(st.run_t) : 'Expert'}
                    </TextButton>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </section>
  )
}

/**
 * Skill → Audit (design brief 9): a step panel that compares a worker's recorded run with the skill as a
 * job (decode, perceive, align, report), the audit it produced, and every past audit below.
 */
export function AuditTab({ skill }: { skill: Skill }) {
  const qc = useQueryClient()
  const audits = useAudits(skill.id)
  const [file, setFile] = useState<File | null>(null)
  const [worker, setWorker] = useState('')
  const [run, setRun] = useState<{ jobId: string; auditId: string; command: string | null } | null>(null)
  const [starting, setStarting] = useState(false)
  const [selected, setSelected] = useState<string | null>(null)
  const [logOpen, setLogOpen] = useState(false)
  const cancel = useCancelJob()
  const feed = useJobFeed(run?.jobId)
  const job = feed.job && feed.job.id === run?.jobId ? feed.job : null
  // The command the audit would run, from the backend's renderer (CONTRACT 2 preview); the job's own once it starts.
  const editable = !run || isFinal(job?.status)
  const preview = useCommandPreview(skill.id, 'audit', file && editable ? { video: file.name, worker: worker.trim() || null } : null)

  let status: StepStatus = 'idle'
  if (starting) status = 'queued'
  else if (job) status = job.status === 'cancelling' ? 'running' : (job.status as StepStatus)

  // When the job ends, show the audit it made.
  const finished = job && isFinal(job.status) ? job.status : null
  useEffect(() => {
    if (!finished || !run) return
    void qc.invalidateQueries({ queryKey: ['audits', skill.id] })
    if (finished === 'done') setSelected(run.auditId)
  }, [finished, run, qc, skill.id])

  const start = async () => {
    if (!file) return
    setStarting(true)
    try {
      const r = (await api.startAudit(skill.id, file, worker.trim() || 'Unnamed worker')) as { job_id: string; audit_id: string; command?: string }
      setRun({ jobId: r.job_id, auditId: r.audit_id, command: r.command ?? null })
    } catch (e) {
      addToast({ variant: 'danger', timeout: false, content: `The audit did not start: ${e instanceof ApiError ? e.message : String(e)}` })
    } finally {
      setStarting(false)
    }
  }
  // The backend's preview for the form as it stands; while a job runs (or when the preview has nothing), the job's own.
  const previewing = editable && Boolean(file) && Boolean(preview.command)
  const command = previewing ? preview.command : (job?.cli ?? run?.command ?? null)
  const took = job?.started_at && job.finished_at ? formatDuration(Date.parse(job.finished_at) - Date.parse(job.started_at)) : null
  const current = selected ?? audits.data?.[0]?.id ?? null
  const audit = useAudit(skill.id, current)
  const name = first(skill.expert.name)

  return (
    <div className="mx-auto flex w-full max-w-tt-robotics-column flex-col gap-vesper-10 px-vesper-6 pb-vesper-16" data-testid="audit-tab">
      <StepPanel
        stepKey="audit"
        index={0}
        title="Audit a worker's run"
        summary={`Tracks the run with the same models, lines it up with ${name}'s steps and reports what was skipped, swapped or done without looking.`}
        status={status}
        next
        detail={status === 'running' ? (job?.stages.find((s) => s.name === job.stage)?.label ?? job?.stage ?? null) : status === 'done' && took ? `in ${took}` : null}
        command={command}
        commandNote={command ? (previewing ? 'Same as pressing Run.' : isFinal(job?.status) ? 'The command this audit ran.' : 'The command this audit runs.') : file ? 'The command shows when the audit starts.' : undefined}
        inputs={editable && <VideoDrop file={file} onFile={setFile} disabled={starting} />}
        params={editable ? [{ name: 'worker', label: "Worker's name", type: 'text', value: worker }] : undefined}
        onParamChange={(_, v) => setWorker(String(v))}
        checklist={job ? checklistOf(job) : undefined}
        log={run ? feed.lines : undefined}
        error={status === 'failed' ? asFailure(job?.error ?? null) : null}
        errorLive={feed.failedWhileWatching}
        resultLine={status === 'done' ? `Done. The audit of ${worker.trim() || 'the run'} is below.` : null}
        duration={took}
        starting={starting}
        onRun={editable && file ? start : undefined}
        onRetry={file ? () => void start() : undefined}
        onCancel={run && job && !isFinal(job.status) && job.status !== 'cancelling' ? () => cancel.mutate(run.jobId) : undefined}
        onFullLog={run ? () => setLogOpen(true) : undefined}
      />
      {run && (
        <JobLogModal open={logOpen} onOpenChange={setLogOpen} title="Audit a worker's run" description={command ?? run.jobId} lines={feed.lines} live={feed.live} logsCommand={null} />
      )}

      {audit.data ? (
        <AuditReport skill={skill} audit={audit.data} />
      ) : audit.isLoading || audits.isLoading ? (
        <Skeleton height={320} className="rounded-vesper-2" />
      ) : (
        <EmptyState title="No run audited yet" testId="audit-empty">
          Upload a worker's run above. Each of {name}'s steps comes back marked done, out of order or missing, with how long it took and whether the worker looked where {name} did.
        </EmptyState>
      )}

      {(audits.data?.length ?? 0) > 0 && (
        <section className="flex flex-col gap-vesper-4" aria-labelledby="audit-past-title" data-testid="audit-list">
          <Typography as="h2" id="audit-past-title" variant="heading-xs">
            Past audits
          </Typography>
          <div className="overflow-x-auto rounded-vesper-4 bg-vesper-background-secondary p-vesper-4">
            <table className="w-full min-w-[36rem] border-separate border-spacing-0" aria-label="Past audits">
              <thead>
                <tr>
                  {['Worker', 'When', 'Match', 'Done', 'Out of order', 'Missing', ''].map((h, i) => (
                    <th key={h || i} scope="col" className="border-b border-vesper-border-secondary px-vesper-3 pb-vesper-3 text-left font-normal">
                      <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
                        {h || <span className="sr-only">Open</span>}
                      </Typography>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="[&>tr:first-child>td]:pt-vesper-3">
                {audits.data!.map((a) => (
                  <tr key={a.id} className={cn('[&>td:first-child]:rounded-l-vesper-2 [&>td:last-child]:rounded-r-vesper-2', a.id === current && '[&>td]:bg-vesper-tint-neutral-300')} data-testid={`audit-item-${a.id}`} aria-current={a.id === current ? 'true' : undefined}>
                    <td className="px-vesper-3 py-vesper-2">
                      <Typography as="span" variant="label-md">
                        {a.worker}
                      </Typography>
                    </td>
                    <td className="px-vesper-3 py-vesper-2">
                      <Typography as="span" variant="copy-sm-mono" className="text-vesper-text-secondary">
                        {when(a.created_at)}
                      </Typography>
                    </td>
                    {[pct(a.summary?.score), a.summary?.done ?? '---', a.summary?.out_of_order ?? '---', a.summary?.missing ?? '---'].map((v, i) => (
                      <td key={i} className="px-vesper-3 py-vesper-2">
                        <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                          {v}
                        </Typography>
                      </td>
                    ))}
                    <td className="px-vesper-3 py-vesper-2 text-right">
                      {a.id !== current && (
                        <TextButton size="sm" variant="contrast" onClick={() => setSelected(a.id)} aria-label={`Open the audit of ${a.worker}, ${when(a.created_at)}`}>
                          Open
                        </TextButton>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  )
}
