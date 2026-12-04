// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useMemo, useState } from 'react'
import { Chip } from '@tenstorrent/vesper/chip'
import { Modal } from '@tenstorrent/vesper/modal'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Download } from '@tenstorrent/vesper/icons'
import type { LogLine } from '@/lib/api/types'
import { levelWord } from '@/lib/log'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { LogViewer } from './LogViewer'
import { LogToolbar } from './LogToolbar'

const LEVELS = ['INFO', 'DEBUG', 'TRACE', 'ERROR', 'WARNING', 'FATAL'] as const

/**
 * The full log of one job in a 1040px modal (TT Studio's JobLogsModal): level filter chips, the
 * viewer, live while the job runs, and the command that follows the same log in a terminal.
 */
export function JobLogModal({
  open,
  onOpenChange,
  title,
  description,
  lines,
  total,
  live,
  focusLine,
  logsCommand,
  downloadUrl,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  description: string
  lines: LogLine[]
  total?: number
  live?: boolean
  focusLine?: number | null
  logsCommand?: string | null
  downloadUrl?: string | null
}) {
  // An empty set means every level.
  const [levels, setLevels] = useState<Set<string>>(new Set())
  const shown = useMemo(() => (levels.size === 0 ? lines : lines.filter((l) => levels.has(levelWord(l.level)))), [lines, levels])
  const toggle = (lvl: string, on: boolean) =>
    setLevels((prev) => {
      const next = new Set(prev)
      if (on) next.add(lvl)
      else next.delete(lvl)
      return next
    })
  return (
    <Modal open={open} onOpenChange={onOpenChange} title={title} description={description} width={1040} closeOnClickOutside data-testid="job-log-modal" className="max-h-[90vh]">
      <div className="flex flex-col gap-vesper-4">
        <div className="flex flex-wrap items-center gap-vesper-2" role="group" aria-label="Show levels">
          {LEVELS.map((lvl) => (
            <Chip key={lvl} size="sm" selected={levels.has(lvl)} onChange={(on) => toggle(lvl, on)}>
              {lvl}
            </Chip>
          ))}
          {downloadUrl && (
            <TextButton as="a" href={downloadUrl} download size="sm" variant="subtle" iconLeft={<Download />} className="ml-auto">
              Download log
            </TextButton>
          )}
        </div>
        <LogToolbar lines={lines} total={total} live={live} />
        <LogViewer lines={shown} total={levels.size ? undefined : total} label={`${title} log`} focusLine={focusLine} heightClass="h-[52vh]" />
        {logsCommand && <CommandBlock command={logsCommand} label="Logs command" note="Follows the same log in a terminal." />}
      </div>
    </Modal>
  )
}
