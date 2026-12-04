// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Button } from '@tenstorrent/vesper/button'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { ArrowUpRight } from '@tenstorrent/vesper/icons'
import { Typography } from '@tenstorrent/vesper/typography'
import type { JobFailure } from '@/lib/api/types'
import { failureActions } from '@/lib/log'
import { CommandBlock } from '@/components/ui/CommandBlock'

/**
 * tt-cli's failure card (design brief 10.9): the cause in the backend's words, one line of
 * evidence with its log line, what it means for the rest, at most two buttons and the commands to
 * try. It is a live alert only when the failure happens while the page is open.
 */
export function FailureCard({ failure, live, onRetry, onViewLog }: { failure: JobFailure; live?: boolean; onRetry?: () => void; onViewLog?: () => void }) {
  const actions = failureActions(failure)
  // Retry and Read the log become buttons when the panel can do them; their commands show otherwise.
  const asButton = (a: (typeof actions)[number]) => (a.kind === 'retry' && Boolean(onRetry)) || (a.kind === 'log' && Boolean(onViewLog))
  const commands = actions.filter((a) => a.command && a.kind !== 'link' && !asButton(a))
  const links = actions.filter((a) => a.kind === 'link' && a.href)
  const notes = actions.filter((a) => !a.command && !a.href && a.kind !== 'retry' && a.kind !== 'log')
  return (
    <div
      role={live ? 'alert' : undefined}
      data-testid="failure-card"
      className="flex flex-col gap-vesper-3 rounded-vesper-1 border border-vesper-border-error-subtle bg-vesper-background-error-subtle p-vesper-4"
    >
      <Typography variant="copy-sm-bold" className="text-vesper-text-error" data-testid="failure-cause">
        {failure.cause}
      </Typography>
      {(failure.evidence || failure.detail) && (
        <Typography variant="copy-xs-mono" className="break-words text-vesper-text-secondary" data-testid="failure-evidence">
          {failure.evidence ?? failure.detail}
          {failure.log_line != null && <span className="text-vesper-text-tertiary">{`   (log line ${failure.log_line})`}</span>}
        </Typography>
      )}
      {failure.consequence && (
        <Typography variant="copy-xs" className="text-vesper-text-secondary" data-testid="failure-consequence">
          {failure.consequence}
        </Typography>
      )}
      {notes.length > 0 && (
        <ul className="flex flex-col gap-vesper-1">
          {notes.map((a) => (
            <Typography as="li" key={a.label} variant="copy-xs" className="text-vesper-text-secondary">
              → {a.label}
            </Typography>
          ))}
        </ul>
      )}
      {(onRetry || onViewLog || links.length > 0) && (
        <div className="flex flex-wrap items-center gap-vesper-2">
          {onRetry && (
            <Button type="button" size="xs" variant="contrast" onClick={onRetry} data-testid="failure-retry">
              Retry
            </Button>
          )}
          {onViewLog && (
            <Button type="button" size="xs" variant="ghost" onClick={onViewLog} data-testid="failure-log">
              View log
            </Button>
          )}
          {links.map((a) => (
            <TextButton key={a.label} as="a" href={a.href ?? undefined} size="sm" iconRight={<ArrowUpRight />}>
              {a.label}
            </TextButton>
          ))}
        </div>
      )}
      {commands.map((a) => (
        <div key={a.command} className="flex flex-col gap-vesper-1">
          {a.label !== a.command && (
            <Typography variant="copy-xs" className="text-vesper-text-secondary">
              {a.label.replace(a.command!, 'the command below')}
            </Typography>
          )}
          <CommandBlock command={a.command!} label="Command to try" testId="failure-command" />
        </div>
      ))}
    </div>
  )
}
