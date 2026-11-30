import type { ReactNode } from 'react'

/**
 * A v1 page inside the new shell: a dark island with the old tokens (styles/legacy.css), so the
 * two design systems never mix on one page. Each page leaves this wrapper when it moves to Vesper.
 */
export function LegacyPage({ children }: { children: ReactNode }) {
  return <div className="tacit-legacy min-h-full">{children}</div>
}
