// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Typography } from '@tenstorrent/vesper/typography'
import type { Skill } from '@/lib/api'
import { useSampleCredit } from './Credit'

/** "Sample footage: Name on Pexels" under a sample-based skill's video; nothing for the box's own captures. */
export function FootageLine({ skill }: { skill: Skill | undefined }) {
  const c = useSampleCredit(skill?.source.kind === 'sample' ? skill.source.sample_id : null)
  if (!c) return null
  return (
    <Typography variant="copy-xs" className="text-vesper-text-tertiary" data-testid="footage-credit">
      Sample footage:{' '}
      {c.sourceUrl ? (
        <a href={c.sourceUrl} target="_blank" rel="noopener noreferrer" className="rounded-vesper-half text-vesper-text-secondary underline underline-offset-2 outline-none hover:text-vesper-text-primary focus-visible:shadow-vesper-focus-ring">
          {c.name}
          <span className="sr-only"> (opens in a new tab)</span>
        </a>
      ) : (
        c.name
      )}
      {c.site && ` on ${c.site}`}
    </Typography>
  )
}
