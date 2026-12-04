// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { lazy, Suspense, useRef, useState, type KeyboardEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Typography } from '@tenstorrent/vesper/typography'
import type { EvalInfo } from '@/lib/api/types'
import { v2 } from '@/lib/api/v2'
import { cn } from '@/lib/cn'
import { parseEpisodes, type Episode } from '@/lib/episodes'
import { CATEGORY, SPLIT } from './labels'

const WatchEpisode = lazy(() => import('./WatchEpisode'))

/** Failed episodes listed under the grid before the rest is left to the CSV. */
const MAX_FAILED_ROWS = 20

const why = (e: Episode) => [e.category ? (CATEGORY[e.category] ?? e.category) : null, e.reason].filter(Boolean).join(': ')

function episodeText(e: Episode) {
  const facts = [e.steps != null ? `${e.steps} steps` : null, e.seconds != null ? `${e.seconds.toFixed(1)} s` : null, e.regrasps ? `${e.regrasps} regrasps` : null].filter(Boolean).join(', ')
  return `Seed ${e.seed}: ${e.success ? 'succeeded' : `failed${why(e) ? ` (${why(e)})` : ''}`}${facts ? `, ${facts}` : ''}.`
}

/**
 * One arm on one split: a cell per episode in seed order, filled when it succeeded and hollow when it
 * failed (shape, not only colour). Hover or the arrow keys read an episode out.
 */
function ArmRow({ label, episodes, testId, onWatch }: { label: string; episodes: Episode[]; testId: string; onWatch?: (e: Episode) => void }) {
  const [active, setActive] = useState<number | null>(null)
  const cells = useRef<HTMLDivElement>(null)
  const ok = episodes.filter((e) => e.success).length
  const cell = active != null ? (cells.current?.children[active] as HTMLElement | undefined) : undefined
  const ep = active != null ? episodes[active] : null

  const onKey = (e: KeyboardEvent) => {
    const perLine = Math.max(1, Math.round((cells.current?.clientWidth ?? 600) / 12))
    if ((e.key === 'Enter' || e.key === ' ') && onWatch && active != null) {
      e.preventDefault()
      onWatch(episodes[active])
      return
    }
    const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: perLine, ArrowUp: -perLine, Home: -Infinity, End: Infinity }[e.key]
    if (step === undefined) return
    e.preventDefault()
    setActive((i) => Math.min(episodes.length - 1, Math.max(0, (i ?? -1) + step)))
  }

  return (
    <div className="grid grid-cols-[minmax(8rem,12rem)_3.5rem_minmax(0,1fr)] items-start gap-vesper-3" data-testid={testId}>
      <Typography as="span" variant="copy-xs" className="truncate pt-px text-vesper-text-secondary" title={label}>
        {label}
      </Typography>
      <Typography as="span" variant="copy-xs-mono" className="pt-px text-right tabular-nums">
        {ok}/{episodes.length}
      </Typography>
      <div className="relative">
        <div
          ref={cells}
          tabIndex={0}
          role="group"
          aria-label={`${label}: ${ok} of ${episodes.length} episodes succeeded. Arrow keys read each episode${onWatch ? '; Enter watches it' : ''}.`}
          onKeyDown={onKey}
          onFocus={() => setActive((i) => i ?? 0)}
          onBlur={() => setActive(null)}
          onMouseLeave={() => setActive(null)}
          className="flex max-w-[37.5rem] flex-wrap gap-[2px] rounded-vesper-half outline-none focus-visible:shadow-vesper-focus-ring"
        >
          {episodes.map((e, i) => (
            <span
              key={`${e.seed}-${i}`}
              onMouseEnter={() => setActive(i)}
              onClick={onWatch ? () => onWatch(e) : undefined}
              data-state={e.success ? 'success' : 'failed'}
              data-testid="episode-cell"
              className={cn(
                'size-2.5 rounded-[2px]',
                onWatch && 'cursor-pointer',
                e.success ? 'bg-[var(--tt-robotics-chart-1)]' : 'border-[1.5px] border-vesper-border-error-base bg-transparent',
                active === i && 'outline-2 outline-offset-1 outline-vesper-border-strong',
              )}
            />
          ))}
        </div>
        {ep && cell && (
          <div
            role="presentation"
            className="pointer-events-none absolute z-10 w-64 rounded-vesper-1 border border-vesper-border-tertiary bg-vesper-background-primary px-vesper-3 py-vesper-2 shadow-vesper-200"
            style={{ left: Math.min(cell.offsetLeft, Math.max(0, (cells.current?.clientWidth ?? 0) - 256)), top: cell.offsetTop + 16 }}
            data-testid="episode-tip"
          >
            <Typography as="span" variant="copy-xs" className="text-vesper-text-primary">
              {episodeText(ep)}
              {onWatch && <span className="text-vesper-text-tertiary"> Click to watch it.</span>}
            </Typography>
          </div>
        )}
        <span className="sr-only" aria-live="polite">
          {ep ? episodeText(ep) : ''}
        </span>
      </div>
    </div>
  )
}

/**
 * Every episode of an evaluation (its `episodes.csv`): per split, a row of cells for the policy and one
 * for the baseline, then the failed episodes as a table (the grid's text alternative for what matters).
 */
export function TrialGrid({ ev, skillId }: { ev: EvalInfo; skillId?: string }) {
  const url = ev.episodes_url
  const [watching, setWatching] = useState<Episode | null>(null)
  const q = useQuery({
    queryKey: ['v2', 'episodes', url],
    queryFn: async () => parseEpisodes(await v2.episodesCsv(url!)),
    enabled: Boolean(url),
    staleTime: Infinity,
    retry: false,
  })
  if (!url || q.isError) return null
  if (q.isLoading) return <Skeleton height={48} />
  const eps = q.data ?? []
  if (eps.length === 0) return null

  const order = [...ev.splits.map((s) => s.name), ...eps.map((e) => e.split)].filter((v, i, a) => a.indexOf(v) === i)
  const armLabel = (arm: string) => (arm === 'target' ? `Policy ${ev.target}` : `Baseline ${ev.baseline ?? ''}`.trim())
  // Watch re-runs an evaluated episode (DECISIONS 38): the policy's kept checkpoint, or the scripted expert
  const onWatch = skillId && ev.status === 'done' ? setWatching : undefined
  const armWho = (arm: string) => (arm === 'target' ? (ev.target === 'scripted' ? 'the scripted expert' : `the policy ${ev.target}`) : `the ${ev.baseline ?? 'scripted'} baseline`)
  const armMode = (arm: string) => (arm === 'target' && ev.target !== 'scripted' ? 'policy' : 'scripted')
  const failed = eps.filter((e) => !e.success).sort((a, b) => order.indexOf(a.split) - order.indexOf(b.split) || (a.arm === 'target' ? -1 : 1) - (b.arm === 'target' ? -1 : 1) || a.seed - b.seed)
  const manySplits = order.length > 1

  return (
    <section className="flex flex-col gap-vesper-4" aria-label="Every episode" data-testid="trial-grid">
      <div className="flex flex-wrap items-baseline justify-between gap-vesper-2">
        <Typography as="h4" variant="label-sm" className="text-vesper-text-primary">
          Every episode <span className="text-vesper-text-tertiary">(one cell per seed)</span>
        </Typography>
        <ul className="flex items-center gap-vesper-4" aria-hidden>
          <li className="flex items-center gap-vesper-2">
            <span className="size-2.5 rounded-[2px] bg-[var(--tt-robotics-chart-1)]" />
            <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
              Succeeded
            </Typography>
          </li>
          <li className="flex items-center gap-vesper-2">
            <span className="size-2.5 rounded-[2px] border-[1.5px] border-vesper-border-error-base" />
            <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
              Failed
            </Typography>
          </li>
        </ul>
      </div>
      {order.map((split) => {
        const arms = ['target', 'baseline'].filter((a) => eps.some((e) => e.split === split && e.arm === a))
        return (
          <div key={split} className="flex flex-col gap-vesper-2">
            {manySplits && (
              <Typography as="span" variant="label-xs" className="text-vesper-text-tertiary">
                {SPLIT[split] ?? split}
              </Typography>
            )}
            {arms.map((arm) => (
              <ArmRow
                key={arm}
                label={armLabel(arm)}
                episodes={eps.filter((e) => e.split === split && e.arm === arm).sort((a, b) => a.seed - b.seed)}
                testId={`episodes-${split}-${arm}`}
                onWatch={onWatch}
              />
            ))}
          </div>
        )
      })}
      {failed.length === 0 ? (
        <Typography variant="copy-xs" className="text-vesper-text-secondary">
          Every episode succeeded.
        </Typography>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse [&_td]:whitespace-nowrap" aria-label="Failed episodes" data-testid="failed-episodes">
            <thead>
              <tr>
                {[manySplits ? 'Split' : null, 'Arm', 'Seed', 'Why', 'Steps', 'Time', onWatch ? 'Watch' : null].filter(Boolean).map((h) => (
                  <th key={h} scope="col" className="border-b border-vesper-border-tertiary px-vesper-3 pb-vesper-2 text-left font-normal">
                    <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
                      {h}
                    </Typography>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {failed.slice(0, MAX_FAILED_ROWS).map((e) => (
                <tr key={`${e.split}-${e.arm}-${e.seed}`}>
                  {manySplits && (
                    <td className="px-vesper-3 py-vesper-1">
                      <Typography as="span" variant="copy-xs">
                        {SPLIT[e.split] ?? e.split}
                      </Typography>
                    </td>
                  )}
                  <td className="px-vesper-3 py-vesper-1">
                    <Typography as="span" variant="copy-xs">
                      {e.arm === 'target' ? 'policy' : 'baseline'}
                    </Typography>
                  </td>
                  <td className="px-vesper-3 py-vesper-1">
                    <Typography as="span" variant="copy-xs-mono" className="tabular-nums">
                      {e.seed}
                    </Typography>
                  </td>
                  <td className="px-vesper-3 py-vesper-1 !whitespace-normal">
                    <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
                      {why(e) || '---'}
                    </Typography>
                  </td>
                  <td className="px-vesper-3 py-vesper-1">
                    <Typography as="span" variant="copy-xs-mono" className="tabular-nums">
                      {e.steps ?? '---'}
                    </Typography>
                  </td>
                  <td className="px-vesper-3 py-vesper-1">
                    <Typography as="span" variant="copy-xs-mono" className="tabular-nums">
                      {e.seconds != null ? `${e.seconds.toFixed(1)} s` : '---'}
                    </Typography>
                  </td>
                  {onWatch && (
                    <td className="px-vesper-3 py-vesper-1">
                      <TextButton type="button" size="sm" onClick={() => onWatch(e)} aria-label={`Watch seed ${e.seed}, ${e.arm === 'target' ? 'policy' : 'baseline'}`} data-testid={`watch-${e.arm}-${e.seed}`}>
                        Watch
                      </TextButton>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          {failed.length > MAX_FAILED_ROWS && (
            <Typography variant="copy-xs" className="pt-vesper-2 text-vesper-text-tertiary">
              {failed.length - MAX_FAILED_ROWS} more failed episodes are in the CSV.
            </Typography>
          )}
        </div>
      )}
      {watching && skillId && (
        <Suspense fallback={null}>
          <WatchEpisode skillId={skillId} evalId={ev.id} episode={watching} who={armWho(watching.arm)} mode={armMode(watching.arm)} onClose={() => setWatching(null)} />
        </Suspense>
      )}
    </section>
  )
}
