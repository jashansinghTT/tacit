// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useId, useState, type FormEvent } from 'react'
import { Button } from '@tenstorrent/vesper/button'
import { Modal } from '@tenstorrent/vesper/modal'
import { Select } from '@tenstorrent/vesper/select'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import { cn } from '@/lib/cn'
import { tidy, useTrainee, useTraineeAsk, useTraineeNames } from './trainee'

const ADD = '__add'

/**
 * "Who is learning?" (design brief 9): the names seen on this box plus "Add a name", remembered in
 * this browser. Progress, practice and quiz results are saved under the chosen name.
 */
export function TraineePicker({
  className,
  onPicked,
  autoFocus,
  label = 'Who is learning?',
}: {
  className?: string
  onPicked?: (name: string) => void
  autoFocus?: boolean
  label?: string
}) {
  const name = useTrainee((s) => s.name)
  const setName = useTrainee((s) => s.setName)
  const names = useTraineeNames()
  const [adding, setAdding] = useState(false)
  const [draft, setDraft] = useState('')
  const id = useId()

  const pick = (n: string) => {
    setName(n)
    onPicked?.(tidy(n))
  }

  const add = (e: FormEvent) => {
    e.preventDefault()
    if (!tidy(draft)) return
    pick(draft)
    setDraft('')
    setAdding(false)
  }

  if (adding || names.length === 0) {
    return (
      <form onSubmit={add} className={cn('flex flex-col gap-vesper-2', className)} data-testid="trainee-add">
        <label htmlFor={`${id}-name`}>
          <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
            {label}
          </Typography>
        </label>
        <div className="flex items-center gap-vesper-2">
          <TextInput
            id={`${id}-name`}
            size="sm"
            value={draft}
            onChange={(e) => setDraft(e.currentTarget.value)}
            placeholder="Your full name"
            autoComplete="name"
            autoFocus={autoFocus || adding}
            className="w-64"
            data-testid="trainee-name"
          />
          <Button type="submit" size="sm" variant="subtle" disabled={!tidy(draft)} data-testid="trainee-save">
            Add
          </Button>
          {names.length > 0 && (
            <Button type="button" size="sm" variant="ghost" onClick={() => setAdding(false)}>
              Cancel
            </Button>
          )}
        </div>
      </form>
    )
  }

  return (
    <div className={cn('flex flex-col gap-vesper-2', className)}>
      <Typography as="span" variant="label-sm" className="text-vesper-text-secondary" id={`${id}-label`}>
        {label}
      </Typography>
      <Select
        size="sm"
        aria-labelledby={`${id}-label`}
        placeholder="Choose your name"
        options={[...names.map((n) => ({ value: n, label: n })), { value: ADD, label: 'Add a name…' }]}
        value={name}
        onValueChange={(v) => {
          if (v === ADD) setAdding(true)
          else if (v) pick(v)
        }}
        className="w-64"
        data-testid="trainee-select"
      />
    </div>
  )
}

/** The player asks for a name the first time it needs to save something. */
export function TraineeModal() {
  const open = useTraineeAsk((s) => s.open)
  const setOpen = useTraineeAsk((s) => s.setOpen)
  const picked = useTraineeAsk((s) => s.picked)
  return (
    <Modal open={open} onOpenChange={setOpen} title="Who is learning?" description="Practice and quiz results are saved under this name. Choose it once on this terminal." data-testid="trainee-modal">
      {open && <TraineePicker autoFocus label="Your name" onPicked={picked} />}
    </Modal>
  )
}
