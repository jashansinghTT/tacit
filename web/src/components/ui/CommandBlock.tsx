// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useRef, useState, type ReactNode } from 'react'
import { addToast } from '@tenstorrent/vesper/toast'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { Checkmark, Copy } from '@tenstorrent/vesper/icons'
import { Typography } from '@tenstorrent/vesper/typography'
import { copyText } from '@/lib/clipboard'
import { cn } from '@/lib/cn'

/**
 * A runnable command, shown exactly as the backend rendered it (design brief 10.5): always whole on
 * screen (Done means 5), a `$` that is not copied, and a copy button that works over plain HTTP too.
 * When even the fallback fails, the command is selected and a toast says to press Ctrl+C.
 */
export function CommandBlock({
  command,
  label = 'Command',
  note,
  className,
  testId = 'command-block',
  prompt = true,
}: {
  command: string
  /** The accessible name of the command (and of its copy button). */
  label?: string
  /** A line under the block, such as "Same as pressing Start". */
  note?: ReactNode
  className?: string
  testId?: string
  /** The `$` of a shell command; off for what is not one (a URL). */
  prompt?: boolean
}) {
  const codeRef = useRef<HTMLElement>(null)
  const [copied, setCopied] = useState(false)
  useEffect(() => {
    if (!copied) return
    const t = setTimeout(() => setCopied(false), 2000)
    return () => clearTimeout(t)
  }, [copied])

  const copy = async () => {
    const how = await copyText(command, codeRef.current)
    if (how === 'clipboard' || how === 'fallback') {
      setCopied(true)
      return
    }
    addToast({
      variant: 'danger',
      timeout: false,
      content: how === 'selected' ? "Couldn't copy. The command is selected: press Ctrl+C." : "Couldn't copy the command. Select it and press Ctrl+C.",
    })
  }

  return (
    <div className={cn('flex flex-col gap-vesper-1', className)} data-testid={testId}>
      {/* The whole command is always on screen: it wraps at spaces (a single token breaks only when it
          is wider than the block), and the copy button keeps its own column. A soft wrap adds no
          newline, so selecting and copying the text still gives one command. */}
      <div className="flex min-h-10 items-start gap-vesper-3 rounded-vesper-1 border border-vesper-border-tertiary bg-vesper-background-tertiary py-vesper-1 pr-vesper-1 pl-vesper-3">
        {prompt && (
          <span aria-hidden className="py-[0.3125rem] font-vesper-mono text-[0.8125rem] leading-vesper-normal text-vesper-text-tertiary select-none">
            $
          </span>
        )}
        <code
          ref={codeRef}
          tabIndex={0}
          aria-label={label}
          data-testid="command"
          className="min-w-0 flex-1 py-[0.3125rem] font-vesper-mono text-[0.8125rem] leading-vesper-normal break-words whitespace-pre-wrap text-vesper-text-primary outline-none focus-visible:rounded-vesper-half focus-visible:shadow-vesper-focus-ring"
        >
          {/* each word is one unit: lines break between words, never after a hyphen in a flag; a word
              wider than the block (a long path) breaks inside itself only then */}
          {command.split(/( +)/).map((part, i) => (part.trim() === '' ? part : <span key={i} className="inline-block max-w-full [overflow-wrap:anywhere]">{part}</span>))}
        </code>
        <IconButton
          type="button"
          size="xs"
          variant="ghost"
          className="mt-vesper-1 shrink-0"
          icon={copied ? <Checkmark /> : <Copy />}
          aria-label={`Copy ${label.toLowerCase()}`}
          onClick={copy}
          data-testid="command-copy"
        />
        <span role="status" className="sr-only">
          {copied ? `${label} copied` : ''}
        </span>
      </div>
      {note && (
        <Typography variant="copy-xs" className="text-vesper-text-tertiary">
          {note}
        </Typography>
      )}
    </div>
  )
}
