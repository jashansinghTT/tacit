// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useRef, useState } from 'react'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { TextArea } from '@tenstorrent/vesper/text-area'
import { Typography } from '@tenstorrent/vesper/typography'
import { isCheckResult, robotics, useSpec, type CheckResult } from '@/lib/robotics'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { MONO_STATUS } from '@/components/step/status'
import { JobProblems } from './JobProblems'
import { JobView } from './JobView'
import { NotInThisBuild } from './NotInThisBuild'
import { ContractTag } from './SpecTab'
import { cell, Head, Table, zebra } from './table'
import { useActionJob } from './useActionJob'

const ms = (v: number | null | undefined) => (v == null ? '---' : `${v.toFixed(1)} ms`)

function Fact({ label, value, testId }: { label: string; value: string; testId?: string }) {
  return (
    <div className="flex flex-col gap-vesper-1" data-testid={testId}>
      <Typography as="dt" variant="label-xs" className="text-vesper-text-secondary">
        {label}
      </Typography>
      <Typography as="dd" variant="copy-sm-mono" className="tabular-nums">
        {value}
      </Typography>
    </div>
  )
}

/** What one check found: passed or not, the field that is wrong, the action shapes, the time split, the curl. */
export function CheckResultView({ r }: { r: CheckResult }) {
  return (
    <div className="flex flex-col gap-vesper-5" data-testid="check-result" data-ok={r.ok}>
      <div className="flex flex-wrap items-center gap-vesper-3">
        <StatusIndicator as="span" state={r.ok ? 'ready' : 'error'} label={r.ok ? 'Check passed' : 'Check failed'} className={MONO_STATUS} />
        <ContractTag contract={r.contract} />
        <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
          {r.request === 'observation' ? 'your observation' : r.contract === 'reduced' ? 'a request the adapter built (this server publishes no /demo)' : "the server's own /demo request"}
          {r.sent ? '' : ', not sent'}
        </Typography>
      </div>
      {r.errors.length > 0 && (
        <Table label="Wrong fields" testId="check-errors" minWidth="min-w-[36rem]">
          <Head cols={['Field', 'Problem', 'Expected', 'Got']} />
          <tbody className="[&>tr:first-child>td]:pt-vesper-4">
            {r.errors.map((e) => (
              <tr key={`${e.field}-${e.problem}`} className={zebra} data-field={e.field}>
                <td className={cell}>
                  <Typography as="span" variant="copy-sm-mono" className="text-vesper-text-error">
                    {e.field}
                  </Typography>
                </td>
                <td className={cell}>
                  <Typography as="span" variant="copy-sm">
                    {e.problem}
                  </Typography>
                </td>
                <td className={cell}>
                  <Typography as="span" variant="copy-sm-mono">
                    {e.expected ?? '---'}
                  </Typography>
                </td>
                <td className={cell}>
                  <Typography as="span" variant="copy-sm-mono">
                    {e.got ?? '---'}
                  </Typography>
                </td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
      {r.sent && (
        <dl className="grid grid-cols-2 gap-vesper-4 rounded-vesper-1 bg-vesper-tint-neutral-100 p-vesper-4 sm:grid-cols-4">
          <Fact label="Shape" value={r.shape_ok ? 'as /info says' : 'wrong'} />
          <Fact label="Values" value={r.finite ? 'all finite' : 'not finite'} />
          <Fact label={r.contract === 'reduced' ? 'Expected output' : 'Matches /demo'} value={r.matches_expected == null ? (r.contract === 'reduced' ? 'none published' : 'nothing to compare') : r.pcc != null ? `${r.matches_expected ? 'yes' : 'no'}, pcc ${r.pcc} (min ${r.pcc_min})` : r.matches_expected ? 'yes' : 'no'} testId="check-match" />
          <Fact label="Max abs error" value={r.max_abs_err != null ? String(r.max_abs_err) : '---'} />
          <Fact label="Client" value={ms(r.timing_ms?.client)} testId="check-client" />
          <Fact label="Server" value={ms(r.timing_ms?.server)} />
          <Fact label="Device" value={ms(r.timing_ms?.device)} testId="check-device" />
          <Fact label="Actions" value={Object.entries(r.actions).map(([k, v]) => `${k} [${v.join('×')}]`).join(', ') || '---'} testId="check-actions" />
        </dl>
      )}
      {r.curl && <CommandBlock command={r.curl} label="Curl command" note="Sends the same bytes to the server: paste it in a terminal on the box." testId="check-curl" />}
      {r.notes.map((n) => (
        <Typography key={n} variant="copy-xs" className="text-vesper-text-secondary">
          {n}
        </Typography>
      ))}
    </div>
  )
}

/**
 * Check (`tt robotics check NAME`): send the server's own /demo request and compare the answer, or check your
 * observation (pasted or uploaded) against /info before it is sent; a wrong field is named.
 */
export function CheckTab({ name }: { name: string }) {
  const job = useActionJob<CheckResult>()
  // a reduced contract (through an adapter, X-VLA) has no /demo: the adapter builds the request, nothing is compared
  const reduced = useSpec(name).data?.contract === 'reduced'
  const [text, setText] = useState('')
  const [parseError, setParseError] = useState<string | null>(null)
  const file = useRef<HTMLInputElement>(null)

  const runDemo = () => void job.start(() => robotics.check({ model: name }))
  const runObservation = () => {
    let observation: unknown
    try {
      observation = JSON.parse(text)
    } catch (e) {
      setParseError(`Not JSON: ${(e as Error).message}`)
      return
    }
    setParseError(null)
    void job.start(() => robotics.check({ model: name, observation }))
  }

  return (
    <div className="flex flex-col gap-vesper-8">
      <section className="flex flex-col gap-vesper-3" aria-labelledby="check-demo">
        <Typography as="h2" id="check-demo" variant="heading-xs">
          {reduced ? 'A request the adapter builds' : <>The server&apos;s demo request</>}
        </Typography>
        <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="check-demo-about">
          {reduced
            ? 'This server publishes no /demo: the adapter builds a request from the policy’s inputs, sends it, and checks the answer’s shape and values. There is no expected output to compare with.'
            : 'Sends the request the server publishes at /demo and compares the answer with the output it expects.'}
        </Typography>
        <div>
          <Button type="button" size="sm" disabled={job.running || job.starting} onClick={runDemo} data-testid="check-run-demo">
            Run the check
          </Button>
        </div>
      </section>

      <section className="flex flex-col gap-vesper-3" aria-labelledby="check-own">
        <Typography as="h2" id="check-own" variant="heading-xs">
          Your own observation
        </Typography>
        <Typography variant="copy-sm" className="text-vesper-text-secondary">
          A /predict body as JSON. It is checked against the policy&apos;s /info first: a missing camera, a wrong frame size or a wrong state width is
          named, and nothing is sent.
        </Typography>
        <TextArea
          aria-label="Observation as JSON"
          value={text}
          onChange={(e) => setText(e.currentTarget.value)}
          height={160}
          resizeable
          className="font-vesper-mono"
          placeholder='{"images": {...}, "state": {...}, "instruction": "..."}'
          data-testid="check-observation"
        />
        {parseError && (
          <Typography variant="copy-xs" className="text-vesper-text-error" role="alert" data-testid="check-parse-error">
            {parseError}
          </Typography>
        )}
        <div className="flex flex-wrap items-center gap-vesper-3">
          <Button type="button" size="sm" variant="subtle" disabled={!text.trim() || job.running || job.starting} onClick={runObservation} data-testid="check-run-observation">
            Check this observation
          </Button>
          <Button type="button" size="sm" variant="tertiary" onClick={() => file.current?.click()}>
            Upload a JSON file
          </Button>
          <input
            ref={file}
            type="file"
            accept="application/json,.json"
            className="hidden"
            aria-label="Observation file"
            data-testid="check-file"
            onChange={(e) => {
              const f = e.currentTarget.files?.[0]
              if (f) void f.text().then(setText)
              e.currentTarget.value = ''
            }}
          />
        </div>
      </section>

      {job.problem?.kind === 'missing' && (
        <NotInThisBuild command={job.problem.command ?? `tt robotics check ${name}`} testId="check-missing">
          runs it from a terminal on the box.
        </NotInThisBuild>
      )}
      {job.problem?.kind === 'error' && (
        <Admonition variant="danger" size="sm" data-testid="check-error">
          {job.problem.message}
        </Admonition>
      )}
      {job.jobId && <JobView jobId={job.jobId} title={`Check ${name}`} onFinished={job.onFinished} />}
      <JobProblems job={job.finished} testId="check-problems" />
      {isCheckResult(job.result) && <CheckResultView r={job.result} />}
    </div>
  )
}
