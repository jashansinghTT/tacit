// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Chip as ChipIcon, CloudServer, Monitor } from '@tenstorrent/vesper/icons'
import { Tag } from '@tenstorrent/vesper/tag'

/**
 * Where a step runs, from the backend's `runs_on` (CONTRACT 2): `cpu`, `chip:N`, `chips:0-3` or
 * `gpu-host`. Chips are 0-based, like `tt device status` and `--device-id`.
 */
export function runsOnLabel(runsOn: string): string {
  if (runsOn === 'cpu') return 'CPU'
  if (runsOn === 'gpu-host') return 'GPU host'
  const one = /^chip:(\d+)$/.exec(runsOn)
  if (one) return `chip ${one[1]}`
  const many = /^chips:(.+)$/.exec(runsOn)
  if (many) return `chips ${many[1]}`
  return runsOn
}

export function ChipTag({ runsOn, className }: { runsOn: string; className?: string }) {
  const icon = runsOn.startsWith('chip') ? <ChipIcon /> : runsOn === 'gpu-host' ? <CloudServer /> : <Monitor />
  return (
    <Tag size="sm" icon={icon} className={className} data-testid="chip-tag">
      <span className="font-vesper-mono normal-case">{runsOnLabel(runsOn)}</span>
    </Tag>
  )
}
