// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useCallback, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { ArrowDown } from '@tenstorrent/vesper/icons'
import { Typography } from '@tenstorrent/vesper/typography'
import type { LogLine } from '@/lib/api/types'
import { cn } from '@/lib/cn'
import { formatLogTime, isErrorLevel, isNearBottom, isWarnLevel, levelWord } from '@/lib/log'

/** Rows rendered at once; past this the viewer shows the newest and says so (brief 10.8). */
export const LOG_RENDER_LIMIT = 2000

function levelClass(level: string) {
  if (isErrorLevel(level)) return 'text-vesper-text-error'
  if (isWarnLevel(level)) return 'text-vesper-text-warning'
  if (/^(debug|trace)$/i.test(level)) return 'text-vesper-text-tertiary'
  return 'text-vesper-text-info'
}

function LogRow({ line, highlight }: { line: LogLine; highlight?: boolean }) {
  const error = isErrorLevel(line.level)
  const warn = isWarnLevel(line.level)
  return (
    <tr
      data-n={line.n}
      data-level={line.level}
      className={cn(
        'align-top',
        error && 'bg-vesper-background-error-subtle',
        warn && 'bg-vesper-background-warning-subtle',
        highlight && 'outline outline-1 -outline-offset-1 outline-vesper-border-error-base',
      )}
    >
      <td
        className={cn(
          'w-12 border-r border-vesper-border-tertiary px-vesper-3 text-right text-vesper-text-tertiary tabular-nums select-none',
          error && 'border-l-2 border-l-vesper-border-error-base',
          warn && 'border-l-2 border-l-vesper-border-warning-base',
        )}
      >
        {line.n}
      </td>
      <td className={cn('px-vesper-3 break-all whitespace-pre-wrap', error ? 'text-vesper-text-error' : warn ? 'text-vesper-text-warning' : 'text-vesper-text-secondary')}>
        {/* a container's own log carries no time of its own: no invented one */}
        {line.t > 0 && <span className="text-vesper-text-tertiary">[{formatLogTime(line.t)}] </span>}
        {/* no level word when the line has none, or already starts with its own (a container's `INFO:`) */}
        {line.level && !line.text.toUpperCase().startsWith(levelWord(line.level)) && (
          <>
            <span className={levelClass(line.level)}>{levelWord(line.level)}</span>{' '}
          </>
        )}
        {line.text}
      </td>
    </tr>
  )
}

/**
 * The job log (TT Studio's LogViewer, design brief 10.8): line numbers, error and warning rows
 * striped, and it follows new output while the reader is within 32px of the bottom. Scrolling up
 * stops following and shows a jump-to-latest button. `focusLine` scrolls to a line and marks it
 * (the first error of a failed job).
 */
export function LogViewer({
  lines,
  label,
  focusLine,
  total,
  emptyState,
  className,
  heightClass,
}: {
  lines: LogLine[]
  /** Accessible name, e.g. "Train log". */
  label: string
  focusLine?: number | null
  /** How many lines the job has written in all, when more than `lines` are held. */
  total?: number
  emptyState?: ReactNode
  className?: string
  /** A fixed height (the full-log modal). Without one the viewer grows with its lines up to 20rem. */
  heightClass?: string
}) {
  const scrollRef = useRef<HTMLDivElement>(null)
  // whether to follow new output; a ref so scroll events and renders agree
  const stick = useRef(focusLine == null)
  const [showJump, setShowJump] = useState(false)
  const shown = lines.length > LOG_RENDER_LIMIT ? lines.slice(lines.length - LOG_RENDER_LIMIT) : lines
  const hidden = (total ?? lines.length) - shown.length

  // Where the viewer last scrolled itself to: if the reader has moved up from there since, a new line
  // must not pull them back down, even before their scroll event has arrived.
  const autoTop = useRef(0)
  const follow = useCallback((el: HTMLDivElement) => {
    if (!stick.current) return
    if (el.scrollTop + 1 < autoTop.current) {
      stick.current = false
      setShowJump(true)
      return
    }
    el.scrollTop = el.scrollHeight
    autoTop.current = el.scrollTop
  }, [])

  useLayoutEffect(() => {
    const el = scrollRef.current
    if (el) follow(el)
  }, [lines, follow])

  // Scroll a marked line into view once it is rendered.
  useLayoutEffect(() => {
    if (focusLine == null) return
    const el = scrollRef.current
    const row = el?.querySelector<HTMLElement>(`tr[data-n="${focusLine}"]`)
    if (el && row) {
      stick.current = false
      el.scrollTop = Math.max(0, row.offsetTop - el.clientHeight / 3)
      setShowJump(!isNearBottom(el))
    }
  }, [focusLine, lines.length])

  // Stay pinned while the viewer itself changes size (a panel expanding, a modal opening).
  useEffect(() => {
    const el = scrollRef.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(() => follow(el))
    ro.observe(el)
    return () => ro.disconnect()
  }, [follow])

  const onScroll = useCallback(() => {
    const el = scrollRef.current
    if (!el) return
    const near = isNearBottom(el)
    stick.current = near
    if (near) autoTop.current = el.scrollTop
    setShowJump(!near)
  }, [])

  const jump = () => {
    const el = scrollRef.current
    if (!el) return
    stick.current = true
    setShowJump(false)
    el.scrollTo({ top: el.scrollHeight })
    autoTop.current = el.scrollTop
  }

  return (
    <div className={cn('relative flex min-h-0 flex-col', heightClass, className)}>
      <div
        ref={scrollRef}
        onScroll={onScroll}
        tabIndex={0}
        role="log"
        aria-live="off"
        aria-label={label}
        data-testid="log-viewer"
        className={cn(
          'min-h-0 overflow-auto rounded-vesper-2 border border-vesper-border-tertiary bg-vesper-background-secondary py-vesper-2 outline-none focus-visible:shadow-vesper-focus-ring',
          heightClass ? 'flex-1' : 'max-h-80',
        )}
      >
        {hidden > 0 && (
          <Typography variant="label-xs-mono" className="px-vesper-3 pb-vesper-2 text-vesper-text-tertiary">
            Showing the last {shown.length.toLocaleString()} of {(total ?? lines.length).toLocaleString()} lines.
          </Typography>
        )}
        {shown.length === 0 ? (
          <div className="px-vesper-4 py-vesper-4">
            {emptyState ?? (
              <Typography variant="label-sm-mono" className="animate-pulse text-vesper-text-tertiary">
                Waiting for output…
              </Typography>
            )}
          </div>
        ) : (
          <table className="w-full border-collapse font-vesper-mono text-xs leading-vesper-relaxed">
            <tbody>
              {shown.map((l) => (
                <LogRow key={l.n} line={l} highlight={l.n === focusLine} />
              ))}
            </tbody>
          </table>
        )}
      </div>
      {showJump && (
        <IconButton
          type="button"
          size="sm"
          variant="subtle"
          icon={<ArrowDown />}
          aria-label="Scroll to the latest output"
          onClick={jump}
          className="absolute right-vesper-5 bottom-vesper-3"
          data-testid="log-jump"
        />
      )}
    </div>
  )
}

/** The last few lines inline in a running step's panel, styled like the viewer. */
export function LogTail({ lines, count = 6, label }: { lines: LogLine[]; count?: number; label: string }) {
  const tail = lines.slice(-count)
  return (
    <div role="log" aria-live="off" aria-label={label} data-testid="log-tail" className="rounded-vesper-2 border border-vesper-border-tertiary bg-vesper-background-secondary py-vesper-1">
      {tail.length === 0 ? (
        <Typography variant="label-sm-mono" className="animate-pulse px-vesper-3 py-vesper-1 text-vesper-text-tertiary">
          Waiting for output…
        </Typography>
      ) : (
        <table className="w-full border-collapse font-vesper-mono text-xs leading-vesper-relaxed">
          <tbody>
            {tail.map((l) => (
              <LogRow key={l.n} line={l} />
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
