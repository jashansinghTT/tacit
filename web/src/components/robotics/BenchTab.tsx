// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useState } from 'react'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { Switch } from '@tenstorrent/vesper/switch'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import { isBenchResult, robotics, type BenchBody, type BenchResult, type BenchRun } from '@/lib/robotics'
import { JobProblems } from './JobProblems'
import { JobView } from './JobView'
import { NotInThisBuild } from './NotInThisBuild'
import { ContractTag } from './SpecTab'
import { cell, Head, Table, zebra } from './table'
import { useActionJob } from './useActionJob'

const num = (v: number | null | undefined, digits = 1) => (v == null ? '---' : v.toFixed(digits))

/** One measurement: client, server and device latency (p50, p95, max, mean) and what it means for a robot loop. */
function RunCard({ title, run, horizon, testId, note }: { title: string; run: BenchRun; horizon: number; testId: string; note?: string }) {
  const c = run.control
  const rows: [string, BenchRun['latency_ms']['client'] | null][] = [
    ['Client (round trip)', run.latency_ms.client],
    ['Server', run.latency_ms.server],
    ['Device', run.latency_ms.device],
  ]
  return (
    <section className="flex flex-col gap-vesper-4 rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary p-vesper-5" aria-labelledby={`${testId}-title`} data-testid={testId}>
      <div className="flex flex-col gap-vesper-1">
        <Typography as="h3" id={`${testId}-title`} variant="heading-xs">
          {title}
        </Typography>
        <Typography variant="copy-xs" className="text-vesper-text-secondary">
          {run.n} requests{run.rate_hz != null ? ` at ${run.rate_hz} Hz` : ', one at a time'}, {num(run.achieved_hz)} per second achieved, {run.errors} error{run.errors === 1 ? '' : 's'}
          {note ? `. ${note}` : ''}
        </Typography>
      </div>
      <Table label={`${title}: latency in ms`} testId={`${testId}-latency`} minWidth="min-w-[26rem]" className="p-vesper-4">
        <Head cols={['ms', 'p50', 'p95', 'max', 'mean']} />
        <tbody className="[&>tr:first-child>td]:pt-vesper-3">
          {rows.map(([label, s]) => (
            <tr key={label} className={zebra} data-row={label.split(' ')[0].toLowerCase()}>
              <td className={cell}>
                <Typography as="span" variant="copy-sm">
                  {label}
                </Typography>
              </td>
              {(['p50', 'p95', 'max', 'mean'] as const).map((k) => (
                <td key={k} className={cell}>
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {s ? num(s[k]) : '---'}
                  </Typography>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </Table>
      <dl className="grid grid-cols-2 gap-vesper-4">
        <div className="flex flex-col gap-vesper-1" data-testid={`${testId}-supported`}>
          <Typography as="dt" variant="label-xs" className="text-vesper-text-secondary">
            Control rate it supports
          </Typography>
          <dd className="flex flex-col gap-vesper-1">
            <Typography as="span" variant="heading-sm" className="tabular-nums">
              {num(c.supported_control_hz)} Hz
            </Typography>
            <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
              asking for the next chunk while executing {c.execute} of {horizon} actions
            </Typography>
          </dd>
        </div>
        <div className="flex flex-col gap-vesper-1">
          <Typography as="dt" variant="label-xs" className="text-vesper-text-secondary">
            Fresh chunks
          </Typography>
          <dd className="flex flex-col gap-vesper-1">
            <Typography as="span" variant="heading-sm" className="tabular-nums">
              {num(c.requery_hz)} per s
            </Typography>
            <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
              one request at a time, p95 round trip {num(c.latency_ms)} ms
            </Typography>
          </dd>
        </div>
      </dl>
      {c.at_hz && (
        <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid={`${testId}-at-hz`}>
          At {c.at_hz.control_hz} Hz: a chunk lasts {c.at_hz.chunk_s} s; {c.at_hz.stale_actions} of its actions are already past when it arrives,{' '}
          {c.at_hz.fresh_actions} are fresh, so the loop {c.at_hz.keeps_up ? 'keeps up' : 'does not keep up'}. Waiting for each chunk instead, it averages{' '}
          {num(c.at_hz.blocking_hz, 2)} Hz.
        </Typography>
      )}
      <Typography variant="copy-xs" className="text-vesper-text-secondary">
        {c.explain}
      </Typography>
    </section>
  )
}

/** A bench result: quiet, and under load beside it when it was measured with `--load`. */
export function BenchResultView({ r }: { r: BenchResult }) {
  const l = r.loaded?.load
  return (
    <div className="flex flex-col gap-vesper-4" data-testid="bench-result">
      <div className="flex flex-wrap items-center gap-vesper-3">
        <ContractTag contract={r.contract} />
        <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
          {r.model} at {r.url}, {r.horizon} actions a chunk
        </Typography>
      </div>
      <div className={r.loaded ? 'grid gap-vesper-4 xl:grid-cols-2' : 'grid gap-vesper-4'}>
        <RunCard title="Quiet" run={r} horizon={r.horizon} testId="bench-quiet" />
        {r.loaded && (
          <RunCard
            title="Under load"
            run={r.loaded}
            horizon={r.horizon}
            testId="bench-loaded"
            note={l ? `Load: ${l.cpu_processes} busy CPU processes on ${l.cores} cores${l.perception ? `, ${num(l.perception.per_s)} perception requests a second` : ''}, load average ${num(l.loadavg_1m)}` : undefined}
          />
        )}
      </div>
      {r.notes.map((n) => (
        <Typography key={n} variant="copy-xs" className="text-vesper-text-secondary" data-testid="bench-note">
          {n}
        </Typography>
      ))}
    </div>
  )
}

function NumberField({ label, help, value, onChange, testId }: { label: string; help: string; value: string; onChange: (v: string) => void; testId: string }) {
  return (
    <label className="flex flex-col gap-vesper-2">
      <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
        {label}
      </Typography>
      <TextInput size="sm" type="number" min={1} value={value} onChange={(e) => onChange(e.currentTarget.value)} data-testid={testId} />
      <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
        {help}
      </Typography>
    </label>
  )
}

/**
 * Bench (`tt robotics bench NAME`): latency split into client, server and device time, the control rate a robot
 * loop can run at, and with the load switch the same measurement while perception and the CPU are busy.
 */
export function BenchTab({ name, fps }: { name: string; fps: number | null }) {
  const job = useActionJob<BenchResult>()
  const [n, setN] = useState('50')
  const [rate, setRate] = useState('')
  const [execute, setExecute] = useState('')
  const [controlHz, setControlHz] = useState('')
  const [load, setLoad] = useState(false)
  const value = (s: string) => (s.trim() && Number(s) > 0 ? Number(s) : undefined)
  const run = () => {
    const body: BenchBody = { model: name, n: value(n) ?? 50, rate_hz: value(rate), execute: value(execute), control_hz: value(controlHz), load }
    void job.start(() => robotics.bench(body))
  }
  return (
    <div className="flex flex-col gap-vesper-8">
      <section className="flex flex-col gap-vesper-4" aria-labelledby="bench-options">
        <Typography as="h2" id="bench-options" variant="heading-xs">
          Measure
        </Typography>
        <div className="grid gap-vesper-4 sm:grid-cols-2 lg:grid-cols-4">
          <NumberField label="Requests" help="How many to time." value={n} onChange={setN} testId="bench-n" />
          <NumberField label="Rate (Hz)" help="Empty: one at a time, as fast as it answers." value={rate} onChange={setRate} testId="bench-rate" />
          <NumberField label="Actions executed per chunk" help="Empty: the whole chunk." value={execute} onChange={setExecute} testId="bench-execute" />
          <NumberField label="Robot control rate (Hz)" help={fps ? `Empty: the policy's ${fps} Hz.` : 'Empty: not worked out.'} value={controlHz} onChange={setControlHz} testId="bench-control-hz" />
        </div>
        <Switch size="sm" label="Also measure under load (perception requests and a busy CPU)" checked={load} onChange={(e) => setLoad(e.currentTarget.checked)} data-testid="bench-load" />
        <div>
          <Button type="button" size="sm" disabled={job.running || job.starting} onClick={run} data-testid="bench-run">
            Run the bench
          </Button>
        </div>
      </section>
      {job.problem?.kind === 'missing' && (
        <NotInThisBuild command={job.problem.command ?? `tt robotics bench ${name}`} testId="bench-missing">
          runs it from a terminal on the box.
        </NotInThisBuild>
      )}
      {job.problem?.kind === 'error' && (
        <Admonition variant="danger" size="sm" data-testid="bench-error">
          {job.problem.message}
        </Admonition>
      )}
      {job.jobId && <JobView jobId={job.jobId} title={`Bench ${name}`} onFinished={job.onFinished} />}
      <JobProblems job={job.finished} testId="bench-problems" />
      {isBenchResult(job.result) && <BenchResultView r={job.result} />}
    </div>
  )
}
