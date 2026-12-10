// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQueries } from '@tanstack/react-query'
import { Button } from '@tenstorrent/vesper/button'
import { Chip } from '@tenstorrent/vesper/chip'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { CircleAdd, Ellipses, Search } from '@tenstorrent/vesper/icons'
import { Menu } from '@tenstorrent/vesper/menu'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import { useSkills } from '@/lib/api/queries'
import type { PipelineStep, SkillSummary, VerificationStatus } from '@/lib/api/types'
import { v2 } from '@/lib/api/v2'
import { qk2 } from '@/lib/jobs'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { EmptyState } from '@/components/ui/EmptyPill'
import { PipelineDots, type DotState } from '@/components/ui/PipelineDots'
import { DeleteSkillModal, RenameSkillModal } from '@/components/skill/SkillDialogs'
import { MONO_STATUS } from '@/components/step/status'

type Filter = 'all' | 'processing' | 'ready' | 'failed'
const FILTERS: { key: Filter; label: string }[] = [
  { key: 'all', label: 'All' },
  { key: 'processing', label: 'Processing' },
  { key: 'ready', label: 'Ready' },
  { key: 'failed', label: 'Failed' },
]

/** Short names for the steps, for the pipeline dots' accessible name. */
const STEP_NAME: Record<string, string> = { skill: 'Process', task: 'Task', dataset: 'Dataset', train: 'Train', eval: 'Evaluate', export: 'Export', deploy: 'Deploy' }

const VERIFIED: Record<VerificationStatus, { state: StatusIndicatorState; label: string }> = {
  verified: { state: 'ready', label: 'Verified' },
  suspect: { state: 'error', label: 'Suspect' },
  pending: { state: 'cancelled', label: 'Pending' },
}

function dot(status: PipelineStep['status']): DotState {
  if (status === 'done') return 'done'
  if (status === 'running' || status === 'queued') return 'running'
  if (status === 'failed') return 'failed'
  return 'idle'
}

/** The robot result in short: the success count of the newest evaluation ("97/100"). */
function robotResult(steps: PipelineStep[] | undefined): string | null {
  const ev = steps?.find((s) => s.key === 'eval')
  if (!ev) return null
  if (ev.status === 'running' || ev.status === 'queued') return 'running'
  if (ev.status !== 'done') return null
  return /(\d+)\/(\d+)/.exec(ev.summary)?.[0] ?? null
}

const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })

const cell = 'px-vesper-4 py-vesper-3 whitespace-nowrap'

/**
 * Skills (`/skills`): every skill in TT Studio's table, with search and status filters (design brief 9).
 * The pipeline column shows each skill's steps from its pipeline; Robot is its newest evaluation.
 */
export default function SkillsPage() {
  const navigate = useNavigate()
  const skills = useSkills()
  const [q, setQ] = useState('')
  const [filter, setFilter] = useState<Filter>('all')
  const [renaming, setRenaming] = useState<SkillSummary | null>(null)
  const [deleting, setDeleting] = useState<SkillSummary | null>(null)

  const all = useMemo(() => [...(skills.data ?? [])].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at)), [skills.data])
  const rows = all.filter((s) => (filter === 'all' || s.status === filter) && (!q.trim() || s.title.toLowerCase().includes(q.trim().toLowerCase())))
  const pipes = useQueries({
    queries: all.map((s) => ({ queryKey: qk2.skillPipeline(s.id), queryFn: () => v2.skillPipeline(s.id), staleTime: 30_000 })),
  })
  const pipeOf = (id: string) => pipes[all.findIndex((s) => s.id === id)]?.data
  const counts = (f: Filter) => (f === 'all' ? all.length : all.filter((s) => s.status === f).length)

  if (skills.isSuccess && all.length === 0) {
    return (
      <div data-testid="page-skills" className="px-vesper-6">
        <EmptyState
          title="No skills yet"
          action={
            <Button as={Link} to="/new" size="sm" iconLeft={<CircleAdd />}>
              New skill
            </Button>
          }
          command={<CommandBlock command="tt robotics demo skill ingest <video>" label="Example command" note="Or from a terminal on the box." />}
        >
          Record or upload a video of an expert doing the task. TT-Robotics turns it into steps with the reasons behind them, a lesson, and a task a robot can learn.
        </EmptyState>
      </div>
    )
  }

  return (
    <div data-testid="page-skills" className="flex flex-col gap-vesper-6 pb-vesper-16">
      <div className="flex flex-wrap items-center gap-vesper-4 px-vesper-6 pt-vesper-6 lg:px-vesper-10">
        <TextInput
          size="sm"
          type="search"
          iconLeft={<Search />}
          placeholder="Search skills"
          aria-label="Search skills"
          value={q}
          onChange={(e) => setQ(e.currentTarget.value)}
          className="w-64"
          data-testid="skills-search"
        />
        <div className="flex flex-wrap items-center gap-vesper-2" role="group" aria-label="Show skills that are">
          {FILTERS.map((f) => (
            <Chip key={f.key} size="sm" selected={filter === f.key} onChange={() => setFilter(f.key)} data-testid={`skills-filter-${f.key}`}>
              {f.label} <span className="font-vesper-mono tabular-nums opacity-70">{counts(f.key)}</span>
            </Chip>
          ))}
        </div>
        <Button as={Link} to="/new" variant="subtle" size="sm" iconLeft={<CircleAdd />} className="ml-auto">
          New skill
        </Button>
      </div>

      <div className="px-vesper-6 lg:px-vesper-10">
        <div className="overflow-x-auto rounded-vesper-4 bg-vesper-background-secondary p-vesper-6">
          <table className="w-full min-w-[56rem] border-separate border-spacing-0 [&_td_.vesper-typography]:whitespace-nowrap" aria-label="Skills" data-testid="skills-table">
            <thead>
              <tr>
                {['Skill', 'Expert', 'Pipeline', 'Steps', '3D check', 'Robot', 'Made', ''].map((h, i) => (
                  <th key={h || i} scope="col" className="border-b border-vesper-border-secondary px-vesper-4 pb-vesper-4 text-left font-normal">
                    <Typography as="span" variant="label-md" className="text-vesper-text-secondary">
                      {h || <span className="sr-only">Actions</span>}
                    </Typography>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="[&>tr:first-child>td]:pt-vesper-4">
              {skills.isLoading &&
                [0, 1, 2, 3].map((i) => (
                  <tr key={i}>
                    <td colSpan={8} className="px-vesper-4 py-vesper-2">
                      <Skeleton height={40} />
                    </td>
                  </tr>
                ))}
              {skills.isSuccess && rows.length === 0 && (
                <tr>
                  <td colSpan={8} className="h-72 text-center">
                    <EmptyState title="No skills match" className="py-vesper-8">
                      Clear the search or pick another filter.
                    </EmptyState>
                  </td>
                </tr>
              )}
              {rows.map((s) => {
                const steps = pipeOf(s.id)
                const robot = robotResult(steps)
                const v = VERIFIED[s.verification_status] ?? VERIFIED.pending
                return (
                  <tr key={s.id} data-testid={`skill-row-${s.id}`} className="odd:[&>td]:bg-vesper-tint-neutral-200 [&>td:first-child]:rounded-l-vesper-2 [&>td:last-child]:rounded-r-vesper-2">
                    <td className={cell}>
                      <Typography
                        as={Link}
                        to={`/skills/${s.id}`}
                        variant="label-md"
                        className="rounded-vesper-half text-vesper-text-primary outline-none hover:underline focus-visible:shadow-vesper-focus-ring"
                        data-testid={`skill-link-${s.id}`}
                      >
                        {s.title}
                      </Typography>
                    </td>
                    <td className={cell}>
                      <Typography as="span" variant="copy-sm" className="text-vesper-text-secondary">
                        {s.expert?.name ?? '---'}
                      </Typography>
                    </td>
                    <td className={cell}>
                      {steps ? (
                        <PipelineDots steps={steps.map((st) => ({ title: STEP_NAME[st.key] ?? st.title, state: dot(st.status) }))} />
                      ) : s.status === 'processing' ? (
                        <StatusIndicator as="span" state="progress" animated label="Processing" className={MONO_STATUS} />
                      ) : (
                        <Skeleton width={160} height={6} />
                      )}
                    </td>
                    <td className={cell}>
                      <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                        {s.steps_count || '---'}
                      </Typography>
                    </td>
                    <td className={cell}>
                      <StatusIndicator as="span" state={v.state} label={v.label} className={MONO_STATUS} />
                    </td>
                    <td className={cell}>
                      <Typography as="span" variant="copy-sm-mono" className="tabular-nums" data-testid={`skill-robot-${s.id}`}>
                        {robot ?? '---'}
                      </Typography>
                    </td>
                    <td className={cell}>
                      <Typography as="span" variant="copy-sm-mono" className="text-vesper-text-secondary">
                        {day(s.created_at)}
                      </Typography>
                    </td>
                    <td className={`${cell} text-right`}>
                      <Menu
                        as={IconButton}
                        size="xs"
                        variant="ghost"
                        icon={<Ellipses />}
                        align="end"
                        aria-label={`Actions for ${s.title}`}
                        data-testid={`skill-menu-${s.id}`}
                        items={[
                          { text: 'Open lesson', onSelect: () => navigate(`/lessons/${s.id}`), style: s.status === 'ready' ? 'default' : 'disabled' },
                          { text: 'Rename', onSelect: () => setRenaming(s) },
                          { text: 'Delete', onSelect: () => setDeleting(s), style: 'danger' },
                        ]}
                      />
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
      <RenameSkillModal skill={renaming} onClose={() => setRenaming(null)} />
      <DeleteSkillModal skill={deleting} onClose={() => setDeleting(null)} />
    </div>
  )
}
