// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { ReactNode } from 'react'
import { Typography } from '@tenstorrent/vesper/typography'

/**
 * A section whose endpoint this build does not have yet (v3 D21): one plain line naming the command that does
 * the same in a terminal, not a failure card. It goes when the endpoint merges.
 */
export function NotInThisBuild({ command, children, testId }: { command: string; children: ReactNode; testId?: string }) {
  return (
    <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid={testId ?? 'not-in-this-build'}>
      Not in this build of the app yet. <code className="font-vesper-mono text-vesper-text-primary">{command}</code> {children}
    </Typography>
  )
}
