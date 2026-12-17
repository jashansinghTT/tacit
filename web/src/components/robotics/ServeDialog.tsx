// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { Checkbox } from '@tenstorrent/vesper/checkbox'
import { Modal } from '@tenstorrent/vesper/modal'
import { Typography } from '@tenstorrent/vesper/typography'
import { ApiError } from '@/lib/api/client'
import type { JobV2 } from '@/lib/api/types'
import { cn } from '@/lib/cn'
import { isFinal, useCancelJob } from '@/lib/jobs'
import { chipsLabel, instanceNote, notInThisBuild, useApiHas, usePreflight, useRefreshRunning, useRunning, useServe, type ModelRow, type Preflight, type PreflightHolder, type StackInfo } from '@/lib/robotics'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { JobView } from './JobView'
import { NotInThisBuild } from './NotInThisBuild'
import { StopDialog, type StopTarget } from './StopDialog'
import { InstanceIndicator, RoleTag, VerifiedTag, WithCode } from './tags'

export type ServeTarget = { kind: 'model'; row: ModelRow } | { kind: 'stack'; stack: StackInfo }

/** A refusal in the API's words, and its next step when it gives one (`tt model stop MODEL` for one already serving). */
const refusal = (e: unknown) => ({
  message: e instanceof ApiError ? e.message : String(e),
  next: e instanceof ApiError && typeof e.detail.next_step === 'string' ? e.detail.next_step : null,
})

/** The endpoint a finished serve job reports, if it reports one. */
function endpointOf(job: JobV2 | null): string | null {
  const r = job?.result as { endpoint?: unknown } | null | undefined
  return typeof r?.endpoint === 'string' ? r.endpoint : null
}

/**
 * Serve one model (`tt robotics serve MODEL`, which runs `tt serve`) or a stack file (`--stack FILE`, which
 * runs `tt-model deploy`). Before: what it serves, the command, and for an unverified bundle the confirmation
 * tt would ask for in a terminal. After: the job's own command, checklist and live log, then ready or the
 * failure card. Closing the dialog does not stop the job.
 */
export function ServeDialog({ target, onClose }: { target: ServeTarget | null; onClose: () => void }) {
  const serve = useServe()
  const cancel = useCancelJob()
  const refresh = useRefreshRunning()
  const [confirmed, setConfirmed] = useState(false)
  const [jobId, setJobId] = useState<string | null>(null)
  const [finished, setFinished] = useState<JobV2 | null>(null)
  const [error, setError] = useState<{ message: string; next: string | null } | null>(null)
  // this build cannot serve from the browser yet (v3 D21): the terminal can
  const [missing, setMissing] = useState(false)
  // core's preflight (D39): the chip and port serve would use, or what holds them, before Start; asked only when this
  // build serves it (a backend without it gets no request)
  const pfHas = useApiHas('/api/robotics/serve/preflight')
  const qc = useQueryClient()
  const pf = usePreflight(target?.kind === 'model' && !jobId && pfHas ? target.row.id : null)
  const status = useRunning()
  const [stopping, setStopping] = useState<StopTarget | null>(null)
  const stopHolder = (h: PreflightHolder) => {
    const all = status.data?.models ?? []
    const row = all.find((m) => (m.group ?? m.name) === h.name)
    if (row) setStopping({ kind: 'model', model: row, all })
  }
  // an older build without the preflight serves as before; while it is read, or while it refuses, Start waits
  const pfMissing = pfHas === false || notInThisBuild(pf.error)
  const pfBlocks = target?.kind === 'model' && !pfMissing && (pfHas === undefined || pf.isPending || pf.data?.ok === false)
  const refused = target?.kind === 'model' && !jobId && pf.data?.ok === false ? pf.data : null

  const key = target ? (target.kind === 'model' ? target.row.id : target.stack.path) : null
  useEffect(() => {
    setConfirmed(false)
    setJobId(null)
    setFinished(null)
    setError(null)
    setMissing(false)
  }, [key])

  // a stack asks once for the unverified bundles it would start (not the ones it reuses), as tt asks for one model
  const stackUnverified = target?.kind === 'stack' ? (target.stack.unverified ?? []).filter((u) => target.stack.instances.find((i) => i.name === u.name)?.state !== 'running') : []
  const unverified = target?.kind === 'model' ? !target.row.verified : stackUnverified.length > 0
  const start = async () => {
    if (!target) return
    setError(null)
    setMissing(false)
    setFinished(null)
    try {
      const job = await serve.mutateAsync(target.kind === 'model' ? { model: target.row.id, yes: unverified ? confirmed : undefined } : { stack: target.stack.name, yes: unverified ? confirmed : undefined })
      setJobId(job.id)
      refresh()
    } catch (e) {
      // something took the chip or port since the preflight was read: core's 409 carries the document, shown in its place
      if (e instanceof ApiError && e.code === 'preflight' && target.kind === 'model') qc.setQueryData(['robotics', 'preflight', target.row.id], e.detail)
      else if (notInThisBuild(e)) setMissing(true)
      else setError(refusal(e))
    }
  }
  const onFinished = useCallback(
    (job: JobV2) => {
      setFinished(job)
      refresh()
    },
    [refresh],
  )

  const name = target ? (target.kind === 'model' ? target.row.name : `the ${target.stack.name} stack`) : ''
  const running = jobId !== null && !(finished && isFinal(finished.status))
  return (
    <Modal
      open={target !== null}
      onOpenChange={(o) => !o && onClose()}
      title={`Serve ${name}`}
      description={
        target?.kind === 'stack'
          ? 'tt-model starts the instances that are not running, reuses the ones that are, and waits until each endpoint answers.'
          : refused
            ? refused.reason === 'no_free_chip'
              ? 'It needs a free Blackhole chip, and none is free now.'
              : 'It needs a free chip and port, and something holds them now.'
            : 'tt serves it on a free Blackhole chip and waits until it answers.'
      }
      width={720}
      data-testid="serve-dialog"
      className="max-h-[90vh]"
    >
      <div className="flex flex-col gap-vesper-6">
        {target && !jobId && (
          <>
            {target.kind === 'model' ? <ModelFacts row={target.row} /> : <StackFacts stack={target.stack} />}
            {target.kind === 'model' && !pfMissing && (pf.data ? <PreflightView pf={pf.data} onStop={stopHolder} canStop={(h) => (status.data?.models ?? []).some((m) => (m.group ?? m.name) === h.name)} /> : pf.isPending ? (
              <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="serve-preflight-checking">
                Checking which chip and port it would use…
              </Typography>
            ) : pf.error ? (
              <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="serve-preflight-error">
                Which chip and port it would use could not be read ({refusal(pf.error).message}). Serve still checks before it starts anything.
              </Typography>
            ) : null)}
            {unverified && (
              <div className="flex flex-col gap-vesper-3">
                <Admonition variant="warning" subtle size="sm">
                  {target.kind === 'model' ? (
                    'Tenstorrent has not verified this community bundle. In a terminal tt asks before it serves one; confirm here to answer for it.'
                  ) : (
                    <>
                      Tenstorrent has not verified {stackUnverified.length === 1 ? 'this bundle' : 'these bundles'} of the stack:{' '}
                      {stackUnverified.map((u, i) => (
                        <span key={u.name}>
                          {i > 0 ? ', ' : ''}
                          {u.name} (<span className="font-vesper-mono">{u.model}</span>)
                        </span>
                      ))}
                      . In a terminal serve asks before it starts {stackUnverified.length === 1 ? 'it' : 'them'}; confirm here to answer for it.
                    </>
                  )}
                </Admonition>
                <Checkbox
                  checked={confirmed}
                  onChange={(e) => setConfirmed(e.currentTarget.checked)}
                  text={target.kind === 'model' || stackUnverified.length === 1 ? 'Serve this unverified bundle' : 'Serve these unverified bundles'}
                  data-testid="serve-confirm"
                />
              </div>
            )}
            <CommandBlock
              command={target.kind === 'model' ? target.row.command : target.stack.commands.serve}
              label="Serve command"
              testId="serve-command"
              note={unverified ? `The same in a terminal on the box; there ${target.kind === 'model' ? 'tt' : 'serve'} asks you to confirm (or add --yes).` : 'The same in a terminal on the box.'}
            />
          </>
        )}
        {missing && target && (
          <NotInThisBuild command={target.kind === 'model' ? target.row.command : target.stack.commands.serve} testId="serve-missing">
            serves it from a terminal on the box; serving from here arrives with the next part of the app.
          </NotInThisBuild>
        )}
        {error && (
          <div className="flex flex-col gap-vesper-3" data-testid="serve-error">
            <Admonition variant="danger" size="sm">
              {error.message}
            </Admonition>
            {error.next && <CommandBlock command={error.next} label="Next step" note="What to run instead, in a terminal on the box." />}
          </div>
        )}
        {jobId && <JobView jobId={jobId} title={`Serve ${name}`} onFinished={onFinished} onRetry={() => void start()} />}
        {finished?.status === 'done' && (
          <Admonition variant="success" size="sm" data-testid="serve-ready">
            Ready. {endpointOf(finished) ? `It answers at ${endpointOf(finished)}.` : 'Every endpoint answers.'} It is listed under Running.
          </Admonition>
        )}
        <div className="flex flex-wrap items-center justify-end gap-vesper-3">
          {running && (
            <Typography as="span" variant="copy-xs" className="mr-auto text-vesper-text-secondary">
              Closing this keeps it running; Runs has its log.
            </Typography>
          )}
          {running ? (
            <>
              <Button type="button" variant="tertiary" size="sm" disabled={cancel.isPending} onClick={() => jobId && cancel.mutate(jobId)} data-testid="serve-cancel">
                Cancel serving
              </Button>
              <Button type="button" variant="subtle" size="sm" onClick={onClose}>
                Close
              </Button>
            </>
          ) : jobId ? (
            <Button type="button" variant="subtle" size="sm" onClick={onClose} data-testid="serve-close">
              Close
            </Button>
          ) : (
            <>
              <Button type="button" variant="tertiary" size="sm" onClick={onClose}>
                Cancel
              </Button>
              <Button type="button" size="sm" disabled={serve.isPending || (unverified && !confirmed) || pfBlocks} onClick={() => void start()} data-testid="serve-start">
                Serve
              </Button>
            </>
          )}
        </div>
      </div>
      <StopDialog
        target={stopping}
        onClose={() => {
          setStopping(null)
          void pf.refetch()
        }}
      />
    </Modal>
  )
}

/** What a holder is, when it is not a model: a process (its pid), a container tt did not start, or unknown. */
const holderWhat = (h: PreflightHolder) =>
  h.kind === 'process' ? (h.pid ? `a process, pid ${h.pid}` : 'a process') : h.kind === 'container' ? 'a container tt did not start' : h.kind === 'unknown' ? 'cannot tell what' : null

/** What the preflight found: the chip and port serve will use, or each holder with the command that frees it. */
function PreflightView({ pf, onStop, canStop }: { pf: Preflight; onStop: (h: PreflightHolder) => void; canStop: (h: PreflightHolder) => boolean }) {
  if (pf.ok)
    return (
      <Admonition variant="info" subtle size="sm" data-testid="serve-preflight" data-ok="true">
        It will use {chipsLabel(pf.chips ?? [])}, port {pf.port}
        {pf.picked ? ': free now, chosen because nothing else was asked for' : ''}.
        {pf.adds.length > 0 && (
          <>
            {' '}
            tt-model would take a chip a process outside docker holds, so the serve passes <code className="font-vesper-mono">{pf.adds.join(' ')}</code>.
          </>
        )}
      </Admonition>
    )
  return (
    <div className="flex flex-col gap-vesper-3" data-testid="serve-preflight" data-ok="false" data-reason={pf.reason}>
      <Admonition variant="warning" size="sm">
        {pf.error?.cause ?? 'tt would not start it'}.{' '}
        {/* the card's detail names the holders again: listed below, so only what to wait for */}
        {pf.holders.length ? `Nothing starts until ${pf.holders.length === 1 ? 'it is' : 'one is'} free.` : (pf.error?.detail ?? '')}
      </Admonition>
      <ul className="flex flex-col gap-vesper-3">
        {pf.holders.map((h) => (
          <li key={`${h.chip}-${h.name}`} className="flex flex-col gap-vesper-2" data-testid={`preflight-holder-${h.name}`}>
            <Typography variant="copy-sm">
              {h.chip != null ? `Chip ${h.chip}` : `Port ${h.port}`}: <span className="font-vesper-mono">{h.name}</span>
              {h.model && h.model !== h.name ? <span className="text-vesper-text-secondary"> ({h.model})</span> : holderWhat(h) ? <span className="text-vesper-text-secondary"> ({holderWhat(h)})</span> : null}
            </Typography>
            {h.stop ? (
              <div className="flex flex-wrap items-end gap-vesper-3">
                <CommandBlock command={h.stop} label={`Stop ${h.name}`} className="min-w-0 flex-1" testId={`preflight-stop-command-${h.name}`} />
                {canStop(h) && (
                  <Button type="button" size="sm" variant="tertiary" onClick={() => onStop(h)} aria-label={`Stop ${h.name}`} data-testid={`preflight-stop-${h.name}`}>
                    Stop
                  </Button>
                )}
              </div>
            ) : h.kind === 'claim' ? (
              <Typography variant="copy-xs" className="text-vesper-text-secondary" data-testid={`preflight-holder-note-${h.name}`}>
                A training run: the chip is free again when it ends.{' '}
                <Link to="/train" className="underline">
                  Train
                </Link>{' '}
                shows it and stops it.
              </Typography>
            ) : (
              <Typography variant="copy-xs" className="text-vesper-text-secondary" data-testid={`preflight-holder-note-${h.name}`}>
                {h.kind === 'unknown' ? 'TT-Robotics cannot tell what it is, so it does not stop it.' : 'tt did not start it, so TT-Robotics does not stop it.'}
              </Typography>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}

function Fact({ label, children, className }: { label: string; children: ReactNode; className?: string }) {
  return (
    <div className={cn('flex flex-col gap-vesper-1', className)}>
      <Typography as="dt" variant="label-xs" className="text-vesper-text-secondary">
        {label}
      </Typography>
      <dd className="flex flex-wrap items-center gap-vesper-2">{children}</dd>
    </div>
  )
}

function ModelFacts({ row }: { row: ModelRow }) {
  return (
    <dl className="grid grid-cols-2 gap-vesper-4 rounded-vesper-1 bg-vesper-tint-neutral-100 p-vesper-4 sm:grid-cols-4">
      <Fact label="Bundle" className="col-span-2 sm:col-span-4">
        <Typography as="span" variant="copy-sm-mono" className="break-all">
          {row.id}
        </Typography>
      </Fact>
      <Fact label="Role">
        <RoleTag role={row.role} />
      </Fact>
      <Fact label="Source">
        <Typography as="span" variant="copy-sm">
          {row.source}
        </Typography>
        <VerifiedTag verified={row.verified} />
      </Fact>
      <Fact label="Hardware">
        <Typography as="span" variant="copy-sm-mono">
          {row.hardware.join(', ')}
        </Typography>
      </Fact>
      <Fact label="Download">
        <Typography as="span" variant="copy-sm">
          {row.cached ? 'On disk' : row.size_gb != null ? `${row.size_gb} GB first` : 'Pulled first'}
        </Typography>
      </Fact>
    </dl>
  )
}

function StackFacts({ stack }: { stack: StackInfo }) {
  return (
    <div className="flex flex-col gap-vesper-3 rounded-vesper-1 bg-vesper-tint-neutral-100 p-vesper-4">
      <Typography variant="copy-sm" className="text-vesper-text-secondary">
        <span className="font-vesper-mono text-vesper-text-primary">{stack.path}</span>
        {stack.description && (
          <>
            {' · '}
            <WithCode text={stack.description} />
          </>
        )}
      </Typography>
      <ul className="flex flex-col gap-vesper-2">
        {stack.instances.map((i) => {
          const note = instanceNote(i)
          return (
            <li key={i.name} className="flex flex-wrap items-baseline gap-x-vesper-2" data-testid={`serve-instance-${i.name}`} data-state={i.state}>
              {i.state && <InstanceIndicator state={i.state} />}
              <Typography as="span" variant="label-sm">
                {i.name}
              </Typography>
              <Typography as="span" variant="copy-xs-mono" className="text-vesper-text-secondary">
                {i.model} · {chipsLabel(i.chips)}
                {i.port != null ? ` · port ${i.port}` : ''}
              </Typography>
              {note && (
                <Typography as="span" variant="copy-xs" className="basis-full text-vesper-text-secondary">
                  {note}
                </Typography>
              )}
            </li>
          )
        })}
      </ul>
      {stack.instances.some((i) => i.state) && (
        <Typography variant="copy-xs" className="text-vesper-text-secondary">
          Serve starts what is not running and reuses what is. If an instance is blocked, it starts nothing: free that chip first.
        </Typography>
      )}
    </div>
  )
}
