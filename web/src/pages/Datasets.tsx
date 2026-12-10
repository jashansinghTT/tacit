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
import { data, FORMATS, type ConvertResult, type ValidationReport } from '@/lib/datasets'
import { notInThisBuild, useRunning } from '@/lib/robotics'
import { MONO_STATUS } from '@/components/step/status'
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

function Mono({ children, error }: { children: ReactNode; error?: boolean }) {
  return (
    <Typography as="span" variant="copy-sm-mono" className={error ? 'text-vesper-text-error' : undefined}>
      {children}
    </Typography>
  )
}

/** A validation: fits or not, what the dataset holds, each spec field and where the dataset has it, the wrong ones. */
export function ValidationView({ r }: { r: ValidationReport }) {
  return (
    <div className="flex flex-col gap-vesper-5" data-testid="validation" data-ok={r.ok}>
      <div className="flex flex-wrap items-center gap-vesper-3">
        <StatusIndicator as="span" state={r.ok ? 'ready' : 'error'} label={r.ok ? `Fits ${r.model}` : `Does not fit ${r.model}`} className={MONO_STATUS} />
        <ContractTag contract={r.contract} />
        <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
          {FORMATS.find((f) => f.value === r.format)?.label ?? r.format}: {r.episodes ?? '---'} episodes, {r.frames?.toLocaleString() ?? '---'} frames
          {r.fps ? ` at ${r.fps} fps` : ''}
        </Typography>
      </div>
      {r.errors.length > 0 && (
        <Table label="Fields that do not fit" testId="validation-errors" minWidth="min-w-[40rem]">
          <Head cols={['Field', 'Problem', 'Expected', 'Got']} />
          <tbody className="[&>tr:first-child>td]:pt-vesper-4">
            {r.errors.map((e) => (
              <tr key={`${e.field}-${e.problem}`} className={zebra} data-field={e.field}>
                <td className={cell}>
                  <Mono error>{e.field}</Mono>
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
                  <Typography as="span" variant="copy-xs-mono" className="block max-w-xs break-words whitespace-normal!">
                    {e.got ?? '---'}
                  </Typography>
                </td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
      <Table label="Each field the policy reads, and where the dataset has it" testId="validation-mapping" minWidth="min-w-[36rem]">
        <Head cols={['Policy field', 'In the dataset', 'Shape', { sr: 'Fits' }]} />
        <tbody className="[&>tr:first-child>td]:pt-vesper-4">
          {r.mapping.map((m, i) => (
            <tr key={`${m.spec ?? m.dataset}-${i}`} className={zebra} data-spec={m.spec ?? undefined} data-ok={m.ok} data-used={m.used !== false}>
              <td className={cell}>
                {m.spec ? (
                  <Mono>{m.spec}</Mono>
                ) : (
                  <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
                    not read by this policy
                  </Typography>
                )}
              </td>
              <td className={cell}>
                <Mono error={!m.dataset}>{m.dataset ?? 'missing'}</Mono>
              </td>
              <td className={cell}>
                <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
                  {m.note ?? '---'}
                </Typography>
              </td>
              <td className={cell}>
                {m.used === false ? (
                  <StatusIndicator as="span" state="cancelled" label="Not used" className={MONO_STATUS} />
                ) : (
                  <StatusIndicator as="span" state={m.ok ? 'ready' : 'error'} label={m.ok ? 'Fits' : 'Does not fit'} className={MONO_STATUS} />
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </Table>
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
      <Admonition variant="danger" size="sm" data-testid={`${what}-error`}>
        {job.problem.message}
      </Admonition>
    )
  }
  return null
}

function Validate({ path, setPath }: { path: string; setPath: (p: string) => void }) {
  const status = useRunning()
  const policies = useMemo(() => (status.data?.models ?? []).filter((m) => m.role === 'policy'), [status.data])
  const [model, setModel] = useState<string | null>(null)
  const [format, setFormat] = useState<string>('')
  const job = useActionJob<ValidationReport>()
  const chosen = model ?? policies.find((p) => p.health === 'ready' || p.health === 'busy')?.name ?? null
  return (
    <div className="flex flex-col gap-vesper-5">
      <PathField label="Dataset (a path on the box)" value={path} onChange={setPath} testId="validate-path" help="A LeRobot dataset directory or a ROS 2 bag directory." />
      <fieldset className="flex flex-col gap-vesper-2">
        <Typography as="legend" variant="label-sm" className="pb-vesper-2 text-vesper-text-secondary">
          Against the spec of
        </Typography>
        {notInThisBuild(status.error) ? (
          <NotInThisBuild command="tt robotics status" testId="validate-policies-missing">
            lists the policies that run.
          </NotInThisBuild>
        ) : policies.length === 0 ? (
          <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="validate-no-policy">
            No policy runs. Validation reads a served policy&apos;s spec: serve one on <Link to="/" className="underline">Models</Link> first.
          </Typography>
        ) : (
          <div className="flex flex-wrap gap-vesper-5">
            {policies.map((p) => (
              <label key={p.name} className="flex items-center gap-vesper-2">
                <input type="radio" name="validate-model" checked={chosen === p.name} onChange={() => setModel(p.name)} className="accent-vesper-teal-500" data-testid={`validate-model-${p.name}`} />
                <Typography as="span" variant="copy-sm">
                  {p.name}{' '}
                  <span className="text-vesper-text-secondary">
                    ({p.model}, {p.health})
                  </span>
                </Typography>
              </label>
            ))}
          </div>
        )}
      </fieldset>
      <fieldset className="flex flex-col gap-vesper-2">
        <Typography as="legend" variant="label-sm" className="pb-vesper-2 text-vesper-text-secondary">
          Format
        </Typography>
        <div className="flex flex-wrap gap-vesper-5">
          {[{ value: '', label: 'Find out' }, ...FORMATS].map((f) => (
            <label key={f.value || 'auto'} className="flex items-center gap-vesper-2">
              <input type="radio" name="validate-format" checked={format === f.value} onChange={() => setFormat(f.value)} className="accent-vesper-teal-500" />
              <Typography as="span" variant="copy-sm">
                {f.label}
              </Typography>
            </label>
          ))}
        </div>
      </fieldset>
      <div>
        <Button
          type="button"
          size="sm"
          disabled={!path.trim() || !chosen || job.running || job.starting}
          onClick={() => void job.start(() => data.validate({ path: path.trim(), model: chosen!, format: format || undefined }))}
          data-testid="validate-run"
        >
          Validate
        </Button>
      </div>
      <Problem job={job} command="tt robotics dataset validate PATH --model NAME" what="validate" />
      {job.jobId && <JobView jobId={job.jobId} title="Validate" onFinished={job.onFinished} />}
      {job.result && typeof job.result.ok === 'boolean' && Array.isArray(job.result.mapping) && <ValidationView r={job.result} />}
    </div>
  )
}

function Convert({ onValidate }: { onValidate: (path: string) => void }) {
  const [src, setSrc] = useState('')
  const [to, setTo] = useState<'lerobot' | 'rosbag2'>('lerobot')
  const [dst, setDst] = useState('')
  const job = useActionJob<ConvertResult>()
  return (
    <div className="flex flex-col gap-vesper-5">
      <div className="grid gap-vesper-4 md:grid-cols-2">
        <PathField label="Source (a path on the box)" value={src} onChange={setSrc} testId="convert-src" />
        <PathField label="Output" value={dst} onChange={setDst} testId="convert-dst" help="Empty: next to the source, named after the format." />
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
      <Problem job={job} command="tt robotics dataset convert SRC --to FORMAT" what="convert" />
      {job.jobId && <JobView jobId={job.jobId} title="Convert" onFinished={job.onFinished} />}
      {typeof job.result?.episodes === 'number' && (
        <div className="flex flex-wrap items-center gap-vesper-3" data-testid="convert-done">
          <Typography variant="copy-sm" className="text-vesper-text-secondary">
            Wrote {job.result.episodes} episodes ({job.result.frames.toLocaleString()} frames) to <span className="font-vesper-mono text-vesper-text-primary">{job.result.dst}</span>.
          </Typography>
          <TextButton type="button" variant="contrast" size="sm" onClick={() => onValidate(job.result!.dst)} data-testid="convert-validate">
            Validate it
          </TextButton>
        </div>
      )}
    </div>
  )
}

/**
 * Datasets (`/datasets`, `tt robotics dataset`): check that a recorded dataset fits a running policy before training
 * on it, field by field (cameras, state, actions, instruction), and convert a ROS 2 bag to LeRobot or back.
 */
export default function DatasetsPage() {
  const [path, setPath] = useState('')
  const [focus, setFocus] = useState(0)
  // "Validate it" after a conversion: the converted path goes into the form above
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
          intro="Checks a LeRobot dataset or a ROS 2 bag against the spec of a policy that runs here: each camera, state and action group the policy reads, where the dataset has it, and what does not fit."
        >
          <Validate path={path} setPath={setPath} />
        </Section>
        <Section id="datasets-convert" testId="section-convert" title="Convert" intro="Between the two formats robot data comes in: ROS 2 bags (MCAP) and LeRobot datasets.">
          <Convert
            onValidate={(p) => {
              setPath(p)
              setFocus((n) => n + 1)
            }}
          />
        </Section>
        <Typography variant="copy-xs" className="text-vesper-text-secondary" data-testid="finetune-note">
          Fine-tuning a GR00T-class policy on this box is not available: no VLA fine-tuning framework runs on Blackhole yet.
        </Typography>
      </div>
    </div>
  )
}
