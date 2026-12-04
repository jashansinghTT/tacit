// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { lazy, Suspense, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Button } from '@tenstorrent/vesper/button'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { Tag } from '@tenstorrent/vesper/tag'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { ArrowRight, Download, Eye, EyeSlash } from '@tenstorrent/vesper/icons'
import { Typography } from '@tenstorrent/vesper/typography'
import type { DatasetManifest, DeployInfo, EvalInfo, ExportInfo, Rate, RobotAction, Skill, TaskCheck, TaskSummary, TrainRunInfo } from '@/lib/api/types'
import { usePointcloud } from '@/lib/api/queries'
import { cloudView } from '@/components/skill/twinView'
import { ApiError } from '@/lib/api/client'
import { v2 } from '@/lib/api/v2'
import { useCommandPreview } from '@/lib/jobs'
import { fmtClock } from '@/lib/format'
import { wilson } from '@/lib/stats'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { CopyField } from '@/components/ui/CopyField'
import { DiffBar, RateBar, rateText } from '@/components/charts/RateBar'
import { LossChart, SimValChart } from '@/components/charts/TrainCharts'
import { TrialGrid } from './TrialGrid'
import { MONO_STATUS } from '@/components/step/status'
import { CATEGORY, SPLIT } from './labels'

export function fmtBytes(b: number | null | undefined) {
  if (b == null) return '---'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  let v = b
  let i = 0
  while (v >= 1000 && i < units.length - 1) {
    v /= 1000
    i++
  }
  return `${v >= 100 || i === 0 ? v.toFixed(0) : v.toFixed(1)} ${units[i]}`
}

const num = (v: number | null | undefined, digits = 0) => (v == null ? '---' : v.toLocaleString('en-US', { maximumFractionDigits: digits }))

/** The robot part's split names as people say them. */

function Inset({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-vesper-1 bg-vesper-tint-neutral-100 p-vesper-4 ${className}`}>{children}</div>
}

/** Label-value facts in a grid (the inset of brief 7.3). */
function Facts({ items }: { items: [string, ReactNode][] }) {
  return (
    <Inset>
      <dl className="grid grid-cols-[repeat(auto-fill,minmax(10rem,1fr))] gap-x-vesper-6 gap-y-vesper-3">
        {items.map(([k, v]) => (
          <div key={k} className="flex flex-col gap-vesper-1">
            <Typography as="dt" variant="label-xs" className="text-vesper-text-tertiary">
              {k}
            </Typography>
            <Typography as="dd" variant="label-sm-mono" className="text-vesper-text-primary tabular-nums">
              {v}
            </Typography>
          </div>
        ))}
      </dl>
    </Inset>
  )
}

const th = 'border-b border-vesper-border-tertiary px-vesper-3 pb-vesper-2 text-left font-normal whitespace-nowrap'
const td = 'px-vesper-3 py-vesper-2 align-middle'

function Th({ children }: { children?: ReactNode }) {
  return (
    <th scope="col" className={th}>
      <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
        {children}
      </Typography>
    </th>
  )
}

// ------------------------------------------------------------------------------------ 01 skill
const CloudViewer = lazy(() => import('@/components/skill/TwinViewer').then((m) => ({ default: m.CloudViewer })))

/** VGGT's point cloud of the scene, behind a button (design brief 8.2): three.js loads only when shown. */
function Rebuild3D({ url }: { url: string }) {
  const [shown, setShown] = useState(false)
  const cloud = usePointcloud(shown ? url : null)
  return (
    <div className="flex flex-col gap-vesper-2">
      <TextButton type="button" size="sm" iconLeft={shown ? <EyeSlash /> : <Eye />} className="self-start" aria-expanded={shown} onClick={() => setShown((v) => !v)} data-testid="show-rebuild">
        {shown ? 'Hide 3D rebuild' : 'Show 3D rebuild'}
      </TextButton>
      {shown && (
        <Suspense fallback={<Skeleton height={320} />}>
          {cloud.isError ? (
            <Typography variant="copy-xs" className="text-vesper-text-error">
              The point cloud did not load: {(cloud.error as Error).message}
            </Typography>
          ) : (
            <CloudViewer data={cloud.data?.points} view={cloudView(cloud.data?.points)} className="aspect-[16/9] w-full overflow-hidden rounded-vesper-1" />
          )}
        </Suspense>
      )}
    </div>
  )
}

export function ProcessResult({ skill }: { skill: Skill }) {
  const v = skill.verification
  const d = v.details ?? {}
  return (
    <div className="flex flex-col gap-vesper-4" data-testid="result-skill">
      {skill.steps.length > 0 && (
        <ol className="flex flex-col divide-y divide-vesper-border-tertiary rounded-vesper-1 border border-vesper-border-tertiary">
          {skill.steps.map((st) => (
            <li key={st.id} className="flex items-baseline gap-vesper-3 px-vesper-3 py-vesper-2">
              <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary tabular-nums">
                {String(st.index).padStart(2, '0')}
              </Typography>
              <Typography as="span" variant="copy-sm" className="min-w-0 flex-1 text-vesper-text-primary">
                {st.title}
              </Typography>
              <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary tabular-nums">
                {fmtClock(st.t_start)}–{fmtClock(st.t_end)}
              </Typography>
            </li>
          ))}
        </ol>
      )}
      <Facts
        items={[
          ['3D check', v.status === 'verified' ? `verified ${v.score?.toFixed(2) ?? ''}` : v.status],
          ['Views', num(d.views)],
          ['Reprojection', d.reproj_px != null ? `${d.reproj_px.toFixed(1)} px` : d.reproj_rel != null ? `${(d.reproj_rel * 100).toFixed(1)}%` : '---'],
          ['Depth stability', d.depth_stability != null ? d.depth_stability.toFixed(3) : '---'],
          ['Camera drift', d.camera_drift != null ? d.camera_drift.toFixed(4) : '---'],
          ['Checked with', 'VGGT-1B on chip 0'],
        ]}
      />
      {v.pointcloud && <Rebuild3D url={v.pointcloud} />}
      {skill.models_used?.length > 0 && (
        <table className="w-full border-collapse" aria-label="Models that served this skill">
          <thead>
            <tr>
              <Th>Model</Th>
              <Th>Where</Th>
              <Th>Calls</Th>
              <Th>p50</Th>
            </tr>
          </thead>
          <tbody>
            {skill.models_used.map((m) => (
              <tr key={m.model}>
                <td className={td}>
                  <Typography as="span" variant="copy-sm">
                    {m.model}
                  </Typography>
                </td>
                <td className={td}>
                  <Typography as="span" variant="copy-sm-mono">
                    {m.chip == null ? 'CPU' : `chip ${m.chip}`}
                  </Typography>
                </td>
                <td className={td}>
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {num(m.calls)}
                  </Typography>
                </td>
                <td className={td}>
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {m.p50_ms == null ? '---' : `${m.p50_ms.toFixed(1)} ms`}
                  </Typography>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <TextButton as={Link} to={`/lessons/${skill.id}`} iconRight={<ArrowRight />} size="sm" className="self-start">
        Open the lesson
      </TextButton>
    </div>
  )
}

// ------------------------------------------------------------------------------------ 02 task
export function TaskResult({ check }: { check: TaskCheck | null | undefined }) {
  if (!check) return null
  const splits = Object.entries(check.splits)
  return (
    <div className="flex flex-col gap-vesper-3" data-testid="result-task">
      <Typography variant="copy-sm" className="text-vesper-text-secondary">
        The scripted expert on each split. {check.ok ? 'A policy can learn this task from it.' : (check.reason ?? 'It fails too often for a policy to learn from it.')}
      </Typography>
      <table className="w-full border-collapse" aria-label="Scripted expert by split">
        <thead>
          <tr>
            <Th>Split</Th>
            <Th>Success (95% interval)</Th>
            <Th />
          </tr>
        </thead>
        <tbody>
          {splits.map(([name, r]) => (
            <tr key={name}>
              <td className={td}>
                <Typography as="span" variant="copy-sm">
                  {SPLIT[name] ?? name}
                </Typography>
              </td>
              <td className={`${td} w-1/3`}>
                <RateBar rate={r} label={SPLIT[name] ?? name} />
              </td>
              <td className={td}>
                <Typography as="span" variant="copy-xs-mono" className="tabular-nums">
                  {rateText(r)}
                </Typography>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const SimPreview = lazy(() => import('./SimPreview'))

const metres = ([a, b]: [number, number]) => `${a.toFixed(2)} to ${b.toFixed(2)} m`

/**
 * What the task step turns into a simulated task: the skill's robot program, the scene in short, and
 * a preview of it in simulation (the Robot Lab's replay, design brief 8.2).
 */
export function TaskOverview({ skillId, program, summary }: { skillId: string; program: RobotAction[] | null | undefined; summary: TaskSummary | null | undefined }) {
  const [preview, setPreview] = useState(false)
  if (!program?.length && !summary) return null
  return (
    <div className="flex flex-col gap-vesper-3" data-testid="task-overview">
      {program && program.length > 0 && (
        <div className="flex flex-col gap-vesper-2">
          <Typography as="h4" variant="label-sm" className="text-vesper-text-primary">
            Robot program <span className="text-vesper-text-tertiary">(written from the capture)</span>
          </Typography>
          <ol className="flex flex-wrap gap-x-vesper-4 gap-y-vesper-1" data-testid="robot-program">
            {program.map((a, i) => (
              <li key={i} className="flex items-baseline gap-vesper-2">
                <Typography as="span" variant="copy-xs-mono" className="text-vesper-text-tertiary tabular-nums">
                  {String(i + 1).padStart(2, '0')}
                </Typography>
                <Typography as="span" variant="copy-sm">
                  {a.op === 'pick' ? `Pick ${a.object ?? ''}` : a.op === 'place' ? `Place in ${a.target ?? ''}` : [a.op, a.object, a.target].filter(Boolean).join(' ')}
                </Typography>
              </li>
            ))}
          </ol>
        </div>
      )}
      {summary && (
        <Facts
          items={[
            ['Parts', summary.objects.join(', ') || '---'],
            ['Into', summary.bins.join(', ') || '---'],
            ['Parts start', summary.spawn ? `x ${metres(summary.spawn.x)}, y ${metres(summary.spawn.y)}` : '---'],
            ['Time allowed', summary.horizon_s != null ? `${summary.horizon_s} s` : '---'],
          ]}
        />
      )}
      <TextButton type="button" size="sm" iconLeft={<Eye />} className="self-start" onClick={() => setPreview(true)} data-testid="task-preview">
        Preview the program in simulation
      </TextButton>
      {preview && (
        <Suspense fallback={null}>
          <SimPreview skillId={skillId} open={preview} onOpenChange={setPreview} />
        </Suspense>
      )}
    </div>
  )
}

// --------------------------------------------------------------------------------- 03 dataset
export function DatasetResult({ ds }: { ds: DatasetManifest | null | undefined }) {
  if (!ds || ds.status !== 'done') return null
  const el = ds.episode_length
  const lr = ds.validation?.lerobot
  return (
    <div className="flex flex-col gap-vesper-4" data-testid="result-dataset">
      <div className="flex flex-wrap items-center gap-vesper-2">
        {ds.formats.map((f) => (
          <Tag key={f} size="sm">
            <span className="font-vesper-mono normal-case">{f}</span>
          </Tag>
        ))}
        {ds.lerobot_validated ? (
          <Tag size="sm" variant="success-subtle">
            LeRobot {lr?.version ?? 'v3'} validated
          </Tag>
        ) : (
          <Tag size="sm" variant="warning-subtle">
            Not validated
          </Tag>
        )}
        {ds.observation && (
          <Tag size="sm">
            <span className="normal-case">observation: {ds.observation}</span>
          </Tag>
        )}
      </div>
      <Facts
        items={[
          ['Episodes kept', `${num(ds.kept)} of ${num(ds.episodes)}`],
          ['Frames', num(ds.frames)],
          ['Robot-hours', num(ds.robot_hours, 2)],
          ['Size', fmtBytes(ds.size_bytes)],
          ['Episode length (steps)', el ? `${el.min}–${el.max}, median ${el.median}` : '---'],
          ['Demonstrations', ds.source ?? '---'],
        ]}
      />
      <div className="flex flex-col gap-vesper-2">
        <Typography variant="label-xs" className="text-vesper-text-tertiary">
          Generator success (the scripted expert, every episode it tried)
        </Typography>
        <div className="flex items-center gap-vesper-4">
          <RateBar rate={ds.generator} label="Generator success" className="max-w-sm flex-1" />
          <Typography as="span" variant="copy-xs-mono" className="tabular-nums">
            {rateText(ds.generator)}
          </Typography>
        </div>
      </div>
      <CopyField label="Dataset path" value={ds.path} />
      <TextButton as="a" href={`/api/v2/robot/artifacts/${ds.id}/download`} iconLeft={<Download />} size="sm" className="self-start">
        Download the LeRobot dataset
      </TextButton>
    </div>
  )
}

// ----------------------------------------------------------------------------------- 04 train
export function TrainResult({ run, live }: { run: TrainRunInfo | null | undefined; live: boolean }) {
  const metrics = useQuery({
    queryKey: ['v2', 'metrics', run?.id],
    queryFn: () => v2.trainMetrics(run!.id),
    enabled: Boolean(run?.id),
    refetchInterval: live ? 3000 : false,
  })
  if (!run) return null
  const rows = metrics.data?.rows ?? []
  const b = run.best
  return (
    <div className="flex flex-col gap-vesper-6" data-testid="result-train">
      {b && (
        <Typography variant="copy-sm" className="text-vesper-text-secondary">
          Kept checkpoint: seed {b.seed} at step {b.step.toLocaleString()}
          {b.sim_val ? `, simulated validation ${rateText(b.sim_val)}` : ''}
          {b.val_loss != null ? `, validation loss ${b.val_loss.toFixed(4)}` : ''}.
        </Typography>
      )}
      {rows.length > 0 && <LossChart rows={rows} bestStep={b?.step} />}
      {rows.length > 0 && <SimValChart rows={rows} best={b} wilson={wilson} />}
      {run.seeds_summary && run.seeds_summary.length > 0 && (
        <table className="w-full border-collapse" aria-label="Each seed" data-testid="seeds-table">
          <thead>
            <tr>
              <Th>Seed</Th>
              <Th>Best step</Th>
              <Th>Simulated validation</Th>
              <Th>Best val loss</Th>
              <Th>Final loss</Th>
            </tr>
          </thead>
          <tbody>
            {run.seeds_summary.map((s) => (
              <tr key={s.seed}>
                {[
                  String(s.seed),
                  s.best_step != null ? s.best_step.toLocaleString() : '---',
                  s.best_sim_val ? `${s.best_sim_val.k}/${s.best_sim_val.n}` : '---',
                  s.best_val_loss != null ? s.best_val_loss.toFixed(4) : '---',
                  s.final_loss != null ? s.final_loss.toFixed(4) : '---',
                ].map((v, i) => (
                  <td key={i} className={td}>
                    <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                      {v}
                    </Typography>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <Facts
        items={[
          ['Policy', run.policy],
          ['Device', run.device === 'cpu' ? 'CPU' : run.device],
          ['Seeds', run.seeds.length ? `${run.seeds.length} (${run.seeds.join(', ')})` : '---'],
          ['Steps', num(Number(run.config?.steps ?? NaN) || null)],
          ['Episodes (train / val)', run.data ? `${num(run.data.train_episodes)} / ${num(run.data.val_episodes)}` : '---'],
          ['Train frames', run.data ? num(run.data.train_frames) : '---'],
        ]}
      />
      {b?.path && <CopyField label="Kept checkpoint" value={b.path} />}
    </div>
  )
}

// -------------------------------------------------------------------------------- 05 evaluate
/** A rate in two short lines for a table cell: "97/100 = 97%", then its interval. */
function RateLines({ rate }: { rate: Rate }) {
  return (
    <Typography as="span" variant="copy-xs-mono" className="flex flex-col tabular-nums" title={rateText(rate)}>
      <span>
        {rate.k}/{rate.n} = {Math.round(rate.rate * 100)}%
      </span>
      <span className="text-vesper-text-secondary">
        95% CI {(rate.ci[0] * 100).toFixed(1)}-{(rate.ci[1] * 100).toFixed(1)}
      </span>
    </Typography>
  )
}

/** "Robot-ready" means the lower bound of the test_id interval is at least 80% (DECISIONS 7). */
export function robotReady(ev: EvalInfo | null | undefined) {
  const t = ev?.splits.find((s) => s.name === 'test_id')
  return t ? t.ci[0] >= 0.8 : null
}

export function EvalResult({ ev, skillId }: { ev: EvalInfo | null | undefined; skillId?: string }) {
  if (!ev || ev.status !== 'done' || ev.splits.length === 0) return null
  const ready = robotReady(ev)
  const tid = ev.splits.find((s) => s.name === 'test_id')
  return (
    <div className="flex flex-col gap-vesper-5" data-testid="result-eval">
      <div className="flex flex-wrap items-center gap-vesper-3">
        {ready != null &&
          (ready ? (
            <Tag size="sm" variant="success-subtle" data-testid="robot-ready">
              Robot-ready
            </Tag>
          ) : (
            <Tag size="sm" variant="warning-subtle" data-testid="robot-ready">
              Not robot-ready yet
            </Tag>
          ))}
        {tid && (
          <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
            {ready
              ? `The lower end of the in-distribution interval is ${(tid.ci[0] * 100).toFixed(1)}%, at or above the 80% bar.`
              : `Robot-ready needs the lower end of the in-distribution interval at 80% or more; it is ${(tid.ci[0] * 100).toFixed(1)}%.`}
          </Typography>
        )}
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[48rem] border-collapse [&_td]:whitespace-nowrap [&_td_.vesper-typography]:whitespace-nowrap" aria-label="Evaluation by split" data-testid="eval-table">
          <thead>
            <tr>
              <Th>Split</Th>
              <Th>{ev.target === 'scripted' ? 'Scripted expert' : `Policy ${ev.target}`}</Th>
              <Th>{ev.baseline ? `Baseline (${ev.baseline})` : 'Baseline'}</Th>
              <Th>Difference (paired)</Th>
              <Th>McNemar p</Th>
            </tr>
          </thead>
          <tbody>
            {ev.splits.map((s) => (
              <tr key={s.name} data-testid={`eval-${s.name}`}>
                <td className={td}>
                  <Typography as="span" variant="copy-sm">
                    {SPLIT[s.name] ?? s.name}
                  </Typography>
                </td>
                <td className={`${td} min-w-56`}>
                  <div className="flex flex-col gap-vesper-1">
                    <RateBar rate={s} baseline={s.baseline} threshold={s.name === 'test_id' ? 0.8 : undefined} label={`${SPLIT[s.name] ?? s.name}, policy`} />
                    <RateLines rate={s} />
                  </div>
                </td>
                <td className={s.baseline ? `${td} !align-bottom` : td}>{s.baseline ? <RateLines rate={s.baseline} /> : '---'}</td>
                <td className={`${td} min-w-44`}>
                  {s.paired ? (
                    <div className="flex flex-col gap-vesper-1">
                      <DiffBar diff={s.paired.diff} ci={s.paired.ci} label={`${SPLIT[s.name] ?? s.name}, policy minus baseline`} />
                      <Typography as="span" variant="copy-xs-mono" className="flex flex-col tabular-nums">
                        <span>
                          {s.paired.diff >= 0 ? '+' : '−'}
                          {Math.abs(s.paired.diff * 100).toFixed(1)} pts
                        </span>
                        <span className="text-vesper-text-secondary">
                          {(s.paired.ci[0] * 100).toFixed(1)} to {(s.paired.ci[1] * 100).toFixed(1)}
                        </span>
                      </Typography>
                    </div>
                  ) : (
                    '---'
                  )}
                </td>
                <td className={td}>
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {s.paired ? s.paired.mcnemar_p.toFixed(3) : '---'}
                  </Typography>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <TrialGrid ev={ev} skillId={skillId} />
      {ev.splits.map((s) => {
        const fails = Object.entries(s.failures).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1])
        if (fails.length === 0) return null
        const max = Math.max(...fails.map(([, n]) => n))
        const tts = [...s.time_to_success_s].sort((a, b) => a - b)
        return (
          <section key={s.name} className="flex flex-col gap-vesper-3" aria-label={`Failures on ${SPLIT[s.name] ?? s.name}`} data-testid={`failures-${s.name}`}>
            <Typography as="h4" variant="label-sm" className="text-vesper-text-primary">
              Why episodes failed · {SPLIT[s.name] ?? s.name} ({s.n - s.k} of {s.n})
            </Typography>
            <ul className="flex flex-col gap-vesper-2">
              {fails.map(([cat, n]) => (
                <li key={cat} className="grid grid-cols-[12rem_minmax(0,1fr)_2.5rem] items-center gap-vesper-3">
                  <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
                    {CATEGORY[cat] ?? cat}
                  </Typography>
                  <span className="h-2 rounded-r-vesper-1" style={{ width: `${(n / max) * 100}%`, background: 'var(--tt-robotics-chart-1)' }} aria-hidden />
                  <Typography as="span" variant="copy-xs-mono" className="text-right tabular-nums">
                    {n}
                  </Typography>
                </li>
              ))}
            </ul>
            {s.top_reasons && s.top_reasons.length > 0 && (
              <ul className="flex flex-col gap-vesper-1">
                {s.top_reasons.map(([why, n]) => (
                  <Typography as="li" key={why} variant="copy-xs" className="text-vesper-text-secondary">
                    {n}× {why}
                  </Typography>
                ))}
              </ul>
            )}
            <Typography variant="copy-xs-mono" className="text-vesper-text-tertiary">
              {tts.length > 0 && `Time to success: median ${tts[Math.floor(tts.length / 2)].toFixed(1)} s, slowest ${tts[tts.length - 1].toFixed(1)} s. `}
              {s.failed_seeds && s.failed_seeds.length > 0 && `Failed seeds: ${s.failed_seeds.join(', ')}.`}
            </Typography>
          </section>
        )
      })}
      {ev.episodes_url && (
        <TextButton as="a" href={ev.episodes_url} iconLeft={<Download />} size="sm" className="self-start">
          Every episode (CSV)
        </TextButton>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------------- 06 export
type ExportDetail = NonNullable<ExportInfo['validation']>['detail']

/** How the export was checked, in a line: the backend's sentence, or the counts of its check. */
function validationText(detail: ExportDetail | undefined): string | null {
  if (!detail) return null
  if (typeof detail === 'string') return detail
  if ('files_read_back' in detail) return `ROS 2 MCAP: ${detail.episodes.toLocaleString()} episodes, ${detail.files_read_back.toLocaleString()} files decoded back`
  if ('max_abs_err' in detail)
    return detail.max_abs_err == null
      ? `ONNX: not checked (${detail.runtime})`
      : `ONNX Runtime against torch on ${detail.samples} samples: largest difference ${detail.max_abs_err.toExponential(1)} (allowed ${detail.tolerance.toExponential(0)})`
  const counts = [detail.episodes != null ? `${detail.episodes.toLocaleString()} episodes` : null, detail.frames != null ? `${detail.frames.toLocaleString()} frames` : null].filter(Boolean).join(', ')
  return [`LeRobot ${detail.version ?? ''}`.trim(), counts].filter(Boolean).join(': ')
}

/** What the check found wrong, one line each. */
function validationErrors(detail: ExportDetail | undefined): string[] {
  if (!detail || typeof detail === 'string') return []
  if ('failed' in detail) return detail.failed.map((f) => `${f.file}: ${f.errors.join('; ')}`)
  if ('errors' in detail) return detail.errors ?? []
  return []
}

/** Exported files listed before the rest is left to the download (an MCAP export has one per episode). */
const MAX_FILES = 20

export function ExportResult({ ex }: { ex: ExportInfo | null | undefined }) {
  if (!ex || ex.status !== 'done') return null
  const total = ex.files.reduce((a, f) => a + f.bytes, 0)
  const detail = ex.validation?.detail
  const errors = validationErrors(detail)
  return (
    <div className="flex flex-col gap-vesper-4" data-testid="result-export">
      <div className="flex flex-wrap items-center gap-vesper-2">
        <Tag size="sm">
          <span className="font-vesper-mono normal-case">{ex.format}</span>
        </Tag>
        {ex.validation &&
          (ex.validation.ok ? (
            <Tag size="sm" variant="success-subtle">
              Valid
            </Tag>
          ) : (
            <Tag size="sm" variant="danger-subtle">
              Not valid
            </Tag>
          ))}
        <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
          {[validationText(detail), `${ex.files.length} files, ${fmtBytes(total)}`].filter(Boolean).join(' · ')}
        </Typography>
      </div>
      {errors.length > 0 && (
        <ul className="flex list-disc flex-col gap-vesper-1 pl-vesper-6" data-testid="export-errors">
          {errors.map((e) => (
            <li key={e}>
              <Typography as="span" variant="copy-xs" className="text-vesper-text-error">
                {e}
              </Typography>
            </li>
          ))}
        </ul>
      )}
      {ex.topics && ex.topics.length > 0 && (
        <table className="w-full border-collapse" aria-label="Topics in the MCAP files" data-testid="export-topics">
          <thead>
            <tr>
              <Th>Topic</Th>
              <Th>Type</Th>
              <Th>Messages</Th>
            </tr>
          </thead>
          <tbody>
            {ex.topics.map((t) => (
              <tr key={t.topic}>
                <td className={td}>
                  <Typography as="span" variant="copy-xs-mono">
                    {t.topic}
                  </Typography>
                </td>
                <td className={td}>
                  <Typography as="span" variant="copy-xs-mono" className="text-vesper-text-secondary">
                    {t.type}
                  </Typography>
                </td>
                <td className={td}>
                  <Typography as="span" variant="copy-xs-mono" className="tabular-nums">
                    {num(t.messages)}
                  </Typography>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <table className="w-full border-collapse" aria-label="Exported files" data-testid="export-files">
        <thead>
          <tr>
            <Th>File</Th>
            <Th>Size</Th>
            <Th>sha256</Th>
          </tr>
        </thead>
        <tbody>
          {ex.files.slice(0, MAX_FILES).map((f) => (
            <tr key={f.path}>
              <td className={td}>
                <Typography as="span" variant="copy-xs-mono" className="break-all">
                  {f.path}
                </Typography>
              </td>
              <td className={td}>
                <Typography as="span" variant="copy-xs-mono" className="whitespace-nowrap tabular-nums">
                  {fmtBytes(f.bytes)}
                </Typography>
              </td>
              <td className={td}>
                <Typography as="span" variant="copy-xs-mono" className="text-vesper-text-secondary" title={f.sha256}>
                  {f.sha256.slice(0, 12)}…
                </Typography>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {ex.files.length > MAX_FILES && (
        <Typography variant="copy-xs" className="text-vesper-text-tertiary">
          {(ex.files.length - MAX_FILES).toLocaleString()} more files are in the download.
        </Typography>
      )}
      <TextButton as="a" href={`/api/v2/robot/artifacts/${ex.id}/download`} iconLeft={<Download />} size="sm" className="self-start">
        Download the export
      </TextButton>
    </div>
  )
}

// --------------------------------------------------------------------------------- 07 deploy
/**
 * The box's policy server (`GET /api/v2/robot/deploy`, one per box): where it answers, whether it
 * matches the trained policy, how fast, and its last soak; Stop is `DELETE` (only the process the app
 * started). Shown whenever the deploy step is open, so a stopped server still says so.
 */
/**
 * A soak test against the deployed server (`POST /api/v2/robot/deploy/soak`): closed-loop test_id episodes
 * for N minutes. The command is the backend's preview of `deploy` with `soak`; while it runs, the deploy
 * step follows the soak job.
 */
function SoakControl({ skillId, deploy, busy }: { skillId: string; deploy: DeployInfo; busy: boolean }) {
  const qc = useQueryClient()
  const [minutes, setMinutes] = useState(30)
  const preview = useCommandPreview(skillId, 'deploy', { run_id: deploy.run_id, target: deploy.target, port: deploy.port ?? 21031, soak: `${minutes}m` })
  const soak = useMutation({
    mutationFn: () => v2.soakDeploy(minutes),
    onSettled: () => {
      void qc.invalidateQueries({ queryKey: ['v2', 'pipeline'] })
      void qc.invalidateQueries({ queryKey: ['v2', 'jobs'] })
    },
  })
  return (
    <div className="flex flex-col gap-vesper-3" data-testid="deploy-soak">
      <div className="flex flex-wrap items-end gap-vesper-4">
        <label className="flex flex-col gap-vesper-1">
          <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
            Soak for (minutes)
          </Typography>
          <TextInput
            size="sm"
            type="number"
            min={1}
            max={1440}
            value={String(minutes)}
            disabled={busy || soak.isPending}
            onChange={(e) => setMinutes(Math.min(1440, Math.max(1, Math.round(Number(e.currentTarget.value) || 1))))}
            className="w-32"
            data-testid="soak-minutes"
          />
        </label>
        <Button type="button" size="sm" variant="tertiary" disabled={busy || soak.isPending} onClick={() => soak.mutate()} data-testid="soak-start">
          Start the soak
        </Button>
        <Typography as="span" variant="copy-xs" className="pb-vesper-2 text-vesper-text-tertiary">
          Closed-loop test episodes against the server; the deploy step follows the run.
        </Typography>
      </div>
      {preview.command && <CommandBlock command={preview.command} label="Soak command" testId="soak-command" />}
      {soak.error && (
        <Typography variant="copy-xs" className="text-vesper-text-error" role="alert" data-testid="soak-refusal">
          The soak did not start: {soak.error instanceof ApiError ? soak.error.message : String(soak.error)}
        </Typography>
      )}
    </div>
  )
}

export function DeployStatus({ skillId, busy = false }: { skillId: string; busy?: boolean }) {
  const qc = useQueryClient()
  const q = useQuery({ queryKey: ['v2', 'deploy'], queryFn: v2.deploy, refetchInterval: 10_000, retry: false })
  const stop = useMutation({
    mutationFn: v2.stopDeploy,
    onSettled: () => {
      void qc.invalidateQueries({ queryKey: ['v2', 'deploy'] })
      void qc.invalidateQueries({ queryKey: ['v2', 'pipeline'] })
    },
  })
  const d = q.data
  if (!d) return null
  if (d.skill_id && d.skill_id !== skillId) {
    if (!d.running) return null
    return (
      <Typography variant="copy-xs" className="text-vesper-text-secondary" data-testid="deploy-other">
        The box serves another skill's policy ({d.run_id}) at {d.url}; deploying this one replaces it.
      </Typography>
    )
  }
  const running = d.running ?? d.healthy
  const p = d.parity
  const soak = d.soak
  return (
    <div className="flex flex-col gap-vesper-3" data-testid="deploy-status">
      <div className="flex flex-wrap items-center gap-vesper-3">
        <StatusIndicator as="span" state={running ? (d.healthy ? 'ready' : 'error') : 'cancelled'} label={running ? (d.healthy ? 'Serving' : 'Not answering') : 'Stopped'} className={MONO_STATUS} />
        <Typography as="span" variant="copy-sm-mono">
          {d.run_id} at {d.url}
        </Typography>
        {running && (
          <Button type="button" size="sm" variant="tertiary" className="ml-auto" disabled={stop.isPending} onClick={() => stop.mutate()} data-testid="deploy-stop">
            Stop the server
          </Button>
        )}
      </div>
      <Facts
        items={[
          ['Matches training', p ? `${p.ok ? 'yes' : 'no'}${p.max_abs_err != null ? `, largest difference ${p.max_abs_err.toExponential(1)}` : ''}${p.tolerance != null ? ` (allowed ${p.tolerance.toExponential(0)})` : ''}` : '---'],
          ['Checked on', p?.samples != null ? `${p.samples} recorded observations${p.backend ? `, ${p.backend}` : ''}` : '---'],
          ['Latency', d.latency_ms ? `p50 ${d.latency_ms.p50.toFixed(2)} ms, p99 ${d.latency_ms.p99.toFixed(2)} ms` : '---'],
          ['Ready in', d.ready_s != null ? `${d.ready_s.toFixed(1)} s` : '---'],
          [running ? 'Started' : 'Stopped', new Date((running ? d.started_at : d.stopped_at) ?? d.started_at).toLocaleString()],
          ['Soak', soak ? `${soak.episodes} episodes, ${rateText(soak.success)}; ${soak.errors} errors, ${soak.timeouts} timeouts, p99 ${soak.latency_ms.p99.toFixed(1)} ms` : 'not run'],
        ]}
      />
      {running && d.healthy && <SoakControl skillId={skillId} deploy={d} busy={busy} />}
    </div>
  )
}
