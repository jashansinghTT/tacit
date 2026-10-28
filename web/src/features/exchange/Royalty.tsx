import { motion } from 'framer-motion'
import { Factory, UserRound } from 'lucide-react'
import { fmtMoney, fmtPct } from '@/lib/format'
import { cn } from '@/lib/cn'
import { royaltySplit } from './meta'

/** Expert vs plant share of one license fee, as a bar with both amounts. */
export function RoyaltyBar({
  amount,
  split,
  expertName,
  plantName,
  currency = 'USD',
  className,
  compact,
}: {
  amount: number
  split: { expert: number; plant: number }
  expertName: string
  plantName: string
  currency?: string
  className?: string
  compact?: boolean
}) {
  const r = royaltySplit(amount, split)
  return (
    <div className={cn('min-w-0', className)} data-testid="royalty-bar">
      <div className="flex h-1.5 gap-0.5 overflow-hidden rounded-full" role="img" aria-label={`${fmtPct(split.expert)} to ${expertName}, ${fmtPct(split.plant)} to ${plantName}`}>
        <motion.div className="h-full rounded-full bg-fg" initial={false} animate={{ width: `${split.expert * 100}%` }} transition={{ type: 'spring', stiffness: 260, damping: 30 }} />
        <motion.div className="h-full rounded-full bg-white/25" initial={false} animate={{ width: `${split.plant * 100}%` }} transition={{ type: 'spring', stiffness: 260, damping: 30 }} />
      </div>
      <div className={cn('mt-3 grid grid-cols-2 gap-3', compact ? 'text-[11px]' : 'text-xs')}>
        <div className="min-w-0">
          <div className="flex items-center gap-1.5 text-fg-subtle">
            <UserRound className="size-3 text-fg-faint" aria-hidden />
            <span className="truncate">{expertName}</span>
            <span className="telemetry text-fg-faint">{fmtPct(split.expert)}</span>
          </div>
          <div className={cn('telemetry mt-1 font-medium text-fg', compact ? 'text-sm' : 'text-base')} data-testid="royalty-bar-expert">
            {fmtMoney(r.expert, currency, 2)}
          </div>
        </div>
        <div className="min-w-0 text-right">
          <div className="flex items-center justify-end gap-1.5 text-fg-subtle">
            <span className="telemetry text-fg-faint">{fmtPct(split.plant)}</span>
            <span className="truncate" title={plantName}>
              {compact ? 'The plant' : plantName}
            </span>
            <Factory className="size-3 text-fg-faint" aria-hidden />
          </div>
          <div className={cn('telemetry mt-1 font-medium text-fg-muted', compact ? 'text-sm' : 'text-base')} data-testid="royalty-bar-plant">
            {fmtMoney(r.plant, currency, 2)}
          </div>
        </div>
      </div>
    </div>
  )
}
