// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { ReactNode } from 'react'
import { Typography } from '@tenstorrent/vesper/typography'
import { cn } from '@/lib/cn'

/** The Robotics section's tables (TT Studio's, design brief 7.5): a cell, and the zebra rows with rounded ends. */
export const cell = 'px-vesper-3 py-vesper-3 whitespace-nowrap'
export const zebra = 'odd:[&>td]:bg-vesper-tint-neutral-200 [&>td:first-child]:rounded-l-vesper-2 [&>td:last-child]:rounded-r-vesper-2'

export function Head({ cols }: { cols: (string | { sr: string })[] }) {
  return (
    <thead>
      <tr>
        {cols.map((h, i) => (
          <th key={i} scope="col" className="border-b border-vesper-border-secondary px-vesper-3 pb-vesper-4 text-left font-normal">
            <Typography as="span" variant="label-md" className="text-vesper-text-secondary">
              {typeof h === 'string' ? h : <span className="sr-only">{h.sr}</span>}
            </Typography>
          </th>
        ))}
      </tr>
    </thead>
  )
}

export function Table({ label, testId, minWidth = 'min-w-[48rem]', children, className }: { label: string; testId: string; minWidth?: string; children: ReactNode; className?: string }) {
  return (
    <div className={cn('overflow-x-auto rounded-vesper-4 bg-vesper-background-secondary p-vesper-6', className)}>
      {/* values never break inside a cell ("chip / 3"): a narrow window scrolls the table, not the words */}
      <table className={cn('w-full border-separate border-spacing-0 [&_td_.vesper-typography]:whitespace-nowrap', minWidth)} aria-label={label} data-testid={testId}>
        {children}
      </table>
    </div>
  )
}
