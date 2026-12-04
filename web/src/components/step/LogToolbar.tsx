// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { ArrowUpRight } from '@tenstorrent/vesper/icons'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Typography } from '@tenstorrent/vesper/typography'
import type { LogLine } from '@/lib/api/types'
import { isErrorLevel } from '@/lib/log'
import { MONO_STATUS } from './status'

/** "LOG · 214 lines · 2 errors · ● LIVE" with Copy log and Full log on the right (brief 10.8). */
export function LogToolbar({ lines, total, live, onCopy, onFullLog }: { lines: LogLine[]; total?: number; live?: boolean; onCopy?: () => void; onFullLog?: () => void }) {
  const errors = lines.filter((l) => isErrorLevel(l.level)).length
  const n = total ?? lines.length
  return (
    <div className="flex flex-wrap items-center gap-x-vesper-4 gap-y-vesper-1" data-testid="log-toolbar">
      <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary uppercase">
        Log
      </Typography>
      <Typography as="span" variant="label-sm-mono" className="text-vesper-text-secondary tabular-nums">
        {n.toLocaleString()} {n === 1 ? 'line' : 'lines'}
      </Typography>
      {errors > 0 && (
        <Typography as="span" variant="label-sm" className="text-vesper-text-error tabular-nums">
          {errors} {errors === 1 ? 'error' : 'errors'}
        </Typography>
      )}
      {live && <StatusIndicator as="span" state="ready" label="Live" animated className={MONO_STATUS} />}
      <span className="ml-auto flex items-center gap-vesper-4">
        {onCopy && (
          <TextButton type="button" size="sm" variant="subtle" onClick={onCopy}>
            Copy log
          </TextButton>
        )}
        {onFullLog && (
          <TextButton type="button" size="sm" variant="subtle" iconRight={<ArrowUpRight />} onClick={onFullLog} data-testid="log-full">
            Full log
          </TextButton>
        )}
      </span>
    </div>
  )
}
