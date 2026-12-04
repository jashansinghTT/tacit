// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

/** The header's title: the route's own, or what the page sets (a skill's name under "Skills"). */
export interface HeaderTitle {
  title: string
  /** A parent page shown before the title as a link: `Skills › Kit bracket set`. */
  parent?: { label: string; to: string }
}

interface TitleState {
  title: HeaderTitle | null
  setTitle: (t: HeaderTitle | null) => void
}

const TitleContext = createContext<TitleState>({ title: null, setTitle: () => undefined })

export function HeaderTitleProvider({ children }: { children: ReactNode }) {
  const [title, setTitle] = useState<HeaderTitle | null>(null)
  return <TitleContext.Provider value={{ title, setTitle }}>{children}</TitleContext.Provider>
}

/** What the page set, if anything (the header falls back to the route's title). */
export function usePageTitle() {
  return useContext(TitleContext).title
}

/**
 * Sets the header title (and the tab title) while the calling page is mounted. Pass `null` while
 * the name is still loading: the header keeps the route's title until then.
 */
export function useHeaderTitle(title: string | null | undefined, parent?: HeaderTitle['parent']) {
  const { setTitle } = useContext(TitleContext)
  const label = parent?.label
  const to = parent?.to
  useEffect(() => {
    if (!title) return
    setTitle({ title, parent: label && to ? { label, to } : undefined })
    return () => setTitle(null)
  }, [title, label, to, setTitle])
}
