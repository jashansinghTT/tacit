// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useCallback, useEffect, useState } from 'react'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { Modal } from '@tenstorrent/vesper/modal'
import { Typography } from '@tenstorrent/vesper/typography'
import { ApiError } from '@/lib/api/client'
import type { JobV2 } from '@/lib/api/types'
import { alsoStops, chipsLabel, stopsWith, useRefreshRunning, useStop, type RunningModel, type StackInfo } from '@/lib/robotics'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { JobView } from './JobView'

export type StopTarget = { kind: 'model'; model: RunningModel; all: RunningModel[] } | { kind: 'stack'; stack: StackInfo }

const message = (e: unknown) => (e instanceof ApiError ? e.message : String(e))

/** Who started it, when it was not this app: stopping someone else's model deserves a second look. */
const STARTER: Record<string, string> = { tt: 'tt serve', other: 'someone outside TT-Robotics' }

/**
 * Stop a running model (`tt robotics stop NAME`) or everything a stack file started (`stop --stack FILE`),
 * after a confirmation that says what else goes with it: a co-host member's whole container, the chips freed.
 */
/** Which instances a stack's Stop stops (those it started) and which it leaves running (core slice 4). */
function StackStops({ stack }: { stack: StackInfo }) {
  if (stack.instances.some((i) => i.started_by_stack === undefined)) return null
  const runs = stack.instances.filter((i) => i.state === 'running')
  const stops = runs.filter((i) => i.started_by_stack).map((i) => `${i.name} (${chipsLabel(i.chips)})`)
  const keeps = runs.filter((i) => !i.started_by_stack).map((i) => i.name)
  return (
    <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="stop-stack-which">
      {stops.length ? `It stops ${stops.join(', ')}.` : 'It started nothing that runs now, so it stops nothing.'}
      {keeps.length ? ` ${keeps.join(', ')} ${keeps.length === 1 ? 'keeps' : 'keep'} running: this stack did not start ${keeps.length === 1 ? 'it' : 'them'}.` : ''}
    </Typography>
  )
}

export function StopDialog({ target, onClose }: { target: StopTarget | null; onClose: () => void }) {
  const stop = useStop()
  const refresh = useRefreshRunning()
  const [jobId, setJobId] = useState<string | null>(null)
  const [finished, setFinished] = useState<JobV2 | null>(null)
  const [error, setError] = useState<string | null>(null)
  const key = target ? (target.kind === 'model' ? target.model.name : target.stack.path) : null
  useEffect(() => {
    setJobId(null)
    setFinished(null)
    setError(null)
  }, [key])

  const start = async () => {
    if (!target) return
    setError(null)
    try {
      // a co-host member stops with its co-host, by the co-host's name (the API refuses a member alone); this dialog
      // is the question the API asks before stopping a model TT-Robotics did not start, so the answer goes with it
      const job = await stop.mutateAsync(target.kind === 'model' ? { name: target.model.group ?? target.model.name, yes: true } : { stack: target.stack.name })
      setJobId(job.id)
    } catch (e) {
      setError(message(e))
    }
  }
  const onFinished = useCallback(
    (job: JobV2) => {
      setFinished(job)
      refresh()
    },
    [refresh],
  )

  const title = target ? (target.kind === 'model' ? (target.model.group ? `Stop the ${target.model.group} co-host?` : `Stop ${target.model.name}?`) : `Stop the ${target.stack.name} stack?`) : 'Stop'
  const command = target ? (target.kind === 'model' ? (target.model.commands.stop ?? null) : target.stack.commands.stop) : null
  const others = target?.kind === 'model' ? stopsWith(target.model, target.all) : []
  // tt-model stops the unnamed instance of a bundle only together with its other instances: name each, and whose
  const along = target?.kind === 'model' ? alsoStops(target.model, target.all) : []
  const alongTheirs = along.filter((m) => STARTER[m.started_by])
  const description =
    target?.kind === 'stack'
      ? 'Stops every instance this stack file started, and nothing else.'
      : target && target.model.chips.length === 0
        ? 'It runs on the CPU, so no chip is freed.'
        : target
          ? `tt stops its container${along.length ? ` and ${along.length === 1 ? 'one other' : `${along.length} others`},` : ''} and frees ${chipsLabel([...target.model.chips, ...along.flatMap((m) => m.chips)])}.`
          : ''
  // a closed Stop dialog leaves nothing in the page (a native <dialog> stays in the DOM otherwise, and a second
  // StopDialog nested in the Serve dialog would duplicate every test id)
  if (target === null) return null
  return (
    <Modal open={target !== null} onOpenChange={(o) => !o && onClose()} title={title} description={description} width={640} data-testid="stop-dialog" className="max-h-[90vh]">
      <div className="flex flex-col gap-vesper-5">
        {!jobId && target?.kind === 'model' && (
          <>
            {others.length > 0 && (
              <Admonition variant="warning" subtle size="sm" data-testid="stop-cohost">
                {target.model.name} shares one container with {others.map((o) => o.name).join(', ')} (the {target.model.group} co-host): they stop too.
              </Admonition>
            )}
            {along.length > 0 && (
              <Admonition variant="warning" subtle size="sm" data-testid="stop-also">
                {along.map((m) => `${m.group ?? m.name} (${chipsLabel(m.chips)})`).join(', ')} {along.length === 1 ? 'stops' : 'stop'} too: tt-model cannot stop{' '}
                {target.model.group ?? target.model.name} without the other instances of {target.model.bundle || target.model.model}.
                {alongTheirs.map((m) => ` ${m.group ?? m.name} was started by ${STARTER[m.started_by]}${m.owner ? ` (its container runs as ${m.owner})` : ''}, not by TT-Robotics.`).join('')}
              </Admonition>
            )}
            {target.model.stack && (
              <Typography variant="copy-sm" className="text-vesper-text-secondary">
                The {target.model.stack} stack started it; the rest of that stack keeps running.
              </Typography>
            )}
            {STARTER[target.model.started_by] && (
              <Admonition variant="warning" subtle size="sm" data-testid="stop-not-ours">
                It was started by {STARTER[target.model.started_by]}
                {target.model.owner ? ` (its container runs as ${target.model.owner})` : ''}, not by TT-Robotics. Make sure nobody needs it.
              </Admonition>
            )}
          </>
        )}
        {!jobId && target?.kind === 'stack' && <StackStops stack={target.stack} />}
        {!jobId && command && <CommandBlock command={command} label="Stop command" note="The same in a terminal on the box." />}
        {error && (
          <Admonition variant="danger" size="sm" data-testid="stop-error">
            {error}
          </Admonition>
        )}
        {jobId && <JobView jobId={jobId} title={title.replace(/\?$/, '')} onFinished={onFinished} />}
        {finished?.status === 'done' && (
          <Admonition variant="success" size="sm" data-testid="stop-done">
            Stopped.{target?.kind === 'model' && target.model.chips.length > 0 ? ` ${chipsLabel(target.model.chips)} ${target.model.chips.length === 1 ? 'is' : 'are'} free.` : ''}
          </Admonition>
        )}
        <div className="flex justify-end gap-vesper-3">
          {jobId ? (
            <Button type="button" variant="subtle" size="sm" onClick={onClose} data-testid="stop-close">
              Close
            </Button>
          ) : (
            <>
              <Button type="button" variant="tertiary" size="sm" onClick={onClose}>
                Cancel
              </Button>
              <Button type="button" variant="danger" size="sm" disabled={stop.isPending} onClick={() => void start()} data-testid="stop-start">
                Stop
              </Button>
            </>
          )}
        </div>
      </div>
    </Modal>
  )
}
