// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { ReactNode } from 'react'
import { Typography } from '@tenstorrent/vesper/typography'
import { cn } from '@/lib/cn'

/** The pill that names an empty or missing thing (TT Studio's empty state). */
export function EmptyPill({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <Typography
      as="span"
      variant="label-md"
      className={cn('inline-flex h-8 items-center rounded-full bg-vesper-tint-neutral-300 px-vesper-3 text-vesper-text-primary', className)}
    >
      {children}
    </Typography>
  )
}

/**
 * An empty state (design brief 7.7): the pill, one sentence that says what to do, one action and,
 * where one exists, the command that does the same thing.
 */
export function EmptyState({
  title,
  children,
  action,
  command,
  className,
  testId,
}: {
  title: ReactNode
  children?: ReactNode
  action?: ReactNode
  command?: ReactNode
  className?: string
  testId?: string
}) {
  return (
    <div data-testid={testId} className={cn('flex flex-col items-center gap-vesper-4 py-vesper-16 text-center', className)}>
      <EmptyPill>{title}</EmptyPill>
      {children && (
        <Typography variant="copy-sm" className="max-w-md text-vesper-text-secondary">
          {children}
        </Typography>
      )}
      {action}
      {command && <div className="w-full max-w-lg text-left">{command}</div>}
    </div>
  )
}
