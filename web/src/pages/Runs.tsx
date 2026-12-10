// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Button } from '@tenstorrent/vesper/button'
import { Chip } from '@tenstorrent/vesper/chip'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { ArrowRight, Checkmark, CircleAdd, Copy, Reset } from '@tenstorrent/vesper/icons'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { Tag } from '@tenstorrent/vesper/tag'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { addToast } from '@tenstorrent/vesper/toast'
import { Typography } from '@tenstorrent/vesper/typography'
import { useSkills } from '@/lib/api/queries'
import type { JobV2 } from '@/lib/api/types'
import { v2 } from '@/lib/api/v2'
import { copyText } from '@/lib/clipboard'
import { cn } from '@/lib/cn'
import { formatDuration } from '@/lib/duration'
import { useJobFeed, useJobs } from '@/lib/jobs'
import { markSeen } from '@/lib/seen'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { EmptyState } from '@/components/ui/EmptyPill'
import { JobLogModal } from '@/components/step/JobLogModal'
import { StepStatusIndicator, type StepStatus } from '@/components/step/status'

/** Job kinds as people name the steps (CONTRACT 2 kinds, v1 kinds included). */
export const KIND: Record<string, string> = {
  process: 'Process',
  verify: 'Verify',
  audit: 'Audit',
  task_check: 'Task',
  dataset: 'Dataset',
  train_v2: 'Train',
  train: 'Train',
  eval: 'Evaluate',
  evaluate: 'Evaluate',
  export: 'Export',
  deploy: 'Deploy',
  soak: 'Deploy',
  // v3: the Robotics section's jobs
  serve: 'Serve',
  stop: 'Stop',
}
const KIND_FILTERS = ['Process', 'Task', 'Dataset', 'Train', 'Evaluate', 'Export', 'Audit']
const STATUS_FILTERS: { key: string; label: string }[] = [
  { key: 'running', label: 'Running' },
  { key: 'done', label: 'Done' },
  { key: 'failed', label: 'Failed' },
  { key: 'cancelled', label: 'Cancelled' },
]

/** "chip 0 · chip 2" from the stages' models (HaMeR@0), else CPU. */
function where(job: JobV2): string {
  const chips = new Set<string>()
  for (const s of job.stages) for (const m of s.models ?? []) {
    const at = m.split('@')[1]
    if (at && /^\d+$/.test(at)) chips.add(at)
  }
  return chips.size ? [...chips].sort().join(' · ') : 'CPU'
}

function panelStatus(s: JobV2['status']): StepStatus {
  return s === 'cancelling' ? 'running' : (s as StepStatus)
}

const when = (iso: string | null | undefined) =>
  iso ? new Date(iso).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }) : '---'

function CopyCommand({ command }: { command: string }) {
  const [done, setDone] = useState(false)
  useEffect(() => {
    if (!done) return
    const t = setTimeout(() => setDone(false), 2000)
    return () => clearTimeout(t)
  }, [done])
  return (
    <IconButton
      type="button"
      size="xs"
      variant="ghost"
      icon={done ? <Checkmark /> : <Copy />}
      aria-label={`Copy command: ${command}`}
      onClick={async () => {
        const how = await copyText(command)
        if (how === 'clipboard' || how === 'fallback') setDone(true)
        else addToast({ variant: 'danger', timeout: false, content: `Couldn't copy: ${command}` })
      }}
    />
  )
}

function LogModal({ job, onClose }: { job: JobV2; onClose: () => void }) {
  const feed = useJobFeed(job.id)
  const j = feed.job ?? job
  useEffect(() => {
    if (j.status === 'failed') markSeen(j.id)
  }, [j.id, j.status])
  const error = j.status === 'failed' && j.error && typeof j.error === 'object' ? j.error : null
  return (
    <JobLogModal
      open
      onOpenChange={(o) => !o && onClose()}
      title={`${KIND[j.kind] ?? j.kind} · ${j.id}`}
      description={j.cli ?? 'This v1 job has no single command.'}
      lines={feed.lines}
      live={feed.live}
      focusLine={error?.log_line ?? null}
    />
  )
}

const cell = 'px-vesper-4 py-vesper-3 whitespace-nowrap'

/**
 * Runs (`/runs`): every job, newest first, like TT Studio's Deployment History (design brief 9). Each
 * row has its exact command and opens its log (`?job=<id>`), live while it runs.
 */
export default function RunsPage() {
  const [params, setParams] = useSearchParams()
  const jobs = useJobs({ limit: 200 })
  const skills = useSkills()
  const [kinds, setKinds] = useState<Set<string>>(new Set())
  const [statuses, setStatuses] = useState<Set<string>>(new Set())
  // a running job's time ticks (the list only re-renders when its data changes)
  const [now, setNow] = useState(() => Date.now())
  const anyRunning = (jobs.data ?? []).some((j) => !j.finished_at && (j.status === 'running' || j.status === 'cancelling'))
  useEffect(() => {
    if (!anyRunning) return
    const t = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(t)
  }, [anyRunning])
  const openId = params.get('job')
  const all = useMemo(() => jobs.data ?? [], [jobs.data])
  const listed = all.find((j) => j.id === openId) ?? null
  // a link to a run older than the list still opens: fetch it by id
  const direct = useQuery({
    queryKey: ['v2', 'job', openId],
    queryFn: () => v2.job(openId!),
    enabled: Boolean(openId) && jobs.isSuccess && !listed,
    retry: false,
  })
  const open = listed ?? direct.data ?? null
  useEffect(() => {
    if (!direct.isError || !openId) return
    addToast({ variant: 'warning', timeout: 6000, content: `There is no run ${openId} on this box.` })
    setParams({}, { replace: true })
  }, [direct.isError, openId, setParams])
  const title = (id: string | null) => skills.data?.find((s) => s.id === id)?.title ?? id ?? '---'
  const rows = all.filter(
    (j) =>
      (kinds.size === 0 || kinds.has(KIND[j.kind] ?? j.kind)) &&
      (statuses.size === 0 || statuses.has(j.status === 'queued' || j.status === 'cancelling' ? 'running' : j.status)),
  )
  const toggle = (set: Set<string>, v: string, on: boolean) => {
    const next = new Set(set)
    if (on) next.add(v)
    else next.delete(v)
    return next
  }

  if (jobs.isSuccess && all.length === 0) {
    return (
      <div data-testid="page-runs" className="px-vesper-6">
        <EmptyState
          title="No runs yet"
          action={
            <Button as={Link} to="/new" size="sm" iconLeft={<CircleAdd />}>
              New skill
            </Button>
          }
          command={<CommandBlock command="tt robotics demo jobs" label="Jobs command" note="Lists the same jobs in a terminal on the box." />}
        >
          Every job TT-Robotics runs (turning a video into a skill, building a dataset, training, evaluating, exporting) shows up here with its command and its log.
        </EmptyState>
      </div>
    )
  }

  return (
    <div data-testid="page-runs" className="flex flex-col gap-vesper-6 pb-vesper-16">
      <div className="flex flex-wrap items-center gap-vesper-4 px-vesper-6 pt-vesper-6 lg:px-vesper-10">
        <div className="flex flex-wrap items-center gap-vesper-2" role="group" aria-label="Show steps">
          {KIND_FILTERS.map((k) => (
            <Chip key={k} size="sm" selected={kinds.has(k)} onChange={(on) => setKinds((s) => toggle(s, k, on))} data-testid={`runs-kind-${k.toLowerCase()}`}>
              {k}
            </Chip>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-vesper-2" role="group" aria-label="Show statuses">
          {STATUS_FILTERS.map((s) => (
            <Chip key={s.key} size="sm" selected={statuses.has(s.key)} onChange={(on) => setStatuses((x) => toggle(x, s.key, on))} data-testid={`runs-status-${s.key}`}>
              {s.label}
            </Chip>
          ))}
        </div>
        <Button
          type="button"
          size="sm"
          variant="subtle"
          className="ml-auto"
          iconLeft={<Reset className={cn(jobs.isFetching && 'animate-spin')} />}
          onClick={() => void jobs.refetch()}
          data-testid="runs-refresh"
        >
          Refresh
        </Button>
      </div>
      <div className="px-vesper-6 lg:px-vesper-10">
        <div className="overflow-x-auto rounded-vesper-4 bg-vesper-background-secondary p-vesper-6">
          <table className="w-full min-w-[60rem] border-separate border-spacing-0 [&_td_.vesper-typography]:whitespace-nowrap" aria-label="Runs" data-testid="runs-table">
            <thead>
              <tr>
                {['Step', 'Skill', 'Status', 'Command', 'Started', 'Took', 'Where', ''].map((h, i) => (
                  <th key={h || i} scope="col" className="border-b border-vesper-border-secondary px-vesper-4 pb-vesper-4 text-left font-normal">
                    <Typography as="span" variant="label-md" className="text-vesper-text-secondary">
                      {h || <span className="sr-only">Log</span>}
                    </Typography>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="[&>tr:first-child>td]:pt-vesper-4">
              {jobs.isLoading &&
                [0, 1, 2, 3].map((i) => (
                  <tr key={i}>
                    <td colSpan={8} className="px-vesper-4 py-vesper-2">
                      <Skeleton height={40} />
                    </td>
                  </tr>
                ))}
              {jobs.isSuccess && rows.length === 0 && (
                <tr>
                  <td colSpan={8} className="h-72 text-center">
                    <EmptyState title="No runs match" className="py-vesper-8">
                      Clear a filter to see more.
                    </EmptyState>
                  </td>
                </tr>
              )}
              {rows.map((j) => {
                const step = KIND[j.kind] ?? j.kind
                const started = j.started_at ? Date.parse(j.started_at) : null
                const ended = j.finished_at ? Date.parse(j.finished_at) : null
                return (
                  <tr key={j.id} data-testid={`run-row-${j.id}`} data-status={j.status} className="odd:[&>td]:bg-vesper-tint-neutral-200 [&>td:first-child]:rounded-l-vesper-2 [&>td:last-child]:rounded-r-vesper-2">
                    <td className={cell}>
                      <Tag size="sm">{step}</Tag>
                    </td>
                    <td className={cell}>
                      {j.skill_id ? (
                        <Typography
                          as={Link}
                          to={`/skills/${j.skill_id}`}
                          variant="copy-sm"
                          title={title(j.skill_id)}
                          className="block max-w-44 truncate rounded-vesper-half outline-none hover:underline focus-visible:shadow-vesper-focus-ring"
                        >
                          {title(j.skill_id)}
                        </Typography>
                      ) : (
                        '---'
                      )}
                    </td>
                    <td className={cell}>
                      <StepStatusIndicator status={panelStatus(j.status)} label={j.status === 'cancelling' ? 'Cancelling' : undefined} />
                    </td>
                    <td className={`${cell} max-w-[15rem]`}>
                      {j.cli ? (
                        <span className="flex items-center gap-vesper-1">
                          <Typography as="code" variant="copy-xs-mono" className="min-w-0 truncate" title={j.cli}>
                            {j.cli}
                          </Typography>
                          <CopyCommand command={j.cli} />
                        </span>
                      ) : (
                        <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
                          v1 job, no command
                        </Typography>
                      )}
                    </td>
                    <td className={cell}>
                      <Typography as="span" variant="copy-sm-mono" className="text-vesper-text-secondary">
                        {when(j.started_at ?? j.created_at)}
                      </Typography>
                    </td>
                    <td className={cell}>
                      <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                        {started ? (formatDuration(Math.max(0, (ended ?? now) - started), { min: 0 }) ?? '---') : '---'}
                      </Typography>
                    </td>
                    <td className={cell}>
                      <Typography as="span" variant="copy-sm-mono">
                        {where(j) === 'CPU' ? 'CPU' : where(j).includes('·') ? `chips ${where(j)}` : `chip ${where(j)}`}
                      </Typography>
                    </td>
                    <td className={`${cell} text-right`}>
                      <TextButton
                        type="button"
                        variant="contrast"
                        size="sm"
                        iconRight={<ArrowRight />}
                        onClick={() => setParams({ job: j.id })}
                        aria-label={`View log for ${step}${j.skill_id ? `, ${title(j.skill_id)}` : ''}`}
                        data-testid={`run-log-${j.id}`}
                      >
                        View log
                      </TextButton>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
      {open && <LogModal job={open} onClose={() => setParams({}, { replace: true })} />}
    </div>
  )
}
