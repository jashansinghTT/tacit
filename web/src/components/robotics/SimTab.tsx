// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useState } from 'react'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { Checkbox } from '@tenstorrent/vesper/checkbox'
import { Tag } from '@tenstorrent/vesper/tag'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import { mediaUrl } from '@/lib/api/client'
import { isSimResult, robotics, type SimResult, type SimRun } from '@/lib/robotics'
import { playable } from '@/lib/train'
import { CopyField } from '@/components/ui/CopyField'
import { JobProblems } from './JobProblems'
import { JobView } from './JobView'
import { NotInThisBuild } from './NotInThisBuild'
import { cell, Head, Table, zebra } from './table'
import { useActionJob } from './useActionJob'

/** A closed-loop run: its video, what ran where, its numbers, and never a success rate without a task check. */
const ms = (p: SimRun['latency_ms']['client']) => (p ? `${p.p50} / ${p.p95}` : '---')

/** Each episode of a served policy's loop: how far it ran, its queries, the holds, the round trip, the task check. */
function SimRuns({ runs }: { runs: SimRun[] }) {
  const checked = runs.some((r) => r.success != null)
  return (
    <Table label="Each episode" testId="sim-runs" minWidth="min-w-[40rem]">
      <Head cols={['Seed', 'Steps', 'Queries', 'Holds', 'Round trip p50 / p95 (ms)', ...(checked ? ['Tasks'] : [])]} />
      <tbody className="[&>tr:first-child>td]:pt-vesper-4">
        {runs.map((r) => (
          <tr key={r.seed} className={zebra} data-seed={r.seed} data-error={r.error ? 'true' : undefined}>
            <td className={cell}>
              <Typography as="span" variant="copy-sm-mono">
                {r.seed}
              </Typography>
            </td>
            <td className={cell}>
              <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                {r.steps} of {r.of}
              </Typography>
            </td>
            <td className={cell}>
              <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                {r.answered}
                {r.failed ? ` (${r.failed} failed)` : ''}
              </Typography>
            </td>
            <td className={cell}>
              <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                {r.holds}
              </Typography>
            </td>
            <td className={cell}>
              <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                {ms(r.latency_ms.client)}
              </Typography>
            </td>
            {checked && (
              <td className={cell}>
                <Typography as="span" variant="copy-sm">
                  {r.success ? 'done' : 'not done'}
                  {r.tasks ? ` (${r.tasks.done} of ${r.tasks.of})` : ''}
                </Typography>
              </td>
            )}
          </tr>
        ))}
      </tbody>
    </Table>
  )
}

export function SimResultView({ r }: { r: SimResult }) {
  // train's results give the path on the box (`video`) and a URL for the browser (`video_url`)
  const videoUrl = r.video_url ?? (playable(r.video) ? r.video : null)
  return (
    <div className="flex flex-col gap-vesper-4" data-testid="sim-result">
      <div className="flex flex-wrap items-center gap-vesper-3">
        {r.check ? (
          <Tag size="sm" variant="success-subtle" data-testid="sim-checked">
            Task check: {r.check.passed} of {r.check.of}
          </Tag>
        ) : (
          <Tag size="sm" variant="warning-subtle" data-testid="sim-smoke">
            Smoke test
          </Tag>
        )}
        <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
          {r.where}
        </Typography>
      </div>
      {r.notes?.length ? (
        <div className="flex flex-col gap-vesper-1" data-testid="sim-notes">
          {r.notes.map((n) => (
            <Typography key={n} variant="copy-sm" className="text-vesper-text-secondary">
              {n}
            </Typography>
          ))}
        </div>
      ) : (
        !r.check && (
          <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="sim-no-check">
            No task check is configured, so this shows the loop runs end to end without errors. It is not a task success rate.
          </Typography>
        )
      )}
      {r.check && (
        <Typography variant="copy-sm" className="text-vesper-text-secondary">
          Rule: {r.check.rule}
        </Typography>
      )}
      {videoUrl && (
        // a silent simulation render: there is nothing to caption
        <video src={mediaUrl(videoUrl)} controls muted playsInline loop className="w-full max-w-3xl rounded-vesper-2 bg-tt-robotics-media" aria-label={`Closed loop of ${r.model ?? r.task ?? 'the policy'} in the simulator`} data-testid="sim-video" />
      )}
      {r.video && !playable(r.video) && (
        // where the command wrote the video on the box (a browser cannot open a path; video_url is what it plays)
        <CopyField label="Video, on the box" value={r.video} testId="sim-video-path" />
      )}
      {r.runs && r.runs.length > 0 && <SimRuns runs={r.runs} />}
      <dl className="flex flex-wrap gap-x-vesper-8 gap-y-vesper-2">
        {Object.entries(r.metrics ?? {}).filter(([, v]) => typeof v === 'number').map(([k, v]) => (
          <div key={k} className="flex flex-col">
            <Typography as="dt" variant="label-xs" className="text-vesper-text-secondary">
              {k.replace(/_/g, ' ')}
            </Typography>
            <Typography as="dd" variant="copy-sm-mono" className="tabular-nums">
              {Number.isInteger(v) ? v : v.toFixed(2)}
            </Typography>
          </div>
        ))}
      </dl>
    </div>
  )
}

/** Sim (`tt robotics sim NAME`): the served policy in a MuJoCo closed loop, labelled a smoke test (v3 D10). */
export function SimTab({ name }: { name: string }) {
  const job = useActionJob<SimResult>()
  const [episodes, setEpisodes] = useState('3')
  const [seconds, setSeconds] = useState('')
  const [taskCheck, setTaskCheck] = useState(false)
  const run = () =>
    void job.start(() =>
      robotics.sim({ model: name, episodes: Math.max(1, Math.min(50, Number(episodes) || 3)), seconds: Number(seconds) > 0 ? Number(seconds) : undefined, task_check: taskCheck || undefined }),
    )
  return (
    <div className="flex flex-col gap-vesper-8">
      <section className="flex flex-col gap-vesper-4" aria-labelledby="sim-options">
        <Typography as="h2" id="sim-options" variant="heading-xs">
          Closed loop in MuJoCo
        </Typography>
        <Typography variant="copy-sm" className="max-w-2xl text-vesper-text-secondary">
          The simulator sends each observation to this policy and runs the actions it returns, for whole episodes, and records a video. Isaac Sim needs an
          NVIDIA GPU, which this box does not have.
        </Typography>
        <label className="flex w-48 flex-col gap-vesper-2">
          <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
            Episodes
          </Typography>
          <TextInput size="sm" type="number" min={1} max={50} value={episodes} onChange={(e) => setEpisodes(e.currentTarget.value)} data-testid="sim-episodes" />
        </label>
        <label className="flex w-48 flex-col gap-vesper-2">
          <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
            Seconds per episode
          </Typography>
          <TextInput size="sm" type="number" min={1} value={seconds} onChange={(e) => setSeconds(e.currentTarget.value)} data-testid="sim-seconds" />
          <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
            Empty: the scene&apos;s full length.
          </Typography>
        </label>
        <Checkbox
          size="sm"
          text="Check the tasks (every object in its target at the end); without it this is a smoke test"
          checked={taskCheck}
          onChange={(e) => setTaskCheck(e.currentTarget.checked)}
          data-testid="sim-task-check"
        />
        <div>
          <Button type="button" size="sm" disabled={job.running || job.starting} onClick={run} data-testid="sim-run">
            Run the loop
          </Button>
        </div>
      </section>
      {job.problem?.kind === 'missing' &&
        (job.problem.command ? (
          <NotInThisBuild command={job.problem.command} testId="sim-missing">
            runs it from a terminal on the box.
          </NotInThisBuild>
        ) : (
          // main's `sim` takes no model yet (it exits 2 on one): name only what runs today (v3 D26)
          <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="sim-missing">
            A closed loop with a served policy is not in this build yet. Today{' '}
            <code className="font-vesper-mono text-vesper-text-primary">tt robotics sim --checkpoint RUN</code> plays a checkpoint trained on the Train page.
          </Typography>
        ))}
      {job.problem?.kind === 'error' && (
        <Admonition variant="danger" size="sm" data-testid="sim-error">
          {job.problem.message}
        </Admonition>
      )}
      {job.jobId && <JobView jobId={job.jobId} title={`Sim ${name}`} onFinished={job.onFinished} />}
      <JobProblems job={job.finished} testId="sim-problems" />
      {isSimResult(job.result) && <SimResultView r={job.result} />}
    </div>
  )
}
