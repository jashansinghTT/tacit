// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import { data, FORMATS, isConvertResult, isValidationReport, useFinetune, type ConvertResult, type Dataset, type ValidationReport } from '@/lib/datasets'
import type { JobV2 } from '@/lib/api/types'
import { notInThisBuild, useRunning } from '@/lib/robotics'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { MONO_STATUS } from '@/components/step/status'
import { JobProblems } from '@/components/robotics/JobProblems'
import { JobView } from '@/components/robotics/JobView'
import { NotInThisBuild } from '@/components/robotics/NotInThisBuild'
import { ContractTag } from '@/components/robotics/SpecTab'
import { cell, Head, Table, zebra } from '@/components/robotics/table'
import { useActionJob } from '@/components/robotics/useActionJob'

function Section({ id, title, intro, children, testId }: { id: string; title: string; intro?: ReactNode; children: ReactNode; testId: string }) {
  return (
    <section className="flex flex-col gap-vesper-4" aria-labelledby={id} data-testid={testId}>
      <div className="flex max-w-3xl flex-col gap-vesper-1">
        <Typography as="h2" id={id} variant="heading-xs">
          {title}
        </Typography>
        {intro && (
          <Typography variant="copy-sm" className="text-vesper-text-secondary">
            {intro}
          </Typography>
        )}
      </div>
      {children}
    </section>
  )
}

function PathField({ label, value, onChange, testId, help }: { label: string; value: string; onChange: (v: string) => void; testId: string; help?: string }) {
  return (
    <label className="flex flex-col gap-vesper-2">
      <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
        {label}
      </Typography>
      <TextInput size="sm" value={value} onChange={(e) => onChange(e.currentTarget.value)} spellCheck={false} className="font-vesper-mono" data-testid={testId} />
      {help && (
        <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
          {help}
        </Typography>
      )}
    </label>
  )
}

// field names stay in the text colour: red mono on the tables' zebra rows fails AA contrast in dark
function Mono({ children }: { children: ReactNode }) {
  return (
    <Typography as="span" variant="copy-sm-mono">
      {children}
    </Typography>
  )
}

/** What a dataset holds, as `dataset validate|convert` read it: its summary line and its streams by kind. */
function DatasetFacts({ d, testId }: { d: Dataset; testId: string }) {
  const kinds: [string, Dataset['cameras']][] = [
    ['Cameras', d.cameras],
    ['State', d.state],
    ['Actions', d.actions],
  ]
  return (
    <div className="flex flex-col gap-vesper-2 rounded-vesper-1 bg-vesper-tint-neutral-100 p-vesper-4" data-testid={testId}>
      <Typography variant="copy-sm">
        <span className="font-vesper-mono">{d.path}</span>
        <span className="text-vesper-text-secondary">
          {' '}
          · {d.summary} · told apart by {d.layout}
        </span>
      </Typography>
      <dl className="grid gap-x-vesper-6 gap-y-vesper-1 sm:grid-cols-[auto_1fr]">
        {kinds.map(([label, xs]) => (
          <div key={label} className="contents">
            <Typography as="dt" variant="label-xs" className="text-vesper-text-secondary">
              {label}
            </Typography>
            <Typography as="dd" variant="copy-xs-mono" className="break-words">
              {xs.length ? xs.map((s) => (s.kind === 'camera' ? `${s.key} (${s.width}x${s.height})` : `${s.key} (${s.width})`)).join(', ') : 'none'}
            </Typography>
          </div>
        ))}
        <Typography as="dt" variant="label-xs" className="text-vesper-text-secondary">
          Tasks
        </Typography>
        <Typography as="dd" variant="copy-xs" className="break-words">
          {d.tasks.count ? `${d.tasks.count}: ${d.tasks.examples.map((t) => `“${t}”`).join(', ')}` : 'none'}
        </Typography>
      </dl>
    </div>
  )
}

/** A validation: fits or not, what the dataset holds, each field the policy reads and the stream paired with it, what
 *  does not fit and what to try (the failed command's card actions, e.g. a --map for a field named differently). */
export function ValidationView({ r, tries = [] }: { r: ValidationReport; tries?: string[] }) {
  return (
    <div className="flex flex-col gap-vesper-5" data-testid="validation" data-ok={r.ok}>
      <div className="flex flex-wrap items-center gap-vesper-3">
        <StatusIndicator as="span" state={r.ok ? 'ready' : 'error'} label={r.ok ? `Fits ${r.policy.name}` : `Does not fit ${r.policy.name}`} className={MONO_STATUS} />
        <ContractTag contract={r.policy.contract} />
        <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
          {r.policy.takes}
        </Typography>
      </div>
      <DatasetFacts d={r.dataset} testId="validation-dataset" />
      {r.errors.length > 0 && (
        <Table label="What does not fit" testId="validation-errors" minWidth="min-w-[44rem]">
          <Head cols={['Field', 'Problem', 'Expected', 'In the dataset']} />
          <tbody className="[&>tr:first-child>td]:pt-vesper-4">
            {r.errors.map((e) => (
              <tr key={`${e.field}-${e.problem}`} className={zebra} data-field={e.field}>
                <td className={cell}>
                  <Mono>{e.field}</Mono>
                </td>
                <td className={cell}>
                  <Typography as="span" variant="copy-sm">
                    {e.problem}
                  </Typography>
                </td>
                <td className={`${cell} whitespace-normal`}>
                  <Typography as="span" variant="copy-xs" className="block max-w-xs whitespace-normal!">
                    {e.expected ?? '---'}
                  </Typography>
                </td>
                <td className={`${cell} whitespace-normal`}>
                  <Typography as="span" variant="copy-xs-mono" className="block max-w-sm break-words whitespace-normal!">
                    {e.got ?? '---'}
                  </Typography>
                </td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
      <Table label="Each field the policy reads, and the dataset's stream for it" testId="validation-fields" minWidth="min-w-[44rem]">
        <Head cols={['Policy field', 'In the dataset', 'Expected', 'Paired', { sr: 'Fits' }]} />
        <tbody className="[&>tr:first-child>td]:pt-vesper-4">
          {r.fields.map((f) => (
            <tr key={f.field} className={zebra} data-field={f.field} data-ok={f.ok}>
              <td className={cell}>
                <Mono>{f.field}</Mono>
              </td>
              <td className={`${cell} whitespace-normal`}>
                <Typography as="span" variant="copy-xs-mono" className="block max-w-xs break-words whitespace-normal!">
                  {f.found}
                </Typography>
              </td>
              <td className={`${cell} whitespace-normal`}>
                <Typography as="span" variant="copy-xs" className="block max-w-xs whitespace-normal!">
                  {f.expected}
                </Typography>
              </td>
              <td className={cell}>
                <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
                  {f.paired === 'name' ? 'by name' : f.paired === 'only one' ? 'the only one' : f.paired === '--map' ? 'by --map' : '---'}
                </Typography>
              </td>
              <td className={cell}>
                <StatusIndicator as="span" state={f.ok ? 'ready' : 'error'} label={f.ok ? 'Fits' : 'Does not fit'} className={MONO_STATUS} />
              </td>
            </tr>
          ))}
        </tbody>
      </Table>
      {(r.suggest?.length ?? 0) > 0 && (
        <Typography variant="copy-xs" className="text-vesper-text-secondary" data-testid="validation-suggest">
          Pairs by the closest unused names: <span className="font-vesper-mono text-vesper-text-primary">{r.suggest!.map((s) => `--map ${s}`).join(' ')}</span>
        </Typography>
      )}
      {tries.length > 0 && (
        <ul className="flex flex-col gap-vesper-1" data-testid="validation-tries">
          {tries.map((t) => (
            <Typography as="li" key={t} variant="copy-xs" className="break-words text-vesper-text-secondary">
              → {t}
            </Typography>
          ))}
        </ul>
      )}
      {r.unused.length > 0 && (
        <Typography variant="copy-xs" className="text-vesper-text-secondary" data-testid="validation-unused">
          Recorded but not read by this policy: <span className="font-vesper-mono">{r.unused.join(', ')}</span>
        </Typography>
      )}
      {r.notes.map((n) => (
        <Typography key={n} variant="copy-xs" className="text-vesper-text-secondary">
          {n}
        </Typography>
      ))}
    </div>
  )
}

function Problem({ job, command, what }: { job: ReturnType<typeof useActionJob>; command: string; what: string }) {
  if (job.problem?.kind === 'missing') {
    return (
      <NotInThisBuild command={job.problem.command ?? command} testId={`${what}-missing`}>
        does it from a terminal on the box.
      </NotInThisBuild>
    )
  }
  if (job.problem?.kind === 'error') {
    return (
      <div className="flex flex-col gap-vesper-3" data-testid={`${what}-error`}>
        <Admonition variant="danger" size="sm">
          {job.problem.message}
        </Admonition>
        {job.problem.next && (
          <Typography variant="copy-xs" className="text-vesper-text-secondary">
            {job.problem.next}
          </Typography>
        )}
      </div>
    )
  }
  return null
}

/** The failed command's card actions, as lines to try (data's: "A field named differently …: … --map FIELD=KEY"). */
function tries(job: JobV2 | null): string[] {
  const e = job?.status === 'failed' && job.error && typeof job.error === 'object' ? job.error : null
  // the card's own Retry and log actions are the job view's; what is left is data's advice
  return (e?.actions ?? [])
    .filter((a) => typeof a === 'string' || (a.kind !== 'retry' && a.kind !== 'log'))
    .map((a) => (typeof a === 'string' ? a : a.command && !a.label.includes(a.command) ? `${a.label}: ${a.command}` : a.label))
}

function Validate({ path, setPath }: { path: string; setPath: (p: string) => void }) {
  const status = useRunning()
  const policies = useMemo(() => (status.data?.models ?? []).filter((m) => m.role === 'policy'), [status.data])
  const [model, setModel] = useState<string | null>(null)
  // a policy's spec on disk instead (a recording, an /info JSON or `spec --json` output): no served model needed
  const [onDisk, setOnDisk] = useState(false)
  const [spec, setSpec] = useState('')
  const job = useActionJob<ValidationReport>()
  const report = isValidationReport(job.result) ? job.result : null
  const served = model ?? policies.find((p) => p.health === 'ready' || p.health === 'busy')?.name ?? null
  // until status answers nothing is said about what runs; then, with no served policy, the spec on disk is the choice
  const useDisk = onDisk || (!served && !status.isPending)
  const ready = useDisk ? Boolean(spec.trim()) : Boolean(served)
  return (
    <div className="flex flex-col gap-vesper-5">
      <PathField label="Dataset (a path on the box)" value={path} onChange={setPath} testId="validate-path" help="A LeRobot dataset directory or a ROS 2 bag (MCAP), absolute or from ~. The format is found from what is there." />
      <fieldset className="flex flex-col gap-vesper-2">
        <Typography as="legend" variant="label-sm" className="pb-vesper-2 text-vesper-text-secondary">
          Against the spec of
        </Typography>
        {notInThisBuild(status.error) ? (
          <NotInThisBuild command="tt robotics status" testId="validate-policies-missing">
            lists the policies that run.
          </NotInThisBuild>
        ) : status.data && policies.length === 0 ? (
          <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="validate-no-policy">
            No policy runs: serve one on <Link to="/" className="underline">Models</Link>, or check against a spec on disk.
          </Typography>
        ) : null}
        <div className="flex flex-wrap gap-vesper-5">
          {policies.map((p) => (
            <label key={p.name} className="flex items-center gap-vesper-2">
              <input
                type="radio"
                name="validate-model"
                checked={!useDisk && served === p.name}
                onChange={() => {
                  setModel(p.name)
                  setOnDisk(false)
                }}
                className="accent-vesper-teal-500"
                data-testid={`validate-model-${p.name}`}
              />
              <Typography as="span" variant="copy-sm">
                {p.name}{' '}
                <span className="text-vesper-text-secondary">
                  ({p.model}, {p.health})
                </span>
              </Typography>
            </label>
          ))}
          <label className="flex items-center gap-vesper-2">
            <input type="radio" name="validate-model" checked={useDisk} onChange={() => setOnDisk(true)} className="accent-vesper-teal-500" data-testid="validate-on-disk" />
            <Typography as="span" variant="copy-sm">
              A spec on disk
            </Typography>
          </label>
        </div>
        {useDisk && (
          <PathField
            label="Spec (a path on the box)"
            value={spec}
            onChange={setSpec}
            testId="validate-spec"
            help="A policy's recording (tt robotics check URL --record DIR), its /info as JSON, or tt robotics spec --json output."
          />
        )}
      </fieldset>
      <div>
        <Button
          type="button"
          size="sm"
          disabled={!path.trim() || !ready || job.running || job.starting}
          onClick={() => void job.start(() => data.validate(useDisk ? { path: path.trim(), spec: spec.trim() } : { path: path.trim(), model: served! }))}
          data-testid="validate-run"
        >
          Validate
        </Button>
      </div>
      <Problem job={job} command="tt robotics dataset validate PATH --model NAME" what="validate" />
      {job.jobId && <JobView jobId={job.jobId} title="Validate" onFinished={job.onFinished} verdict={report && !report.ok ? { state: 'error', label: `Does not fit ${report.policy.name}` } : null} />}
      {/* a dataset that does not fit exits 1: with its report kept (core 23e769f) that is the answer, shown below; a build
          without it keeps only the card, whose detail names each field */}
      {!report && <JobProblems job={job.finished} testId="validate-problems" />}
      {report && <ValidationView r={report} tries={tries(job.finished)} />}
    </div>
  )
}

function ConvertDone({ r, onValidate }: { r: ConvertResult; onValidate: (path: string) => void }) {
  const names = Object.entries(r.names)
  return (
    <div className="flex flex-col gap-vesper-4" data-testid="convert-done">
      <Typography variant="copy-sm" className="text-vesper-text-secondary">
        Wrote {r.episodes} episode{r.episodes === 1 ? '' : 's'} ({r.frames.toLocaleString('en-US')} frames{r.dropped ? `, ${r.dropped} dropped` : ''}) to <span className="font-vesper-mono text-vesper-text-primary">{r.dst.path}</span>: {r.dst.summary}.
      </Typography>
      {names.length > 0 && (
        <Table label="Each stream and its name in the copy" testId="convert-names" minWidth="min-w-[36rem]">
          <Head cols={['In the source', 'In the copy']} />
          <tbody className="[&>tr:first-child>td]:pt-vesper-4">
            {names.map(([from, to]) => (
              <tr key={from} className={zebra}>
                <td className={cell}>
                  <Mono>{from}</Mono>
                </td>
                <td className={cell}>
                  <Mono>{to}</Mono>
                </td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
      {r.problems.map((p) => (
        <Typography key={p} variant="copy-xs" className="text-vesper-text-warning">
          {p}
        </Typography>
      ))}
      <div className="flex flex-wrap items-center gap-vesper-3">
        <TextButton type="button" variant="contrast" size="sm" onClick={() => onValidate(r.dst.path)} data-testid="convert-validate">
          Validate the copy
        </TextButton>
        {r.next && <CommandBlock command={r.next} label="Next command" className="min-w-0 flex-1" testId="convert-next" />}
      </div>
    </div>
  )
}

function Convert({ onValidate }: { onValidate: (path: string) => void }) {
  const [src, setSrc] = useState('')
  const [to, setTo] = useState<(typeof FORMATS)[number]['value']>('lerobot')
  const [dst, setDst] = useState('')
  const job = useActionJob<ConvertResult>()
  return (
    <div className="flex flex-col gap-vesper-5">
      <div className="grid gap-vesper-4 md:grid-cols-2">
        <PathField label="Source (a path on the box)" value={src} onChange={setSrc} testId="convert-src" />
        <PathField label="Output" value={dst} onChange={setDst} testId="convert-dst" help="Empty: next to the source, named after it and the format. It must not exist." />
      </div>
      <fieldset className="flex flex-col gap-vesper-2">
        <Typography as="legend" variant="label-sm" className="pb-vesper-2 text-vesper-text-secondary">
          To
        </Typography>
        <div className="flex flex-wrap gap-vesper-5">
          {FORMATS.map((f) => (
            <label key={f.value} className="flex items-center gap-vesper-2">
              <input type="radio" name="convert-to" checked={to === f.value} onChange={() => setTo(f.value)} className="accent-vesper-teal-500" data-testid={`convert-to-${f.value}`} />
              <Typography as="span" variant="copy-sm">
                {f.label}
              </Typography>
            </label>
          ))}
        </div>
      </fieldset>
      <div>
        <Button type="button" size="sm" variant="subtle" disabled={!src.trim() || job.running || job.starting} onClick={() => void job.start(() => data.convert({ src: src.trim(), to, dst: dst.trim() || undefined }))} data-testid="convert-run">
          Convert
        </Button>
      </div>
      <Problem job={job} command="tt robotics dataset convert SRC DST --to FORMAT" what="convert" />
      {job.jobId && <JobView jobId={job.jobId} title="Convert" onFinished={job.onFinished} />}
      <JobProblems job={job.finished} testId="convert-problems" />
      {isConvertResult(job.result) && <ConvertDone r={job.result} onValidate={onValidate} />}
    </div>
  )
}

/** Fine-tuning (`tt robotics finetune --list`): not available here, why, and what a job would need, per family. */
function Finetune() {
  const ft = useFinetune()
  if (notInThisBuild(ft.error))
    return (
      <NotInThisBuild command="tt robotics finetune --list" testId="finetune-missing">
        says, per model family, whether it can be fine-tuned here and what a job would need.
      </NotInThisBuild>
    )
  if (!ft.data) return null
  return (
    <div className="flex flex-col gap-vesper-4" data-testid="finetune">
      <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="finetune-why-not">
        {ft.data.families.some((f) => f.available) ? 'Some families can be fine-tuned here.' : `Not available on this box. ${ft.data.why_not}`}
      </Typography>
      <ul className="flex flex-col gap-vesper-3">
        {ft.data.families.map((f) => (
          <li key={f.name} className="flex flex-col gap-vesper-1" data-testid={`finetune-${f.name}`}>
            <Typography variant="label-sm">
              {f.name} <span className="text-vesper-text-secondary">· {f.available ? 'available' : 'not available'}</span>
            </Typography>
            <Typography variant="copy-xs" className="text-vesper-text-secondary">
              What a job needs: {f.needs}
            </Typography>
            <Typography variant="copy-xs" className="text-vesper-text-secondary">
              Meanwhile: {f.meanwhile}
            </Typography>
          </li>
        ))}
      </ul>
      <CommandBlock command={ft.data.command} label="Fine-tuning command" className="max-w-md" />
    </div>
  )
}

/**
 * Datasets (`/datasets`, `tt robotics dataset`): check that a recorded dataset fits a running policy before training
 * on it, field by field (cameras, state, actions, instruction), convert between ROS 2 bags and LeRobot, and whether
 * fine-tuning is available here (the data card's commands).
 */
export default function DatasetsPage() {
  const [path, setPath] = useState('')
  const [focus, setFocus] = useState(0)
  // "Validate the copy" after a conversion: the converted path goes into the form above
  useEffect(() => {
    if (focus) document.getElementById('datasets-validate')?.scrollIntoView({ behavior: 'smooth' })
  }, [focus])
  return (
    <div data-testid="page-datasets" className="flex min-h-full flex-col">
      <div className="mx-auto flex w-full max-w-tt-robotics-column flex-col gap-vesper-12 px-vesper-6 pt-vesper-8 pb-vesper-16">
        <Section
          id="datasets-validate"
          testId="section-validate"
          title="Does a dataset fit a policy?"
          intro="Checks a LeRobot dataset or a ROS 2 bag against the spec of a policy that runs here: each camera, state and action group the policy reads, the dataset's stream for it, and what does not fit."
        >
          <Validate path={path} setPath={setPath} />
        </Section>
        <Section id="datasets-convert" testId="section-convert" title="Convert" intro="Between the formats robot data comes in: ROS 2 bags (MCAP) and LeRobot datasets (v3.0, or v2.1 for older tools).">
          <Convert
            onValidate={(p) => {
              setPath(p)
              setFocus((n) => n + 1)
            }}
          />
        </Section>
        <Section id="datasets-finetune" testId="section-finetune" title="Fine-tuning">
          <Finetune />
        </Section>
      </div>
    </div>
  )
}
