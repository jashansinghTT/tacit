// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useId, useState } from 'react'
import { addToast } from '@tenstorrent/vesper/toast'
import { Checkmark, Copy } from '@tenstorrent/vesper/icons'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import { copyText } from '@/lib/clipboard'
import { cn } from '@/lib/cn'

/** A read-only value with a visible label and a copy action: paths, ids, URLs (brief 7.2). */
export function CopyField({ label, value, className, testId }: { label: string; value: string; className?: string; testId?: string }) {
  const id = useId()
  const [copied, setCopied] = useState(false)
  useEffect(() => {
    if (!copied) return
    const t = setTimeout(() => setCopied(false), 2000)
    return () => clearTimeout(t)
  }, [copied])
  const copy = async () => {
    const how = await copyText(value, document.getElementById(id))
    if (how === 'clipboard' || how === 'fallback') setCopied(true)
    else if (how === 'selected') {
      const input = document.getElementById(id) as HTMLInputElement | null
      input?.select()
      addToast({ variant: 'danger', timeout: false, content: "Couldn't copy. The text is selected: press Ctrl+C." })
    }
  }
  return (
    <label className={cn('flex flex-col gap-vesper-2', className)} data-testid={testId}>
      <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
        {label}
      </Typography>
      <TextInput
        id={id}
        size="sm"
        readOnly
        value={value}
        // the copy icon is a 24px target at least (WCAG 2.5.8)
        className="[&_.vesper-text-input-icon]:min-h-6 [&_.vesper-text-input-icon]:min-w-6 [&_.vesper-text-input-icon]:justify-center [&_input]:font-vesper-mono"
        iconRight={copied ? <Checkmark /> : <Copy />}
        iconRightAction={{ handler: copy, ariaLabel: `Copy ${label.toLowerCase()}` }}
      />
    </label>
  )
}
