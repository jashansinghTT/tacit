// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Sheet } from '@tenstorrent/vesper/sheet'
import { useMediaQuery } from '@/lib/useMediaQuery'
import { routeTitle } from '@/lib/routes'
import { Footer } from './Footer'
import { Header } from './Header'
import { PageErrorBoundary } from './PageErrorBoundary'
import { SettingsModal, type SettingsTab } from './SettingsModal'
import { Sidebar } from './Sidebar'
import { HeaderTitleProvider, usePageTitle } from './title'

const SIDEBAR_KEY = 'tt-robotics.sidebar'

function readCollapsed() {
  try {
    return localStorage.getItem(SIDEBAR_KEY) === 'collapsed'
  } catch {
    return false
  }
}

interface Shell {
  openSettings: (tab?: SettingsTab) => void
}

const ShellContext = createContext<Shell>({ openSettings: () => undefined })

/** Lets any page open Settings (for example "Edit consent" or a model's licence). */
export function useShell() {
  return useContext(ShellContext)
}

function DocumentTitle() {
  const { pathname } = useLocation()
  const page = usePageTitle()
  const title = page?.title ?? routeTitle(pathname)
  useEffect(() => {
    document.title = `${title} · TT-Robotics`
  }, [title])
  return null
}

/**
 * TT Studio's layout with Open WebUI's habits: a sidebar (expanded from 1280px, a rail from 1024px,
 * a drawer below), a 64px header, the page in one scrolling <main> over the dot-grid canvas, and the
 * 48px hardware footer. A page that crashes replaces only itself.
 */
export function AppShell({ children }: { children: ReactNode }) {
  const { pathname, hash } = useLocation()
  const navigate = useNavigate()
  const wide = useMediaQuery('(min-width: 1280px)')
  const desktop = useMediaQuery('(min-width: 1024px)')
  const [collapsedPref, setCollapsedPref] = useState(readCollapsed)
  // Between 1024 and 1279px the sidebar is a rail; expanding it there lasts for the session only.
  const [railOpen, setRailOpen] = useState(false)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [settings, setSettings] = useState<{ open: boolean; tab: SettingsTab }>({ open: false, tab: 'general' })
  const collapsed = wide ? collapsedPref : !railOpen

  const toggle = useCallback(() => {
    if (!wide) {
      setRailOpen((v) => !v)
      return
    }
    setCollapsedPref((v) => {
      try {
        localStorage.setItem(SIDEBAR_KEY, v ? 'expanded' : 'collapsed')
      } catch {
        /* storage unavailable */
      }
      return !v
    })
  }, [wide])

  const openSettings = useCallback((tab: SettingsTab = 'general') => setSettings({ open: true, tab }), [])

  // Open WebUI's keys: Ctrl/Cmd+Shift+O for a new skill, Ctrl/Cmd+Shift+S to toggle the sidebar.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || !e.shiftKey) return
      const k = e.key.toLowerCase()
      if (k === 'o') {
        e.preventDefault()
        navigate('/new')
      } else if (k === 's' && desktop) {
        e.preventDefault()
        toggle()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [navigate, toggle, desktop])

  // A new page starts at the top, unless the link points into it.
  useEffect(() => {
    if (!hash) document.getElementById('main')?.scrollTo({ top: 0 })
  }, [pathname, hash])

  return (
    <ShellContext.Provider value={{ openSettings }}>
      <HeaderTitleProvider>
        <DocumentTitle />
        <a
          href="#main"
          className="sr-only z-50 rounded-vesper-1 bg-vesper-background-inverse-primary px-vesper-3 py-vesper-2 text-vesper-text-inverse-primary focus:not-sr-only focus:fixed focus:top-vesper-2 focus:left-vesper-2"
        >
          Skip to content
        </a>
        <div className="fixed inset-0 flex bg-vesper-dot-pattern-primary">
          {desktop && <Sidebar collapsed={collapsed} onToggle={toggle} onOpenSettings={() => openSettings()} />}
          <div className="flex h-full min-w-0 flex-1 flex-col">
            <Header onOpenDrawer={desktop ? undefined : () => setDrawerOpen(true)} />
            <main id="main" tabIndex={-1} className="min-h-0 flex-1 overflow-auto outline-none">
              <PageErrorBoundary key={pathname}>{children}</PageErrorBoundary>
            </main>
            <Footer onOpenAbout={() => openSettings('about')} />
          </div>
        </div>
        {!desktop && (
          <Sheet open={drawerOpen} onOpenChange={setDrawerOpen} side="left" title="TT-Robotics" description="Models, the reference app, runs and the box." data-testid="drawer">
            <Sidebar
              collapsed={false}
              drawer
              onNavigate={() => setDrawerOpen(false)}
              onOpenSettings={() => {
                setDrawerOpen(false)
                openSettings()
              }}
            />
          </Sheet>
        )}
        <SettingsModal open={settings.open} tab={settings.tab} onTabChange={(tab) => setSettings((s) => ({ ...s, tab }))} onOpenChange={(open) => setSettings((s) => ({ ...s, open }))} />
      </HeaderTitleProvider>
    </ShellContext.Provider>
  )
}
