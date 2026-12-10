// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { ReactNode } from 'react'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { Tag } from '@tenstorrent/vesper/tag'
import { Typography } from '@tenstorrent/vesper/typography'
import { ApiError } from '@/lib/api/client'
import { notInThisBuild, useSpec, type Spec } from '@/lib/robotics'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { EmptyState } from '@/components/ui/EmptyPill'
import { NotInThisBuild } from './NotInThisBuild'
import { cell, Head, Table, zebra } from './table'

/** Full contract, or read through an adapter (X-VLA): "reduced" says some fields are the adapter's reading. */
export function ContractTag({ contract }: { contract: 'full' | 'reduced' }) {
  return contract === 'full' ? (
    <Tag size="sm" variant="success-subtle" data-testid="contract-full">
      Full contract
    </Tag>
  ) : (
    <Tag size="sm" variant="warning-subtle" data-testid="contract-reduced">
      Reduced: through an adapter
    </Tag>
  )
}

function Mono({ children }: { children: ReactNode }) {
  return (
    <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
      {children}
    </Typography>
  )
}

const steps = (offsets: number[] | null) => (offsets ? offsets.map((o) => (o === 0 ? 't' : `t${o}`)).join(', ') : '---')

function SpecBody({ spec }: { spec: Spec }) {
  return (
    <div className="flex flex-col gap-vesper-8" data-testid="spec">
      <div className="flex flex-col gap-vesper-2">
        <div className="flex flex-wrap items-center gap-vesper-3">
          <Typography as="h2" variant="heading-xs">
            {spec.model}
          </Typography>
          <ContractTag contract={spec.contract} />
        </div>
        <Typography variant="copy-sm" className="text-vesper-text-secondary">
          {spec.embodiment ? (
            <>
              Embodiment <span className="font-vesper-mono text-vesper-text-primary">{spec.embodiment}</span> ·{' '}
            </>
          ) : null}
          {spec.horizon != null ? `${spec.horizon} actions per request` : 'horizon not stated'}
          {spec.fps != null ? ` at ${spec.fps} Hz` : ''}
          {spec.chunk_s != null ? ` (${spec.chunk_s} s a chunk)` : ''} · read from <span className="font-vesper-mono">{spec.url}/info</span>
        </Typography>
      </div>

      <section className="flex flex-col gap-vesper-3" aria-labelledby="spec-cameras">
        <Typography as="h3" id="spec-cameras" variant="label-md">
          Cameras
        </Typography>
        {spec.cameras.length === 0 ? (
          <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="spec-no-cameras">
            None: this policy reads state only.
          </Typography>
        ) : (
          <Table label="Cameras" testId="spec-cameras" minWidth="min-w-[40rem]">
            <Head cols={['Name', 'Frames', 'Which steps', 'Size', 'Canonical']} />
            <tbody className="[&>tr:first-child>td]:pt-vesper-4">
              {spec.cameras.map((c) => (
                <tr key={c.name} className={zebra}>
                  <td className={cell}>
                    <Mono>{c.name}</Mono>
                  </td>
                  <td className={cell}>
                    <Mono>{c.frames}</Mono>
                  </td>
                  <td className={cell}>
                    <Mono>{c.spacing_s != null ? `every ${c.spacing_s} s` : steps(c.offsets_steps)}</Mono>
                  </td>
                  <td className={`${cell} whitespace-normal`}>
                    <Typography as="span" variant="copy-xs" className="whitespace-normal! text-vesper-text-secondary">
                      {c.size}
                    </Typography>
                  </td>
                  <td className={cell}>
                    <Mono>{c.canonical_wh ? `${c.canonical_wh[0]}×${c.canonical_wh[1]}` : '---'}</Mono>
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </section>

      <div className="grid gap-vesper-8 lg:grid-cols-2">
        <Groups id="spec-state" title="State" rows={spec.state} />
        <Groups id="spec-actions" title={`Actions${spec.horizon != null ? ` (× ${spec.horizon} steps)` : ''}`} rows={spec.actions} />
      </div>

      <section className="flex flex-col gap-vesper-2" aria-labelledby="spec-instruction">
        <Typography as="h3" id="spec-instruction" variant="label-md">
          Instruction
        </Typography>
        <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="spec-instruction-text">
          {spec.instruction?.max_chars != null || spec.instruction?.token_budget != null
            ? [spec.instruction.max_chars != null && `up to ${spec.instruction.max_chars} characters`, spec.instruction.token_budget != null && `${spec.instruction.token_budget} tokens used`].filter(Boolean).join(', ') + '.'
            : 'No limits stated.'}
        </Typography>
      </section>

      {spec.notes.length > 0 && (
        <ul className="flex flex-col gap-vesper-1" data-testid="spec-notes">
          {spec.notes.map((n) => (
            <Typography as="li" key={n} variant="copy-xs" className="text-vesper-text-secondary">
              {n}
            </Typography>
          ))}
        </ul>
      )}
      {spec.command && <CommandBlock command={spec.command} label="Spec command" note="The same in a terminal on the box (add --json for this as JSON)." className="max-w-xl" />}
    </div>
  )
}

function Groups({ id, title, rows }: { id: string; title: string; rows: Spec['state'] }) {
  return (
    <section className="flex flex-col gap-vesper-3" aria-labelledby={id}>
      <Typography as="h3" id={id} variant="label-md">
        {title}
      </Typography>
      <Table label={title} testId={id} minWidth="min-w-[24rem]">
        <Head cols={['Group', 'Width', 'Units']} />
        <tbody className="[&>tr:first-child>td]:pt-vesper-4">
          {rows.map((g) => (
            <tr key={g.name} className={zebra}>
              <td className={cell}>
                <Mono>{g.name}</Mono>
              </td>
              <td className={cell}>
                <Mono>{g.width}</Mono>
              </td>
              <td className={`${cell} whitespace-normal`}>
                <Typography as="span" variant="copy-xs" className="whitespace-normal! text-vesper-text-secondary">
                  {g.units ?? 'as trained'}
                </Typography>
              </td>
            </tr>
          ))}
        </tbody>
      </Table>
    </section>
  )
}

/** The answer GET /spec gives when there is no spec to show, in its own words, with its next step. */
function SpecError({ error, name }: { error: unknown; name: string }) {
  if (notInThisBuild(error)) {
    return (
      <NotInThisBuild command={`tt robotics spec ${name}`} testId="spec-missing">
        shows it from a terminal on the box.
      </NotInThisBuild>
    )
  }
  const e = error instanceof ApiError ? error : null
  const next = typeof e?.detail.next_step === 'string' ? e.detail.next_step : null
  const command = typeof e?.detail.command === 'string' ? e.detail.command : null
  if (e?.status === 503) {
    return (
      <Admonition variant="warning" subtle size="sm" data-testid="spec-starting">
        {name} is still starting: its spec shows here once it answers (this page asks again every 5 s).
      </Admonition>
    )
  }
  const errors = Array.isArray(e?.detail.errors) ? (e.detail.errors as { field: string; problem: string }[]) : []
  return (
    <div className="flex flex-col gap-vesper-3" data-testid="spec-error" data-code={e?.code}>
      <Admonition variant={e?.status === 404 ? 'info' : 'danger'} size="sm">
        {e?.message ?? 'The spec could not be read.'}
      </Admonition>
      {errors.length > 0 && (
        <ul className="flex flex-col gap-vesper-1">
          {errors.map((x) => (
            <Typography as="li" key={x.field} variant="copy-xs-mono" className="text-vesper-text-secondary">
              {x.field}: {x.problem}
            </Typography>
          ))}
        </ul>
      )}
      {next && /^tt /.test(next) && <CommandBlock command={next} label="Next step" className="max-w-xl" />}
      {next && !/^tt /.test(next) && (
        <Typography variant="copy-sm" className="text-vesper-text-secondary">
          {next}
        </Typography>
      )}
      {command && <CommandBlock command={command} label="Spec command" note="The same in a terminal on the box." className="max-w-xl" />}
    </div>
  )
}

/** Spec (`tt robotics spec NAME`): cameras, state, instruction, actions and horizon, read from the policy's /info. */
export function SpecTab({ name }: { name: string }) {
  const spec = useSpec(name)
  if (spec.isLoading) return <Skeleton height={320} className="rounded-vesper-4" />
  if (spec.error) return <SpecError error={spec.error} name={name} />
  if (!spec.data) return <EmptyState title="No spec">Nothing came back.</EmptyState>
  return <SpecBody spec={spec.data} />
}
