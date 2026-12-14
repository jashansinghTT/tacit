// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useId, useMemo, type ComponentType, type SVGProps } from 'react'
import { Link, NavLink, useLocation, useMatch } from 'react-router-dom'
import { AIData, AIModel, AITask, AIVideoGen, CircleAdd, ClockCounterClockwise, Gear, OrgUniversity, QuietBox, Sidebar as SidebarIcon, Tenstorrent } from '@tenstorrent/vesper/icons'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { ThemeSwitcher } from '@tenstorrent/vesper/theme-switcher'
import { Tooltip } from '@tenstorrent/vesper/tooltip'
import { Typography } from '@tenstorrent/vesper/typography'
import { useSkills } from '@/lib/api/queries'
import type { SkillSummary } from '@/lib/api/types'
import { summarizeBox, useBoxStatus } from '@/lib/box'
import { useJobs, usePipeline } from '@/lib/jobs'
import { useSeenFailures } from '@/lib/seen'
import { cn } from '@/lib/cn'

type Icon = ComponentType<SVGProps<SVGSVGElement>>
type Dot = { tone: 'error' | 'progress'; label: string }

interface NavItem {
  to: string
  label: string
  icon: Icon
  testId: string
  end?: boolean
  dot?: Dot | null
}

interface NavGroup {
  /** Shown above the group (a hairline when the sidebar is a rail); null for an unnamed group. */
  label: string | null
  items: NavItem[]
}

const RECENT_LIMIT = 20

/** Open WebUI's history groups, by when the skill was made. */
function groupRecent(skills: SkillSummary[], now = Date.now()) {
  const day = 24 * 3600 * 1000
  const startOfToday = new Date(now).setHours(0, 0, 0, 0)
  const groups: { label: string; items: SkillSummary[] }[] = [
    { label: 'Today', items: [] },
    { label: 'Previous 7 days', items: [] },
    { label: 'Older', items: [] },
  ]
  const sorted = [...skills].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at)).slice(0, RECENT_LIMIT)
  for (const s of sorted) {
    const t = Date.parse(s.created_at)
    groups[t >= startOfToday ? 0 : t >= startOfToday - 7 * day ? 1 : 2].items.push(s)
  }
  return groups.filter((g) => g.items.length > 0)
}

/** The dot is decoration; its words are the link's description (the link's name stays its label). */
function DotBadge({ dot }: { dot: Dot }) {
  return (
    <span
      aria-hidden
      data-label={dot.label}
      className={cn(
        'absolute -top-1 -right-1 h-1.5 w-1.5 rounded-full',
        dot.tone === 'error' ? 'bg-vesper-background-error-base' : 'animate-pulse bg-vesper-background-warning-base',
      )}
    />
  )
}

function SidebarLink({ item, collapsed, onNavigate }: { item: NavItem; collapsed: boolean; onNavigate?: () => void }) {
  const Icon = item.icon
  const dotId = `${useId()}-dot`
  const link = (
    <NavLink
      to={item.to}
      end={item.end}
      onClick={onNavigate}
      data-testid={item.testId}
      aria-label={item.label}
      aria-describedby={item.dot ? dotId : undefined}
      className={({ isActive }) =>
        cn(
          'flex h-10 items-center gap-vesper-3 rounded-vesper-2 px-vesper-3 outline-none focus-visible:shadow-vesper-focus-ring',
          isActive
            ? 'bg-vesper-tint-neutral-300 text-vesper-text-primary'
            : 'text-vesper-text-secondary hover:bg-vesper-tint-neutral-200 hover:text-vesper-text-primary',
        )
      }
    >
      <span className="relative shrink-0">
        <Icon className="h-5 w-5" aria-hidden />
        {item.dot && <DotBadge dot={item.dot} />}
      </span>
      {item.dot && (
        <span id={dotId} className="sr-only">
          {item.dot.label}
        </span>
      )}
      <Typography
        as="span"
        variant="label-md"
        className={cn('shrink-0 transition-opacity duration-vesper-default ease-out', collapsed && 'pointer-events-none opacity-0')}
      >
        {item.label}
      </Typography>
    </NavLink>
  )
  if (!collapsed) return link
  return (
    <Tooltip content={item.label} side="right">
      {link}
    </Tooltip>
  )
}

function SidebarGroup({ group, collapsed, divider, onNavigate }: { group: NavGroup; collapsed: boolean; divider: boolean; onNavigate?: () => void }) {
  const id = useId()
  return (
    <div role="group" aria-labelledby={group.label ? id : undefined} className="flex flex-col gap-vesper-2">
      {group.label &&
        (collapsed ? (
          <span id={id} className="sr-only">
            {group.label}
          </span>
        ) : (
          <Typography as="span" id={id} variant="label-xs" className="px-vesper-3 pb-vesper-1 text-vesper-text-tertiary">
            {group.label}
          </Typography>
        ))}
      {collapsed && divider && <span aria-hidden className="mx-vesper-3 border-t border-t-vesper-border-secondary" />}
      {group.items.map((item) => (
        <SidebarLink key={item.to} item={item} collapsed={collapsed} onNavigate={onNavigate} />
      ))}
    </div>
  )
}

function RecentSkills({ onNavigate }: { onNavigate?: () => void }) {
  const skills = useSkills()
  const active = useMatch('/skills/:id')?.params.id
  const groups = useMemo(() => groupRecent(skills.data ?? []), [skills.data])
  if (!skills.data?.length) return null
  return (
    <div className="flex flex-col gap-vesper-4 border-t border-t-vesper-border-tertiary px-vesper-4 py-vesper-6" data-testid="sidebar-recent">
      {groups.map((g) => (
        <div key={g.label} className="flex flex-col gap-vesper-1">
          <Typography as="h2" variant="label-xs" className="px-vesper-2 pb-vesper-1 text-vesper-text-tertiary">
            {g.label}
          </Typography>
          <ul className="flex flex-col gap-vesper-half">
            {g.items.map((s) => (
              <li key={s.id}>
                <Link
                  to={`/skills/${s.id}`}
                  onClick={onNavigate}
                  data-testid={`recent-${s.id}`}
                  aria-current={active === s.id ? 'page' : undefined}
                  className={cn(
                    'flex h-10 items-center gap-vesper-2 rounded-vesper-2 px-vesper-2 outline-none focus-visible:shadow-vesper-focus-ring',
                    active === s.id
                      ? 'bg-vesper-tint-neutral-300 text-vesper-text-primary'
                      : 'text-vesper-text-secondary hover:bg-vesper-tint-neutral-200 hover:text-vesper-text-primary',
                  )}
                >
                  <Typography as="span" variant="copy-sm" className="min-w-0 flex-1 truncate whitespace-nowrap">
                    {s.title}
                  </Typography>
                  {s.status === 'processing' && <span role="img" aria-label="Processing" className="h-1.5 w-1.5 shrink-0 animate-pulse rounded-full bg-vesper-background-warning-base" />}
                  {s.status === 'failed' && <span role="img" aria-label="Failed" className="h-1.5 w-1.5 shrink-0 rounded-full bg-vesper-background-error-base" />}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      ))}
      {skills.data.length > RECENT_LIMIT && (
        <TextButton as={Link} to="/skills" variant="subtle" size="sm" onClick={onNavigate} className="self-start px-vesper-2">
          All skills
        </TextButton>
      )}
    </div>
  )
}

/**
 * The left sidebar: brand, the Robotics section (the product), the reference app's pages, Runs and Box,
 * the recent skills while in the reference app, Settings and the collapse toggle. In the drawer (below
 * 1024px) it is always expanded and closes itself on navigation.
 */
export function Sidebar({
  collapsed,
  onToggle,
  onNavigate,
  onOpenSettings,
  drawer,
}: {
  collapsed: boolean
  onToggle?: () => void
  onNavigate?: () => void
  onOpenSettings: () => void
  drawer?: boolean
}) {
  const box = useBoxStatus()
  const pipeline = usePipeline()
  const summary = summarizeBox(box.data, box.isError, pipeline.data)
  // red when the box or a required group is down; amber while only an optional group is (DECISIONS 22)
  const boxDot: Dot | null = box.isError
    ? { tone: 'error', label: 'The box is not answering' }
    : summary.requiredDown
      ? { tone: 'error', label: 'A model is down' }
      : summary.health === 'degraded'
        ? { tone: 'progress', label: summary.note ?? 'An optional model group is not serving' }
        : null
  // Runs: amber while a job runs, red after a failure nobody has opened yet (design brief 6)
  const jobs = useJobs({ limit: 50 })
  const seen = useSeenFailures()
  const runningJob = jobs.data?.some((j) => j.status === 'running' || j.status === 'queued' || j.status === 'cancelling')
  const unseenFailure = jobs.data?.some((j) => j.status === 'failed' && !seen.includes(j.id))
  const runsDot: Dot | null = unseenFailure ? { tone: 'error', label: 'A run failed: open it in Runs' } : runningJob ? { tone: 'progress', label: 'A job is running' } : null
  // v3: the Robotics section is the product; the reference app is grouped under its own name, and Runs
  // (every job, robotics ones too) and Box belong to both
  const groups: NavGroup[] = [
    {
      label: 'Robotics',
      items: [
        { to: '/', label: 'Models', icon: AIModel, testId: 'nav-models', end: true },
        { to: '/train', label: 'Train', icon: AITask, testId: 'nav-train' },
        { to: '/datasets', label: 'Datasets', icon: AIData, testId: 'nav-datasets' },
      ],
    },
    {
      label: 'Reference app',
      items: [
        { to: '/skills', label: 'Skills', icon: AIVideoGen, testId: 'nav-skills', end: true },
        { to: '/new', label: 'New skill', icon: CircleAdd, testId: 'nav-new' },
        { to: '/lessons', label: 'Lessons', icon: OrgUniversity, testId: 'nav-lessons' },
      ],
    },
    {
      label: null,
      items: [
        { to: '/runs', label: 'Runs', icon: ClockCounterClockwise, testId: 'nav-runs', dot: runsDot },
        { to: '/box', label: 'Box', icon: QuietBox, testId: 'nav-box', dot: boxDot },
      ],
    },
  ]
  // the recent skills are the reference app's history: shown while working in it
  const { pathname } = useLocation()
  const inReferenceApp = /^\/(skills|new|lessons)(\/|$)/.test(pathname)
  return (
    <nav
      aria-label="Main"
      data-testid="sidebar"
      data-collapsed={collapsed || undefined}
      className={cn(
        'flex shrink-0 flex-col overflow-hidden text-left',
        !drawer && 'border-r border-r-vesper-border-tertiary bg-vesper-background-tertiary transition-[width] duration-vesper-default ease-out',
        drawer ? 'h-full w-full' : collapsed ? 'w-19' : 'w-60',
      )}
    >
      {!drawer && (
        <Link to="/" onClick={onNavigate} className="flex h-16 shrink-0 items-center gap-vesper-2 border-b border-b-vesper-border-tertiary pl-vesper-6 outline-none focus-visible:shadow-vesper-focus-ring">
          <Tenstorrent className="ml-vesper-half h-6 w-6 shrink-0 text-vesper-teal-500" aria-hidden />
          <Typography as="span" variant="heading-sm" className={cn('shrink-0 font-normal text-vesper-text-primary transition-opacity duration-vesper-default ease-out', collapsed && 'pointer-events-none opacity-0')}>
            TT-Robotics
          </Typography>
          {collapsed && <span className="sr-only">TT-Robotics, go to Models</span>}
        </Link>
      )}
      <div className="flex min-h-0 flex-1 flex-col overflow-x-hidden overflow-y-auto">
        <div className="flex flex-col gap-vesper-5 px-vesper-4 py-vesper-6">
          {groups.map((g, i) => (
            <SidebarGroup key={g.label ?? i} group={g} collapsed={collapsed} divider={i > 0} onNavigate={onNavigate} />
          ))}
        </div>
        {!collapsed && inReferenceApp && <RecentSkills onNavigate={onNavigate} />}
        <div className="flex flex-1 flex-col justify-end px-vesper-4 pt-vesper-3">
          {drawer && (
            <div className="flex items-center justify-between px-vesper-3 pb-vesper-3 sm:hidden">
              <Typography as="span" variant="label-md" className="text-vesper-text-secondary">
                Theme
              </Typography>
              <ThemeSwitcher size="sm" data-testid="drawer-theme-switcher" />
            </div>
          )}
          <SettingsButton collapsed={collapsed} onClick={onOpenSettings} />
          <div className={cn('flex h-16 items-center', collapsed ? 'justify-center' : 'justify-end')}>
            {onToggle && (
              <Tooltip content={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} side="right">
                <IconButton
                  type="button"
                  variant="ghost"
                  icon={<SidebarIcon />}
                  onClick={onToggle}
                  aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                  aria-expanded={!collapsed}
                  data-testid="sidebar-toggle"
                  className="w-11"
                />
              </Tooltip>
            )}
          </div>
        </div>
      </div>
    </nav>
  )
}

function SettingsButton({ collapsed, onClick }: { collapsed: boolean; onClick: () => void }) {
  const button = (
    <button
      type="button"
      onClick={onClick}
      data-testid="nav-settings"
      aria-label={collapsed ? 'Settings' : undefined}
      aria-haspopup="dialog"
      className="flex h-10 w-full items-center gap-vesper-3 rounded-vesper-2 px-vesper-3 text-vesper-text-secondary outline-none hover:bg-vesper-tint-neutral-200 hover:text-vesper-text-primary focus-visible:shadow-vesper-focus-ring"
    >
      <Gear className="h-5 w-5 shrink-0" aria-hidden />
      <Typography as="span" variant="label-md" className={cn('shrink-0 transition-opacity duration-vesper-default ease-out', collapsed && 'pointer-events-none opacity-0')}>
        Settings
      </Typography>
    </button>
  )
  if (!collapsed) return button
  return (
    <Tooltip content="Settings" side="right">
      {button}
    </Tooltip>
  )
}
