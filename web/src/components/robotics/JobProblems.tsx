// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Typography } from '@tenstorrent/vesper/typography'
import type { JobV2 } from '@/lib/api/types'

/**
 * What a failed command said is wrong, one line each (its failure card's `detail`, e.g. check's
 * "state.state: wrong state width; expected 8; got 25"). The card itself shows the cause and the
 * evidence; these lines are the part a person fixes.
 */
export function JobProblems({ job, testId }: { job: JobV2 | null; testId: string }) {
  const e = job?.status === 'failed' ? job.error : null
  const detail = e && typeof e === 'object' ? e.detail : null
  if (!detail) return null
  const lines = detail.split('\n').map((l) => l.trim()).filter(Boolean)
  return (
    <div className="flex flex-col gap-vesper-2" data-testid={testId}>
      <Typography variant="label-sm">What is wrong</Typography>
      <ul className="flex flex-col gap-vesper-1">
        {lines.map((l) => (
          <Typography as="li" key={l} variant="copy-xs-mono" className="break-words">
            {l}
          </Typography>
        ))}
      </ul>
    </div>
  )
}
