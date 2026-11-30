import { useEffect, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Button } from '@tenstorrent/vesper/button'
import { Modal } from '@tenstorrent/vesper/modal'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { addToast } from '@tenstorrent/vesper/toast'
import { Typography } from '@tenstorrent/vesper/typography'
import { api } from '@/lib/api'
import { ApiError } from '@/lib/api/client'

const message = (e: unknown) => (e instanceof ApiError ? e.message : String(e))

/** Rename a skill (PATCH /api/skills/{id}). */
export function RenameSkillModal({ skill, onClose }: { skill: { id: string; title: string } | null; onClose: () => void }) {
  const qc = useQueryClient()
  const [title, setTitle] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => setTitle(skill?.title ?? ''), [skill])
  const save = async () => {
    if (!skill || !title.trim()) return
    setBusy(true)
    try {
      await api.patchSkill(skill.id, { title: title.trim() })
      await qc.invalidateQueries({ queryKey: ['skills'] })
      await qc.invalidateQueries({ queryKey: ['skill', skill.id] })
      onClose()
    } catch (e) {
      addToast({ variant: 'danger', timeout: false, content: `Couldn't rename it: ${message(e)}` })
    } finally {
      setBusy(false)
    }
  }
  return (
    <Modal open={skill !== null} onOpenChange={(o) => !o && onClose()} title="Rename skill" description="The name shows in the skills list, its lesson and its exports." closeOnClickOutside>
      <form
        className="flex flex-col gap-vesper-6"
        onSubmit={(e) => {
          e.preventDefault()
          void save()
        }}
      >
        <label className="flex flex-col gap-vesper-2">
          <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
            Name
          </Typography>
          <TextInput value={title} onChange={(e) => setTitle(e.currentTarget.value)} autoFocus data-testid="rename-input" />
        </label>
        <div className="flex justify-end gap-vesper-3">
          <Button type="button" variant="tertiary" size="sm" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" size="sm" disabled={busy || !title.trim() || title.trim() === skill?.title} data-testid="rename-save">
            Save
          </Button>
        </div>
      </form>
    </Modal>
  )
}

/** Delete a skill after a confirmation (DELETE /api/skills/{id}). */
export function DeleteSkillModal({ skill, onClose, onDeleted }: { skill: { id: string; title: string } | null; onClose: () => void; onDeleted?: () => void }) {
  const qc = useQueryClient()
  const [busy, setBusy] = useState(false)
  const remove = async () => {
    if (!skill) return
    setBusy(true)
    try {
      await api.deleteSkill(skill.id)
      await qc.invalidateQueries({ queryKey: ['skills'] })
      onClose()
      onDeleted?.()
      addToast({ variant: 'success', timeout: 4000, content: `Deleted “${skill.title}”.` })
    } catch (e) {
      addToast({ variant: 'danger', timeout: false, content: `Couldn't delete it: ${message(e)}` })
    } finally {
      setBusy(false)
    }
  }
  return (
    <Modal
      open={skill !== null}
      onOpenChange={(o) => !o && onClose()}
      title={`Delete “${skill?.title ?? ''}”?`}
      description="Its video, steps, lesson and robot artefacts go too. This cannot be undone."
      closeOnClickOutside
    >
      <div className="flex justify-end gap-vesper-3">
        <Button type="button" variant="tertiary" size="sm" onClick={onClose}>
          Cancel
        </Button>
        <Button type="button" variant="danger" size="sm" disabled={busy} onClick={() => void remove()} data-testid="delete-confirm">
          Delete
        </Button>
      </div>
    </Modal>
  )
}
