// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Menu as MenuIcon } from '@tenstorrent/vesper/icons'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { Menu } from '@tenstorrent/vesper/menu'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { Tag } from '@tenstorrent/vesper/tag'
import { ThemeSwitcher } from '@tenstorrent/vesper/theme-switcher'
import { Typography } from '@tenstorrent/vesper/typography'
import { MOCK } from '@/lib/api/client'
import { groupName, groupStateText, serveFor, summarizeBox, useBoxStatus, type BoxHealth } from '@/lib/box'
import { usePipeline } from '@/lib/jobs'
import { chipsLabel, HEALTH_LABEL, notInThisBuild, summarizeRunning, useRunning } from '@/lib/robotics'
import { isRoboticsPath, routeTitle } from '@/lib/routes'
import { MONO_STATUS } from '@/components/step/status'
import { usePageTitle } from './title'

const HEALTH_DOT: Record<BoxHealth, StatusIndicatorState> = { ok: 'ready', degraded: 'progress', partial: 'progress', idle: 'cancelled', offline: 'error', loading: 'queued' }

/** The header's one control (Open WebUI's model-selector slot): how many models answer, and where. */
function BoxMenu() {
  const navigate = useNavigate()
  const box = useBoxStatus()
  const pipeline = usePipeline()
  const s = summarizeBox(box.data, box.isError, pipeline.data)
  const items = [
    ...(box.data?.chips ?? []).map((c) => {
      return {
        text: `${groupName(c)} · chip ${c.id} · ${groupStateText(c, serveFor(c, pipeline.data))}`,
        description: c.models.map((m) => m.name).join(', '),
        onSelect: () => navigate('/box'),
      }
    }),
    { text: 'Open Box', onSelect: () => navigate('/box') },
  ]
  return (
    <Menu
      items={items}
      width={320}
      align="end"
      aria-label={`Box: ${s.label}${s.note ? `, ${s.note}` : ''}. Open the box menu`}
      data-testid="box-menu"
      className="flex h-8 items-center rounded-vesper-1 px-vesper-2 outline-none hover:bg-vesper-state-neutral-hover focus-visible:shadow-vesper-focus-ring"
    >
      <StatusIndicator
        as="span"
        state={HEALTH_DOT[s.health]}
        animated={s.health === 'partial' || s.health === 'degraded' || s.health === 'loading'}
        label={s.label}
        // below 640px only the dot shows; the count stays in the menu's accessible name
        className={`${MONO_STATUS} max-sm:[&_.vesper-status-indicator-label]:sr-only`}
      />
    </Menu>
  )
}

const RUNNING_DOT = { ok: 'ready', starting: 'progress', down: 'error', idle: 'cancelled', offline: 'error', loading: 'queued' } as const satisfies Record<string, StatusIndicatorState>

/** On the Robotics pages the same slot counts what `tt robotics status` runs (X-VLA, the co-hosts …), not the reference app's nine. */
function RunningMenu() {
  const navigate = useNavigate()
  const status = useRunning()
  if (notInThisBuild(status.error)) return <BoxMenu />
  const models = status.data?.models
  const s = summarizeRunning(models, status.isError)
  const items = [
    ...(models ?? []).map((m) => ({
      text: `${m.name} · ${chipsLabel(m.chips)} · ${HEALTH_LABEL[m.health].toLowerCase()}`,
      description: m.model,
      onSelect: () => navigate(`/models/${encodeURIComponent(m.name)}`),
    })),
    { text: 'Open Models', onSelect: () => navigate('/') },
  ]
  return (
    <Menu
      items={items}
      width={320}
      align="end"
      aria-label={`Models: ${s.label}. Open the models menu`}
      data-testid="running-menu"
      className="flex h-8 items-center rounded-vesper-1 px-vesper-2 outline-none hover:bg-vesper-state-neutral-hover focus-visible:shadow-vesper-focus-ring"
    >
      <StatusIndicator
        as="span"
        state={RUNNING_DOT[s.health]}
        animated={s.health === 'starting' || s.health === 'loading'}
        label={s.label}
        className={`${MONO_STATUS} max-sm:[&_.vesper-status-indicator-label]:sr-only`}
      />
    </Menu>
  )
}

/**
 * The 64px header: the page title on the left (a skill's page reads `Skills › <name>`), and on
 * the right the Mock data tag, the box menu and the theme switcher. Below 1024px a menu button
 * opens the sidebar as a drawer.
 */
export function Header({ onOpenDrawer }: { onOpenDrawer?: () => void }) {
  const { pathname } = useLocation()
  const page = usePageTitle()
  const title = page?.title ?? routeTitle(pathname)
  return (
    <header className="flex h-16 shrink-0 items-center gap-vesper-4 border-b border-b-vesper-border-tertiary bg-vesper-background-primary px-vesper-6 py-vesper-4 lg:gap-vesper-6">
      {onOpenDrawer && (
        <IconButton type="button" variant="ghost" size="sm" icon={<MenuIcon />} aria-label="Open the menu" onClick={onOpenDrawer} data-testid="drawer-open" className="-ml-vesper-2" />
      )}
      <div className="flex min-w-24 flex-1 items-baseline gap-vesper-2">
        {page?.parent && (
          <>
            <Typography as={Link} to={page.parent.to} variant="label-md" className="shrink-0 text-vesper-text-tertiary hover:text-vesper-text-primary">
              {page.parent.label}
            </Typography>
            <span aria-hidden className="text-vesper-text-tertiary">
              ›
            </span>
          </>
        )}
        <Typography as="h1" variant="heading-sm" className="truncate whitespace-nowrap text-vesper-text-primary" data-testid="page-title">
          {title}
        </Typography>
      </div>
      <div className="ml-auto flex shrink-0 items-center gap-vesper-3 sm:gap-vesper-4 lg:gap-vesper-8">
        {MOCK && (
          <Tag variant="warning-subtle" size="sm" data-testid="mock-badge">
            Mock data
          </Tag>
        )}
        {isRoboticsPath(pathname) ? <RunningMenu /> : <BoxMenu />}
        {/* Below 640px the theme switcher lives in the drawer (and in Settings), so the title keeps room. */}
        <ThemeSwitcher size="sm" data-testid="theme-switcher" className="max-sm:hidden" />
      </div>
    </header>
  )
}
