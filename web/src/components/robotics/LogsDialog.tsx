// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useMemo } from 'react'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Modal } from '@tenstorrent/vesper/modal'
import { ApiError } from '@/lib/api/client'
import { toLogLines, useModelLogs, type RunningModel } from '@/lib/robotics'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { LogViewer } from '@/components/step/LogViewer'

/**
 * A running model's own log (`tt robotics logs NAME`): the last 500 lines of its container, re-read every two
 * seconds while open, and the command that follows the same log in a terminal.
 */
export function LogsDialog({ model, onClose }: { model: RunningModel | null; onClose: () => void }) {
  const logs = useModelLogs(model?.name ?? null)
  const lines = useMemo(() => toLogLines(logs.data?.lines ?? []), [logs.data])
  const command = logs.data?.command ?? model?.commands.logs ?? null
  return (
    <Modal
      open={model !== null}
      onOpenChange={(o) => !o && onClose()}
      title={model ? `${model.name} log` : 'Log'}
      description={model?.container ? `The last lines of ${model.container}, updated every two seconds.` : 'The last lines of its log, updated every two seconds.'}
      width={1040}
      closeOnClickOutside
      data-testid="logs-dialog"
      className="max-h-[90vh]"
    >
      <div className="flex flex-col gap-vesper-4">
        {logs.isError && (
          <Admonition variant="danger" size="sm">
            {logs.error instanceof ApiError ? logs.error.message : 'The log could not be read.'}
          </Admonition>
        )}
        <LogViewer lines={lines} label={model ? `${model.name} log` : 'Log'} heightClass="h-[52vh]" emptyState={logs.isLoading ? 'Reading the log…' : 'Nothing in the log yet.'} />
        {command && <CommandBlock command={command} label="Logs command" note="Follows the same log in a terminal on the box." />}
      </div>
    </Modal>
  )
}
