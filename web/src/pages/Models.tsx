// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useMemo, useState, type ReactNode } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { Chip } from '@tenstorrent/vesper/chip'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { Copy } from '@tenstorrent/vesper/icons'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { addToast } from '@tenstorrent/vesper/toast'
import { Typography } from '@tenstorrent/vesper/typography'
import { ApiError } from '@/lib/api/client'
import { copyText } from '@/lib/clipboard'
import { cn } from '@/lib/cn'
import { formatDuration } from '@/lib/duration'
import { ageLabel, chipsLabel, instanceNote, notInThisBuild, runningById, useApiHas, useFirstScreen, usePrefetchPreflight, useCatalog, useRefreshCatalog, useRunning, useStacks, type CatalogSource, type ModelRow, type RunningModel, type StackInfo } from '@/lib/robotics'
import { useChips, type Holder } from '@/lib/train'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { EmptyState } from '@/components/ui/EmptyPill'
import { LogsDialog } from '@/components/robotics/LogsDialog'
import { NotInThisBuild } from '@/components/robotics/NotInThisBuild'
import { ServeDialog, type ServeTarget } from '@/components/robotics/ServeDialog'
import { StopDialog, type StopTarget } from '@/components/robotics/StopDialog'
import { HealthIndicator, InstanceIndicator, RoleTag, VerifiedTag, WithCode } from '@/components/robotics/tags'
import { cell, Head, Table, zebra } from '@/components/robotics/table'
import { MONO_STATUS } from '@/components/step/status'


function Section({ id, title, intro, aside, children, testId }: { id: string; title: string; intro: ReactNode; aside?: ReactNode; children: ReactNode; testId: string }) {
  return (
    <section className="flex flex-col gap-vesper-4" aria-labelledby={id} data-testid={testId}>
      <div className="flex flex-wrap items-end justify-between gap-vesper-4">
        <div className="flex max-w-2xl flex-col gap-vesper-1">
          <Typography as="h2" id={id} variant="heading-xs">
            {title}
          </Typography>
          <Typography variant="copy-sm" className="text-vesper-text-secondary">
            {intro}
          </Typography>
        </div>
        {aside}
      </div>
      {children}
    </section>
  )
}

async function copyValue(value: string, what: string) {
  const how = await copyText(value)
  addToast(
    how === 'clipboard' || how === 'fallback'
      ? { variant: 'success', timeout: 3000, content: `Copied the ${what}.` }
      : { variant: 'danger', timeout: false, content: `Couldn't copy the ${what}: ${value}` },
  )
}

/** The model's name with its role tag, and a second line that may wrap (the table then fits 1280 px). */
function NameCell({ name, role, sub, mono, to }: { name: string; role: string | null; sub: string; mono?: boolean; to?: string }) {
  return (
    <td className={cn(cell, 'whitespace-normal')}>
      <span className="flex items-center gap-vesper-2">
        {to ? (
          <Typography as={Link} to={to} variant="label-md" className="whitespace-nowrap text-vesper-text-link-default underline underline-offset-2 outline-none hover:text-vesper-text-link-hover focus-visible:rounded-vesper-half focus-visible:shadow-vesper-focus-ring" data-testid={`open-${name}`}>
            {name}
          </Typography>
        ) : (
          <Typography as="span" variant="label-md" className="whitespace-nowrap">
            {name}
          </Typography>
        )}
        <RoleTag role={role} />
      </span>
      <Typography as="span" variant={mono ? 'copy-xs-mono' : 'copy-xs'} className="block max-w-xs break-words whitespace-normal! text-vesper-text-secondary">
        {sub}
      </Typography>
    </td>
  )
}

/** What else the row says about where it came from: its co-host group, its stack, the CPU. */
function origin(m: RunningModel): string {
  return [m.model, m.group && `${m.group} co-host`, m.stack && `${m.stack} stack`, m.chips.length === 0 && 'CPU reference server'].filter(Boolean).join(' · ')
}

// ------------------------------------------------------------------------------------------- running
function RunningTable({ models, onLogs, onStop }: { models: RunningModel[]; onLogs: (m: RunningModel) => void; onStop: (m: RunningModel) => void }) {
  // policies first: they are what this section is for; then by chip
  const rows = [...models].sort((a, b) => Number(b.role === 'policy') - Number(a.role === 'policy') || (a.chips[0] ?? -1) - (b.chips[0] ?? -1))
  return (
    <Table label="Running models" testId="running-table">
      <Head cols={['Model', 'Where', 'Endpoint', 'Health', { sr: 'Actions' }]} />
      <tbody className="[&>tr:first-child>td]:pt-vesper-4">
        {rows.map((m) => (
          <tr key={m.name} data-testid={`running-${m.name}`} data-health={m.health} className={zebra}>
            <NameCell name={m.name} role={m.role} sub={origin(m)} to={`/models/${encodeURIComponent(m.name)}`} />
            <td className={cell}>
              <Typography as="span" variant="copy-sm-mono">
                {chipsLabel(m.chips)}
              </Typography>
            </td>
            <td className={cell}>
              {m.endpoint ? (
                <span className="flex items-center gap-vesper-1">
                  <Typography as="span" variant="copy-sm-mono">
                    {m.endpoint}
                  </Typography>
                  <IconButton type="button" size="xs" variant="ghost" icon={<Copy />} aria-label={`Copy the endpoint of ${m.name}`} onClick={() => void copyValue(m.endpoint!, 'endpoint')} />
                </span>
              ) : (
                '---'
              )}
            </td>
            <td className={cell}>
              <HealthIndicator health={m.health} />
              {/* ready: how long it has run; otherwise what the health rests on */}
              <Typography as="span" variant="copy-xs-mono" className="block pt-vesper-1 text-vesper-text-secondary tabular-nums" data-testid={`why-${m.name}`}>
                {m.health !== 'ready' && m.why ? m.why : m.uptime_s != null ? `up ${formatDuration(m.uptime_s * 1000, { min: 0 })}` : '---'}
              </Typography>
            </td>
            <td className={cn(cell, 'text-right')}>
              <span className="inline-flex items-center gap-vesper-4">
                <TextButton type="button" variant="contrast" size="sm" onClick={() => onLogs(m)} aria-label={`Logs of ${m.name}`} data-testid={`logs-${m.name}`}>
                  Logs
                </TextButton>
                {m.commands.stop && (
                  <TextButton type="button" variant="contrast" size="sm" onClick={() => onStop(m)} aria-label={`Stop ${m.name}`} data-testid={`stop-${m.name}`}>
                    Stop
                  </TextButton>
                )}
              </span>
            </td>
          </tr>
        ))}
      </tbody>
    </Table>
  )
}

// ------------------------------------------------------------------------------------------- catalog
type RoleFilter = 'all' | 'policy' | 'perception'
const ROLE_FILTERS: { key: RoleFilter; label: string }[] = [
  { key: 'all', label: 'All' },
  { key: 'policy', label: 'Policies' },
  { key: 'perception', label: 'Perception' },
]

function CatalogTable({ rows, running, checking, onServe }: { rows: ModelRow[]; running: Map<string, RunningModel>; checking: boolean; onServe: (r: ModelRow) => void }) {
  const ahead = usePrefetchPreflight()
  return (
    <Table label="Robotics models" testId="catalog-table">
      <Head cols={['Model', 'Hardware', 'Size', 'On disk', 'Verified', { sr: 'Serve' }]} />
      <tbody className="[&>tr:first-child>td]:pt-vesper-4">
        {rows.map((r) => {
          const live = running.get(r.id)
          return (
            <tr key={r.id} data-testid={`model-${r.id}`} data-verified={r.verified} className={zebra}>
              <NameCell name={r.name} role={r.role} sub={r.id} mono />
              <td className={cell}>
                <Typography as="span" variant="copy-sm-mono" className={r.runs_here === false ? 'text-vesper-text-secondary' : undefined}>
                  {r.hardware.join(', ')}
                </Typography>
              </td>
              <td className={cell}>
                <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                  {r.size_gb != null ? `${r.size_gb} GB` : '---'}
                </Typography>
              </td>
              <td className={cell}>
                <Typography as="span" variant="copy-sm">
                  {r.cached ? 'Yes' : '---'}
                </Typography>
              </td>
              <td className={cell}>
                <VerifiedTag verified={r.verified} />
              </td>
              <td className={cn(cell, 'text-right')}>
                {live ? (
                  // a co-host bundle runs as its co-host (its members are rows in Running)
                  <StatusIndicator as="span" state="ready" label={`Running as ${live.group ?? live.name}`} className={MONO_STATUS} data-testid={`running-as-${r.id}`} />
                ) : checking && r.runs_here !== false ? (
                  // until status answers, a bundle may already run: no Serve to press yet
                  <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary" data-testid={`checking-${r.id}`}>
                    Checking…
                  </Typography>
                ) : r.runs_here !== false ? (
                  <Button
                    type="button"
                    size="xs"
                    variant="subtle"
                    onClick={() => onServe(r)}
                    onMouseEnter={() => ahead.soon(r.id)}
                    onFocus={() => ahead.soon(r.id)}
                    onMouseLeave={ahead.cancel}
                    onBlur={ahead.cancel}
                    aria-label={`Serve ${r.name} (${r.id})`}
                    data-testid={`serve-${r.id}`}
                  >
                    Serve
                  </Button>
                ) : (
                  <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
                    Needs {r.hardware.join(' or ')}
                  </Typography>
                )}
              </td>
            </tr>
          )
        })}
      </tbody>
    </Table>
  )
}

/** Where the rows come from: tt's own command, for which board, and how long ago it answered. */
function CatalogFrom({ source }: { source: CatalogSource }) {
  const age = ageLabel(source.age_s)
  const note = [
    `tt's catalog${source.device ? ` for ${source.device}` : ''}${age ? `, read ${age} ago` : ''}.`,
    source.filter === 'known ids' ? 'This tt has no pipeline tags, so robotics models are found by their ids.' : null,
  ]
    .filter(Boolean)
    .join(' ')
  return <CommandBlock command={source.command} label="Catalog command" note={note} className="max-w-2xl" testId="catalog-command" />
}

/** tt failed and no earlier copy exists (502 `catalog_unavailable`): why, and the tt command to run to see more. */
function CatalogError({ error }: { error: unknown }) {
  const next = error instanceof ApiError && typeof error.detail.next_step === 'string' ? error.detail.next_step : null
  return (
    <div className="flex flex-col gap-vesper-3" data-testid="catalog-error">
      <Admonition variant="danger" size="sm">
        {error instanceof ApiError ? error.message : 'The catalog could not be read.'}
      </Admonition>
      {next && <CommandBlock command={next} label="Catalog command" note="Run it on the box to see what tt says." className="max-w-2xl" />}
    </div>
  )
}

/** No free chip: one line naming what holds each chip, with Stop where a model tt served holds it. Train's chip read
 *  names every holder (a training run, a process tt did not start); a build without it names the models only. */
function ChipsHeld({ models, onStop }: { models: RunningModel[]; onStop: (m: RunningModel) => void }) {
  const box = useChips()
  const byChip = new Map<number, RunningModel>()
  for (const m of models) for (const c of m.chips) if (!byChip.has(c)) byChip.set(c, m)
  const other = new Map<number, Holder>()
  for (const c of box.data?.chips ?? []) if (c.holder && !byChip.has(c.id)) other.set(c.id, c.holder)
  const chips = [...new Set([...byChip.keys(), ...other.keys()])].sort((a, b) => a - b)
  return (
    <div className="flex flex-wrap items-center gap-x-vesper-4 gap-y-vesper-2" data-testid="free-chips">
      <Typography as="span" variant="copy-sm" className="text-vesper-text-secondary">
        Every chip is in use; stop one to serve another:
      </Typography>
      {chips.map((c) => {
        const m = byChip.get(c)
        if (!m) {
          const h = other.get(c)!
          return (
            <Typography as="span" key={c} variant="copy-sm" data-testid={`chip-held-${c}`}>
              chip {c}: <span className="font-vesper-mono">{h.name}</span>{' '}
              {h.kind === 'claim' ? (
                <span className="text-vesper-text-secondary">
                  (a training run,{' '}
                  <Link to="/train" className="underline">
                    on Train
                  </Link>
                  )
                </span>
              ) : (
                <span className="text-vesper-text-secondary">(tt did not start it)</span>
              )}
            </Typography>
          )
        }
        const who = m.group ?? m.name
        return (
          <span key={c} className="flex items-center gap-vesper-2" data-testid={`chip-held-${c}`}>
            <Typography as="span" variant="copy-sm">
              chip {c}: <span className="font-vesper-mono">{who}</span>
            </Typography>
            <TextButton type="button" variant="contrast" size="sm" onClick={() => onStop(m)} aria-label={`Stop ${who} to free chip ${c}`} data-testid={`chip-held-stop-${c}`}>
              Stop
            </TextButton>
          </span>
        )
      })}
    </div>
  )
}

/** Where a newcomer lands: the three commands the terminal's first screen suggests (onboard, D40), from the same data,
 *  while nothing they served runs. */
function TryThis() {
  const first = useFirstScreen(useApiHas('/api/robotics/first') === true)
  const f = first.data
  if (!f?.newcomer || !f.try.length) return null
  return (
    <section className="flex flex-col gap-vesper-3 rounded-vesper-2 border border-vesper-border-secondary p-vesper-5" aria-labelledby="models-try" data-testid="models-try">
      <Typography as="h2" id="models-try" variant="heading-xs">
        New here? Three things to try
      </Typography>
      <Typography variant="copy-sm" className="text-vesper-text-secondary">
        The same commands <code className="font-vesper-mono">tt robotics</code> suggests in a terminal, in the order you would run them.
      </Typography>
      <ol className="grid gap-vesper-4 md:grid-cols-3">
        {f.try.map((t, i) => (
          <li key={t.command} className="flex flex-col gap-vesper-2" data-testid={`models-try-${i}`}>
            <Typography as="span" variant="copy-sm">
              {i + 1}. <span className="inline-block first-letter:uppercase">{t.why}</span>
            </Typography>
            <CommandBlock command={t.command} label={t.why} />
          </li>
        ))}
      </ol>
    </section>
  )
}

/** A policy server tt did not start (the CPU reference server, one on another machine) has no row in Running:
 *  its page is opened by its URL, as `tt robotics spec URL` reads it. */
function PolicyByUrl() {
  const navigate = useNavigate()
  const [url, setUrl] = useState('')
  const ok = /^https?:\/\/\S+$/.test(url.trim())
  return (
    <form
      className="flex flex-wrap items-end gap-vesper-3"
      onSubmit={(e) => {
        e.preventDefault()
        if (ok) navigate(`/models/${encodeURIComponent(url.trim().replace(/\/+$/, ''))}`)
      }}
      data-testid="policy-by-url"
    >
      <label className="flex w-full max-w-md flex-col gap-vesper-2">
        <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
          A policy server tt did not start
        </Typography>
        <TextInput size="sm" value={url} onChange={(e) => setUrl(e.currentTarget.value)} placeholder="http://127.0.0.1:21053" spellCheck={false} className="font-vesper-mono" data-testid="policy-url" />
      </label>
      <Button type="submit" size="sm" variant="subtle" disabled={!ok} data-testid="policy-url-open">
        Open
      </Button>
    </form>
  )
}

// -------------------------------------------------------------------------------------------- stacks
const STACK_STATE = {
  up: { state: 'ready', label: 'Up' },
  partial: { state: 'progress', label: 'Partly up' },
  down: { state: 'cancelled', label: 'Not running' },
} as const

function StackCard({ stack, onServe, onStop }: { stack: StackInfo; onServe: () => void; onStop: () => void }) {
  const s = STACK_STATE[stack.state]
  // `tt robotics stop --stack` stops only what the stack started (core slice 4); an older build does not say
  const says = stack.instances.every((i) => i.started_by_stack !== undefined)
  const started = stack.instances.some((i) => i.started_by_stack)
  const canStop = stack.state !== 'down' && (!says || started)
  return (
    <article
      className={cn(
        'flex flex-col gap-vesper-4 rounded-vesper-2 border bg-vesper-background-primary p-vesper-5',
        stack.state === 'up' ? 'border-vesper-border-accent-base' : stack.state === 'partial' ? 'border-vesper-border-warning-subtle' : 'border-vesper-border-secondary',
      )}
      aria-labelledby={`stack-${stack.name}`}
      data-testid={`stack-${stack.name}`}
      data-state={stack.state}
    >
      <div className="flex flex-wrap items-start justify-between gap-vesper-4">
        <div className="flex min-w-0 flex-col gap-vesper-1">
          <div className="flex flex-wrap items-center gap-vesper-3">
            <Typography as="h3" id={`stack-${stack.name}`} variant="heading-xs">
              {stack.name}
            </Typography>
            <StatusIndicator as="span" state={s.state} label={s.label} className={MONO_STATUS} />
          </div>
          <Typography variant="copy-xs-mono" className="text-vesper-text-secondary">
            {stack.path}
          </Typography>
        </div>
        <div className="flex gap-vesper-2">
          {stack.state !== 'up' && (
            <Button type="button" size="xs" variant="subtle" onClick={onServe} aria-label={`Serve the ${stack.name} stack`} data-testid={`stack-serve-${stack.name}`}>
              Serve
            </Button>
          )}
          {canStop && (
            <Button type="button" size="xs" variant="tertiary" onClick={onStop} aria-label={`Stop the ${stack.name} stack`} data-testid={`stack-stop-${stack.name}`}>
              Stop
            </Button>
          )}
        </div>
      </div>
      {stack.description && (
        <Typography variant="copy-sm" className="text-vesper-text-secondary">
          <WithCode text={stack.description} />
        </Typography>
      )}
      <ul className="flex flex-col divide-y divide-vesper-border-secondary" aria-label={`What ${stack.name} serves`}>
        {stack.instances.map((i) => {
          const note = instanceNote(i)
          return (
            <li key={i.name} className="flex flex-wrap items-baseline gap-x-vesper-3 gap-y-vesper-1 py-vesper-2" data-testid={`stack-${stack.name}-${i.name}`} data-state={i.state}>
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
      {stack.state !== 'down' && says && !started && (
        <Typography variant="copy-xs" className="text-vesper-text-secondary" data-testid={`stack-nothing-to-stop-${stack.name}`}>
          This stack started none of what runs here, so stopping it would stop nothing. Stop a model from Running above.
        </Typography>
      )}
    </article>
  )
}

// ---------------------------------------------------------------------------------------------- page
/**
 * Models (`/`, the product's home): what runs on this box (`tt robotics status`), what can run
 * (`tt robotics list`), and the shipped stacks. Serve, Stop and Logs open dialogs that show the exact
 * command, stream its job and end in a ready state or a failure card (v3 D11).
 */
export default function ModelsPage() {
  const [role, setRole] = useState<RoleFilter>('all')
  const [cachedOnly, setCachedOnly] = useState(false)
  const [allHardware, setAllHardware] = useState(false)
  const status = useRunning()
  const catalog = useCatalog({ cached: cachedOnly, all: allHardware })
  const refreshCatalog = useRefreshCatalog({ cached: cachedOnly, all: allHardware })
  const stacks = useStacks()
  const [serveTarget, setServeTarget] = useState<ServeTarget | null>(null)
  const [stopTarget, setStopTarget] = useState<StopTarget | null>(null)
  const [logsFor, setLogsFor] = useState<RunningModel | null>(null)

  const models = useMemo(() => status.data?.models ?? [], [status.data])
  const byId = useMemo(() => runningById(models), [models])
  const rows = (catalog.data?.models ?? []).filter((r) => role === 'all' || r.role === role)
  const starting = models.filter((m) => m.health === 'starting')
  const app = status.data?.app
  const statusMissing = notInThisBuild(status.error)

  return (
    <div data-testid="page-models" className="flex min-h-full flex-col">
      <div className="mx-auto flex w-full max-w-tt-robotics-column-wide flex-col gap-vesper-12 px-vesper-6 pt-vesper-8 pb-vesper-16 lg:px-vesper-10">
        {status.isError && !status.data && !statusMissing && (
          <Admonition variant="danger" className="w-full" data-testid="models-offline">
            {status.error instanceof ApiError && status.error.status > 0 ? (
              // the API's own answer (502 status_unavailable: it could not read what runs) and its next step
              <>
                {status.error.message}
                {typeof status.error.detail.next_step === 'string' && (
                  <>
                    {' '}
                    Try <code className="font-vesper-mono">{status.error.detail.next_step}</code> in a terminal.
                  </>
                )}
              </>
            ) : (
              <>
                The box did not answer. Is the TT-Robotics app running? From a terminal, <code className="font-vesper-mono">tt robotics status</code> shows what runs.
              </>
            )}
          </Admonition>
        )}

        <TryThis />

        <Section
          id="models-running"
          testId="section-running"
          title="Running"
          intro="Every robotics model on this box: one row per model, each co-host member on its own, with where it runs and how to reach it."
          aside={status.data?.command && <CommandBlock command={status.data.command} label="Status command" className="w-full max-w-xs" />}
        >
          {starting.length > 0 && (
            <Admonition variant="warning" subtle size="sm" data-testid="models-starting">
              {starting.map((m) => `${m.name} on ${chipsLabel(m.chips)}`).join(', ')} {starting.length === 1 ? 'has' : 'have'} not answered yet. A model that stays at Starting is worth a look at its log.
            </Admonition>
          )}
          {status.isLoading && <Skeleton height={240} className="rounded-vesper-4" />}
          {statusMissing && (
            <NotInThisBuild command="tt robotics status" testId="running-missing">
              shows what runs, from a terminal on the box.
            </NotInThisBuild>
          )}
          {status.data && models.length === 0 && (
            <EmptyState title="Nothing runs yet" testId="running-empty" command={<CommandBlock command="tt robotics serve MODEL" label="Example command" note="Or press Serve on a model below." />}>
              Serve a policy from the list below, or a whole stack. It shows up here with its endpoint once it answers.
            </EmptyState>
          )}
          {models.length > 0 && <RunningTable models={models} onLogs={setLogsFor} onStop={(m) => setStopTarget({ kind: 'model', model: m, all: models })} />}
          {status.data?.free_chips?.length === 0 && <ChipsHeld models={models} onStop={(m) => setStopTarget({ kind: 'model', model: m, all: models })} />}
          {!!status.data?.free_chips?.length && models.length > 0 && (
            <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="free-chips">
              Free: {status.data.free_chips.map((c) => `chip ${c}`).join(', ')}. A model you serve goes there.
            </Typography>
          )}
          {app && (
            <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="app-line">
              Reference app:{' '}
              {app.running ? (
                <>
                  running at <span className="font-vesper-mono text-vesper-text-primary">{app.url}</span>
                  {app.version ? ` (${app.version})` : ''}.
                </>
              ) : (
                'not running.'
              )}{' '}
              It is an example of what the models can do, not the product.
            </Typography>
          )}
          <PolicyByUrl />
        </Section>

        <Section
          id="models-catalog"
          testId="section-catalog"
          title="Models"
          intro={
            <>
              Robot policies from tt&apos;s catalog and the perception models that work beside them. <strong className="font-medium text-vesper-text-primary">Verified</strong> bundles were
              checked by Tenstorrent; an unverified one asks you to confirm before it serves.
            </>
          }
        >
          <div className="flex flex-wrap items-center gap-vesper-4">
            <div className="flex flex-wrap items-center gap-vesper-2" role="group" aria-label="Show models by role">
              {ROLE_FILTERS.map((f) => (
                <Chip key={f.key} size="sm" selected={role === f.key} onChange={() => setRole(f.key)} data-testid={`catalog-role-${f.key}`}>
                  {f.label}
                </Chip>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-vesper-2" role="group" aria-label="Narrow or widen the list">
              <Chip size="sm" selected={cachedOnly} onChange={setCachedOnly} data-testid="catalog-cached">
                On disk only
              </Chip>
              <Chip size="sm" selected={allHardware} onChange={setAllHardware} data-testid="catalog-all">
                Other boards too
              </Chip>
            </div>
          </div>
          {catalog.isLoading && <Skeleton height={320} className="rounded-vesper-4" />}
          {catalog.isError && <CatalogError error={catalog.error} />}
          {catalog.data?.catalog.stale && (
            <Admonition
              variant="warning"
              subtle
              size="sm"
              data-testid="catalog-stale"
              cta={{ children: refreshCatalog.isPending ? 'Reading…' : 'Try again', disabled: refreshCatalog.isPending, onClick: () => refreshCatalog.mutate() }}
            >
              tt&apos;s catalog did not answer just now{catalog.data.catalog.error ? ` (${catalog.data.catalog.error})` : ''}. These rows were read{' '}
              {ageLabel(catalog.data.catalog.age_s) ?? 'earlier'} ago.
            </Admonition>
          )}
          {catalog.data && rows.length === 0 && <EmptyState title="No models match">Clear a filter to see more.</EmptyState>}
          {rows.length > 0 && (
            <div aria-busy={catalog.isPlaceholderData || undefined} data-testid="catalog-rows" className={cn('transition-opacity duration-vesper-default', catalog.isPlaceholderData && 'opacity-60')}>
              <CatalogTable rows={rows} running={byId} checking={status.isPending} onServe={(r) => setServeTarget({ kind: 'model', row: r })} />
            </div>
          )}
          {catalog.data && <CatalogFrom source={catalog.data.catalog} />}
        </Section>

        <Section
          id="models-stacks"
          testId="section-stacks"
          title="Stacks"
          intro="Several models from one tt-model deployment file. Serve starts what is not running; Stop stops only what the stack started. They ship in stacks/."
        >
          {stacks.isLoading && <Skeleton height={160} className="rounded-vesper-4" />}
          {notInThisBuild(stacks.error) && (
            <NotInThisBuild command="tt robotics serve --stack FILE" testId="stacks-missing">
              serves one from a terminal on the box.
            </NotInThisBuild>
          )}
          <div className="grid gap-vesper-4 lg:grid-cols-2">
            {(stacks.data?.stacks ?? []).map((s) => (
              <StackCard key={s.path} stack={s} onServe={() => setServeTarget({ kind: 'stack', stack: s })} onStop={() => setStopTarget({ kind: 'stack', stack: s })} />
            ))}
          </div>
        </Section>
      </div>

      <ServeDialog target={serveTarget} onClose={() => setServeTarget(null)} />
      <StopDialog target={stopTarget} onClose={() => setStopTarget(null)} />
      <LogsDialog model={logsFor} onClose={() => setLogsFor(null)} />
    </div>
  )
}
