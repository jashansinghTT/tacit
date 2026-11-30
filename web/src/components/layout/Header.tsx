import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Menu as MenuIcon } from '@tenstorrent/vesper/icons'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { Menu } from '@tenstorrent/vesper/menu'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { Tag } from '@tenstorrent/vesper/tag'
import { ThemeSwitcher } from '@tenstorrent/vesper/theme-switcher'
import { Typography } from '@tenstorrent/vesper/typography'
import { MOCK } from '@/lib/api/client'
import { GROUP_STATE_LABEL, groupName, groupState, summarizeBox, useBoxStatus, type BoxHealth } from '@/lib/box'
import { routeTitle } from '@/lib/routes'
import { usePageTitle } from './title'

const HEALTH_DOT: Record<BoxHealth, StatusIndicatorState> = { ok: 'ready', partial: 'progress', offline: 'error', loading: 'queued' }

/** Status labels in mono uppercase, like TT Studio's MONO_STATUS. */
export const MONO_STATUS =
  '[&_.vesper-status-indicator-label]:font-vesper-mono [&_.vesper-status-indicator-label]:text-xs [&_.vesper-status-indicator-label]:uppercase [&_.vesper-status-indicator-label]:text-vesper-text-secondary'

/** The header's one control (Open WebUI's model-selector slot): how many models answer, and where. */
function BoxMenu() {
  const navigate = useNavigate()
  const box = useBoxStatus()
  const s = summarizeBox(box.data, box.isError)
  const items = [
    ...(box.data?.chips ?? []).map((c) => {
      const state = groupState(c)
      return {
        text: `${groupName(c)} · chip ${c.id} · ${GROUP_STATE_LABEL[state].toLowerCase()}`,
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
      aria-label={`Box: ${s.label}. Open the box menu`}
      data-testid="box-menu"
      className="flex h-8 items-center rounded-vesper-1 px-vesper-2 outline-none hover:bg-vesper-state-neutral-hover focus-visible:shadow-vesper-focus-ring"
    >
      <StatusIndicator as="span" state={HEALTH_DOT[s.health]} animated={s.health === 'partial' || s.health === 'loading'} label={s.label} className={MONO_STATUS} />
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
      <div className="flex min-w-0 items-baseline gap-vesper-2">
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
      <div className="ml-auto flex shrink-0 items-center gap-vesper-4 lg:gap-vesper-8">
        {MOCK && (
          <Tag variant="warning-subtle" size="sm" data-testid="mock-badge">
            Mock data
          </Tag>
        )}
        <BoxMenu />
        <ThemeSwitcher size="sm" data-testid="theme-switcher" />
      </div>
    </header>
  )
}
