// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { cn } from '@/lib/cn'

const DELAYS = [0, 300, 150, 450, 0, 300, 150, 450, 600]

/** A 3×3 blinking grid: work in flight with no known total (brief 7.6). Decorative; pair it with text. */
export function MatrixLoader({ tone = 'warning', className }: { tone?: 'neutral' | 'accent' | 'warning'; className?: string }) {
  return (
    <span aria-hidden className={cn('inline-grid h-4 w-4 shrink-0 grid-cols-3 gap-px', className)}>
      {DELAYS.map((delay, i) => (
        <span
          key={i}
          className={cn(
            'animate-pulse rounded-[1px]',
            tone === 'accent' && 'bg-vesper-icon-accent',
            tone === 'warning' && 'bg-vesper-icon-warning',
            tone === 'neutral' && 'bg-vesper-icon-primary',
          )}
          style={{ animationDelay: `${delay}ms`, animationDuration: '1.2s' }}
        />
      ))}
    </span>
  )
}
