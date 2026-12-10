// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { Checkbox } from '@tenstorrent/vesper/checkbox'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import { ApiError } from '@/lib/api/client'
import type { JobV2 } from '@/lib/api/types'
import { cn } from '@/lib/cn'
import { formatDuration } from '@/lib/duration'
import { chipsLabel, isSimResult, notInThisBuild } from '@/lib/robotics'
import { holderLabel, isTrainRun, STATE_LABEL, train, useTrainTakesChips, useChips, useMetrics, useRuns, useTasks, type Chip, type SimResult, type Taken as TakenModel, type Task, type TrainBody, type TrainRun } from '@/lib/train'
import { RewardChart } from '@/components/charts/RewardChart'
import { CopyField } from '@/components/ui/CopyField'
import { EmptyState } from '@/components/ui/EmptyPill'
import { FailureCard } from '@/components/step/FailureCard'
import { MONO_STATUS } from '@/components/step/status'
import { JobProblems } from '@/components/robotics/JobProblems'
import { JobView } from '@/components/robotics/JobView'
import { NotInThisBuild } from '@/components/robotics/NotInThisBuild'
import { SimResultView } from '@/components/robotics/SimTab'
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

// ------------------------------------------------------------------------------------------------ chips
function ChipCard({ chip }: { chip: Chip }) {
  return (
    <article
      className={cn('flex flex-col gap-vesper-2 rounded-vesper-2 border bg-vesper-background-primary p-vesper-4', chip.free ? 'border-vesper-border-accent-base' : 'border-vesper-border-secondary')}
      aria-label={`chip ${chip.id}: ${holderLabel(chip.holder).toLowerCase()}`}
      data-testid={`chip-${chip.id}`}
      data-free={chip.free}
    >
      <div className="flex items-center justify-between gap-vesper-2">
        <Typography as="h3" variant="label-md-mono">
          chip {chip.id}
        </Typography>
        <StatusIndicator as="span" state={chip.free ? 'ready' : chip.holder?.ours ? 'progress' : 'cancelled'} label={chip.free ? 'Free' : chip.holder?.ours ? 'Training' : 'Held'} className={MONO_STATUS} />
      </div>
      <Typography variant="copy-xs" className="min-h-8 break-words text-vesper-text-secondary">
        {chip.free ? 'A run can use it.' : holderLabel(chip.holder)}
      </Typography>
      <Typography variant="label-xs-mono" className="text-vesper-text-tertiary tabular-nums">
        {[chip.card, chip.temp_c != null && `${chip.temp_c.toFixed(0)} °C`, chip.power_w != null && `${chip.power_w.toFixed(0)} W`].filter(Boolean).join(' · ')}
      </Typography>
    </article>
  )
}

// ------------------------------------------------------------------------------------------------- form
function NumberField({ label, value, onChange, testId, help }: { label: string; value: string; onChange: (v: string) => void; testId: string; help?: string }) {
  return (
    <label className="flex flex-col gap-vesper-2">
      <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
        {label}
      </Typography>
      <TextInput size="sm" type="number" min={0} value={value} onChange={(e) => onChange(e.currentTarget.value)} data-testid={testId} />
      {help && (
        <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
          {help}
        </Typography>
      )}
    </label>
  )
}

/** A refusal of POST /train in its own words (train answers 400, 409 chips_busy with the holder, or 501). */
const TAKEN_STATE: Record<string, string> = { running: 'still running (not stopped yet)', stopped: 'stopped for the run', restored: 'served again', failed: 'not served again' }

/** What a run took with --take-chips and whether each came back (train's TrainRun.taken). */
function Taken({ taken }: { taken: TakenModel[] }) {
  const failed = taken.some((t) => t.state === 'failed')
  return (
    <Admonition variant={failed ? 'danger' : 'info'} subtle size="sm" data-testid="run-taken">
      <span className="flex flex-col gap-vesper-1">
        <span>It took {taken.length === 1 ? 'one model off its chip' : `${taken.length} models off their chips`}:</span>
        {taken.map((t) => (
          <span key={t.name} data-state={t.state} data-testid={`taken-${t.name}`}>
            <span className="font-vesper-mono">{t.name}</span> ({chipsLabel(t.chips)}
            {t.port ? `, port ${t.port}` : ''}): {TAKEN_STATE[t.state] ?? t.state}
            {t.error ? `: ${t.error}` : ''}
          </span>
        ))}
        {failed && (
          <span>
            <code className="font-vesper-mono">tt robotics train --restore</code> tries again.
          </span>
        )}
      </span>
    </Admonition>
  )
}

function Refusal({ error }: { error: unknown }) {
  if (notInThisBuild(error) || (error instanceof ApiError && error.status === 501)) {
    const cmd = error instanceof ApiError && typeof error.detail.command === 'string' ? error.detail.command : 'tt robotics train TASK'
    return (
      <NotInThisBuild command={cmd} testId="train-missing">
        trains from a terminal on the box.
      </NotInThisBuild>
    )
  }
  const e = error instanceof ApiError ? error : null
  const actions = Array.isArray(e?.detail.actions) ? (e!.detail.actions as { label: string; command?: string }[]) : []
  return (
    <div data-testid="train-refusal" data-code={e?.code}>
      <FailureCard
        failure={{
          cause: e?.message ?? String(error),
          detail: typeof e?.detail.detail === 'string' ? e.detail.detail : null,
          consequence: 'Nothing was started.',
          actions: actions.map((a) => (a.command ? { label: a.label, kind: 'command' as const, command: a.command } : { label: a.label })),
        }}
      />
    </div>
  )
}

function TrainForm({ tasks, chips, components, onStarted }: { tasks: Task[]; chips: Chip[]; components: Record<string, boolean>; onStarted: () => void }) {
  const qc = useQueryClient()
  const [taskName, setTaskName] = useState(tasks[0]?.name ?? '')
  const task = tasks.find((t) => t.name === taskName) ?? tasks[0]
  const free = chips.filter((c) => c.free).map((c) => c.id)
  // the command's default is the chips (`--backend tt`); with none free the form starts on the CPU
  const [chosen, setBackend] = useState<'cpu' | 'tt' | null>(null)
  const backend: 'cpu' | 'tt' = chosen ?? (free.length || task?.needs.includes('g1') ? 'tt' : 'cpu')
  const [picked, setPicked] = useState<number[]>([])
  // --take-chips: borrow chips that served models hold; they are stopped for the run and served again after it
  const [take, setTake] = useState(false)
  const canTake = useTrainTakesChips().data === true
  const takeable = chips.filter((c) => !c.free && c.holder?.kind === 'model')
  const taking = backend === 'tt' && take ? chips.filter((c) => picked.includes(c.id) && !c.free) : []
  const stops = [...new Set(taking.map((c) => c.holder!.model ?? c.holder!.name))]
  const [iterations, setIterations] = useState('')
  const [envs, setEnvs] = useState('')
  const [seed, setSeed] = useState('')
  const job = useActionJob<TrainRun>()
  const [refusal, setRefusal] = useState<unknown>(null)
  // a task that trains on the chips only
  useEffect(() => {
    if (task?.needs.includes('g1')) setBackend('tt')
  }, [task])
  const value = (s: string) => (s.trim() && Number.isFinite(Number(s)) ? Number(s) : undefined)
  const missing = (task?.needs ?? []).filter((c) => components[c] === false)

  const start = async () => {
    if (!task) return
    setRefusal(null)
    const body: TrainBody = { task: task.name, backend, chips: backend === 'tt' && picked.length ? picked : undefined, iterations: value(iterations), envs: value(envs), seed: value(seed), take_chips: taking.length ? true : undefined }
    await job.start(async () => {
      try {
        return await train.start(body)
      } catch (e) {
        // a refusal (chips busy, a bad option) is the API's answer, not a failed request: show it as such
        if (e instanceof ApiError && !notInThisBuild(e) && e.status !== 501) setRefusal(e)
        throw e
      }
    })
    void qc.invalidateQueries({ queryKey: ['train'] })
    onStarted()
  }
  const onFinished = (j: JobV2) => {
    job.onFinished(j)
    void qc.invalidateQueries({ queryKey: ['train'] })
  }

  return (
    <div className="flex flex-col gap-vesper-6">
      <fieldset className="flex flex-col gap-vesper-3">
        <Typography as="legend" variant="label-md" className="pb-vesper-2">
          Task
        </Typography>
        <div className="grid gap-vesper-3 md:grid-cols-2">
          {tasks.map((t) => (
            <label
              key={t.name}
              className={cn(
                'flex cursor-pointer flex-col gap-vesper-1 rounded-vesper-2 border p-vesper-4 focus-within:shadow-vesper-focus-ring',
                t.name === taskName ? 'border-vesper-border-accent-base bg-vesper-tint-neutral-200' : 'border-vesper-border-secondary bg-vesper-background-primary hover:bg-vesper-state-neutral-hover',
              )}
              data-testid={`task-${t.name}`}
            >
              <span className="flex items-center gap-vesper-2">
                <input type="radio" name="task" value={t.name} checked={t.name === taskName} onChange={() => setTaskName(t.name)} className="accent-vesper-teal-500" />
                <Typography as="span" variant="label-md">
                  {t.title}
                </Typography>
                <Typography as="span" variant="copy-xs-mono" className="text-vesper-text-tertiary">
                  {t.name}
                </Typography>
              </span>
              <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
                {t.about}
              </Typography>
              <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
                {t.num_envs ? `${t.num_envs.toLocaleString()} envs × ${t.num_steps} steps × ${t.iterations} iterations. ` : ''}A trained run: {t.reference}.
              </Typography>
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset className="flex flex-col gap-vesper-3">
        <Typography as="legend" variant="label-md" className="pb-vesper-2">
          Where
        </Typography>
        <div className="flex flex-wrap gap-vesper-6">
          <label className="flex items-center gap-vesper-2">
            <input type="radio" name="backend" value="cpu" checked={backend === 'cpu'} onChange={() => setBackend('cpu')} disabled={task?.needs.includes('g1')} className="accent-vesper-teal-500" data-testid="backend-cpu" />
            <Typography as="span" variant="copy-sm">
              The CPU (upstream rsl_rl PPO)
            </Typography>
          </label>
          <label className="flex items-center gap-vesper-2">
            <input type="radio" name="backend" value="tt" checked={backend === 'tt'} onChange={() => setBackend('tt')} className="accent-vesper-teal-500" data-testid="backend-tt" />
            <Typography as="span" variant="copy-sm">
              Blackhole chips (tt_rsl_rl TTPPO)
            </Typography>
          </label>
        </div>
        {backend === 'tt' && (
          <div className="flex flex-col gap-vesper-2" role="group" aria-label="Chips for this run">
            <div className="flex flex-wrap gap-vesper-5">
              {chips.map((c) => (
                <Checkbox
                  key={c.id}
                  size="sm"
                  text={c.free ? `chip ${c.id}` : `chip ${c.id} (${holderLabel(c.holder).toLowerCase()})`}
                  checked={picked.includes(c.id)}
                  disabled={!c.free && !(take && c.holder?.kind === 'model')}
                  onChange={(e) => {
                    const on = e.currentTarget.checked
                    setPicked((p) => (on ? [...p, c.id].sort() : p.filter((x) => x !== c.id)))
                  }}
                  data-testid={`pick-chip-${c.id}`}
                />
              ))}
            </div>
            <Typography variant="copy-xs" className="text-vesper-text-secondary" data-testid="chips-note">
              {take
                ? 'Tick the chips to take; a chip another run or a process holds cannot be taken.'
                : free.length
                  ? `A run uses only free chips and never opens one that is held. ${picked.length ? '' : `None ticked: it takes chip ${free[free.length - 1]}.`}`
                  : 'No chip is free now: stop a model on the Models page to free one, take chips, or train on the CPU.'}
            </Typography>
            {takeable.length > 0 && (
              <Checkbox
                size="sm"
                text="Take chips that models hold: stop them for the run and serve them again after it"
                checked={take}
                onChange={(e) => {
                  const on = e.currentTarget.checked
                  setTake(on)
                  // held chips stay ticked only while taking
                  if (!on) setPicked((p) => p.filter((id) => chips.find((c) => c.id === id)?.free))
                }}
                data-testid="train-take"
              />
            )}
            {taking.length > 0 && (
              <Admonition variant="warning" subtle size="sm" data-testid="take-warning">
                This run stops {stops.join(', ')} ({taking.map((c) => `chip ${c.id}`).join(', ')}) through tt, and serves {stops.length === 1 ? 'it' : 'them'} again
                on the same chip{taking.length === 1 ? '' : 's'} and port{stops.length === 1 ? '' : 's'} when the run ends, however it ends. Whoever uses{' '}
                {stops.length === 1 ? 'it' : 'them'} loses {stops.length === 1 ? 'it' : 'them'} meanwhile. If the run is killed first,{' '}
                <code className="font-vesper-mono">tt robotics train --restore</code> serves {stops.length === 1 ? 'it' : 'them'} again.
              </Admonition>
            )}
          </div>
        )}
      </fieldset>

      <div className="grid gap-vesper-4 sm:grid-cols-3">
        <NumberField label="Iterations" value={iterations} onChange={setIterations} testId="train-iterations" help={task ? `Empty: ${task.iterations}.` : undefined} />
        <NumberField label="Environments" value={envs} onChange={setEnvs} testId="train-envs" help={task?.num_envs ? `Empty: ${task.num_envs}.` : 'From the server.'} />
        <NumberField label="Seed" value={seed} onChange={setSeed} testId="train-seed" help="Empty: 0." />
      </div>
      {missing.length > 0 && (
        <Admonition variant="info" subtle size="sm">
          The first run installs tt_rsl_rl&apos;s {missing.join(' and ')} {missing.length === 1 ? 'component' : 'components'}; later runs reuse {missing.length === 1 ? 'it' : 'them'}.
        </Admonition>
      )}
      <div>
        <Button type="button" size="sm" disabled={!task || job.running || job.starting || (taking.length > 0 && !canTake)} onClick={() => void start()} data-testid="train-start">
          Start training
        </Button>
      </div>
      {taking.length > 0 && !canTake && (
        // train's --take-chips is on main before POST /train takes it (v3 D21: name the command)
        <NotInThisBuild command="tt robotics train TASK --chips N --take-chips" testId="take-missing">
          takes the chips from a terminal on the box; starting it from this page arrives with the next part of the app.
        </NotInThisBuild>
      )}
      {refusal !== null && job.problem?.kind === 'error' && <Refusal error={refusal} />}
      {job.problem?.kind === 'missing' && (
        <NotInThisBuild command={job.problem.command ?? 'tt robotics train TASK'} testId="train-missing">
          trains from a terminal on the box.
        </NotInThisBuild>
      )}
      {job.jobId && <JobView jobId={job.jobId} title="Training" onFinished={onFinished} />}
      {isTrainRun(job.result) && (
        <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid="train-done">
          {STATE_LABEL[job.result.state] ?? job.result.state}: {job.result.task}, {job.result.iteration}/{job.result.iterations} iterations, reward{' '}
          {job.result.reward?.toFixed(1) ?? '---'}, on {job.result.where}. It is the newest run below.
        </Typography>
      )}
    </div>
  )
}

// ------------------------------------------------------------------------------------------------- runs
const STATE: Record<string, { state: StatusIndicatorState; animated?: boolean }> = {
  starting: { state: 'queued', animated: true },
  running: { state: 'progress', animated: true },
  done: { state: 'ready' },
  stopped: { state: 'cancelled' },
  interrupted: { state: 'cancelled' },
  failed: { state: 'error' },
}

function RunDetail({ run, task }: { run: TrainRun; task: Task | undefined }) {
  const live = run.state === 'running' || run.state === 'starting'
  const metrics = useMetrics(run.id, live)
  const play = useActionJob<SimResult>()
  return (
    <div className="flex flex-col gap-vesper-5 rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary p-vesper-5" data-testid="run-detail" data-run={run.id}>
      {metrics.data && metrics.data.rows.length > 0 && <RewardChart rows={metrics.data.rows} title={`${task?.title ?? run.task}, ${run.id}`} />}
      {task && (
        <Typography variant="copy-xs" className="text-vesper-text-secondary">
          A trained run of this task: {task.reference}.
        </Typography>
      )}
      {run.error && <Admonition variant="danger" size="sm">{run.error.message}</Admonition>}
      {run.taken && run.taken.length > 0 && <Taken taken={run.taken} />}
      {run.checkpoint && <CopyField label="Checkpoint" value={run.checkpoint} testId="run-checkpoint" />}
      <div className="flex flex-wrap items-center gap-vesper-3">
        <Button type="button" size="sm" variant="subtle" disabled={live || !run.checkpoint || play.running || play.starting} onClick={() => void play.start(() => train.play({ checkpoint: run.id }))} data-testid="run-play">
          Play it in the simulator
        </Button>
        <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
          {live ? 'When it has saved its last checkpoint.' : "Loads the checkpoint into tt_rsl_rl's environment and records episodes."}
        </Typography>
      </div>
      {play.problem?.kind === 'missing' && (
        <NotInThisBuild command={play.problem.command ?? `tt robotics sim --checkpoint ${run.id}`} testId="play-missing">
          plays it from a terminal on the box.
        </NotInThisBuild>
      )}
      {play.problem?.kind === 'error' && <Admonition variant="danger" size="sm">{play.problem.message}</Admonition>}
      {play.jobId && <JobView jobId={play.jobId} title={`Play ${run.id}`} onFinished={play.onFinished} />}
      <JobProblems job={play.finished} testId="play-problems" />
      {isSimResult(play.result) && <SimResultView r={play.result} />}
    </div>
  )
}

function Runs({ runs, tasks, selected, onSelect }: { runs: TrainRun[]; tasks: Task[]; selected: string | null; onSelect: (id: string) => void }) {
  return (
    <Table label="Training runs" testId="runs-table" minWidth="min-w-[52rem]">
      <Head cols={['Run', 'Where', 'State', 'Iterations', 'Reward', 'Time', { sr: 'Open' }]} />
      <tbody className="[&>tr:first-child>td]:pt-vesper-4">
        {runs.map((r) => {
          const s = STATE[r.state] ?? STATE.done
          return (
            <tr key={r.id} className={zebra} data-testid={`run-${r.id}`} data-state={r.state} aria-selected={selected === r.id || undefined}>
              <td className={cell}>
                <Typography as="span" variant="label-md">
                  {tasks.find((t) => t.name === r.task)?.title ?? r.task}
                </Typography>
                <Typography as="span" variant="copy-xs-mono" className="block text-vesper-text-secondary">
                  {r.id}
                </Typography>
              </td>
              <td className={`${cell} whitespace-normal`}>
                <Typography as="span" variant="copy-xs" className="block max-w-56 whitespace-normal! text-vesper-text-secondary">
                  {r.where}
                </Typography>
              </td>
              <td className={cell}>
                <StatusIndicator as="span" state={s.state} animated={s.animated} label={STATE_LABEL[r.state] ?? r.state} className={MONO_STATUS} />
              </td>
              <td className={cell}>
                <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                  {r.iteration}/{r.iterations}
                </Typography>
              </td>
              <td className={cell}>
                <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                  {r.reward != null ? r.reward.toFixed(1) : '---'}
                </Typography>
              </td>
              <td className={cell}>
                <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                  {r.elapsed_s != null ? formatDuration(r.elapsed_s * 1000, { min: 0 }) : '---'}
                </Typography>
              </td>
              <td className={`${cell} text-right`}>
                <TextButton type="button" variant="contrast" size="sm" onClick={() => onSelect(r.id)} aria-label={selected === r.id ? `Shown below: ${r.id}` : `Open ${r.id}`} aria-pressed={selected === r.id} data-testid={`open-run-${r.id}`}>
                  {selected === r.id ? 'Shown below' : 'Open'}
                </TextButton>
              </td>
            </tr>
          )
        })}
      </tbody>
    </Table>
  )
}

// ------------------------------------------------------------------------------------------------- page
/**
 * Train (`/train`, `tt robotics train`): which chips are free and who holds the rest, the tasks tt_rsl_rl trains
 * here, starting a run (CPU or free chips only), its live log, and every run with its reward curve, checkpoint and
 * a playback in the simulator.
 */
export default function TrainPage() {
  const chips = useChips()
  const tasks = useTasks()
  const runs = useRuns()
  const [selected, setSelected] = useState<string | null>(null)
  const list = useMemo(() => runs.data?.runs ?? [], [runs.data])
  const shown = list.find((r) => r.id === selected) ?? list[0] ?? null
  const taskList = tasks.data?.tasks ?? []

  return (
    <div data-testid="page-train" className="flex min-h-full flex-col">
      <div className="mx-auto flex w-full max-w-tt-robotics-column-wide flex-col gap-vesper-12 px-vesper-6 pt-vesper-8 pb-vesper-16 lg:px-vesper-10">
        <Section id="train-chips" testId="section-chips" title="Chips" intro="Which of this box's Blackhole chips a run can use now. A run never opens a chip that something else holds.">
          {notInThisBuild(chips.error) ? (
            <NotInThisBuild command="tt robotics train --list" testId="chips-missing">
              shows the tasks and what is installed, from a terminal on the box.
            </NotInThisBuild>
          ) : chips.isLoading ? (
            <Skeleton height={120} className="rounded-vesper-2" />
          ) : (
            <div className="grid grid-cols-2 gap-vesper-4 lg:grid-cols-4">
              {(chips.data?.chips ?? []).map((c) => (
                <ChipCard key={c.id} chip={c} />
              ))}
            </div>
          )}
        </Section>

        <Section
          id="train-new"
          testId="section-train"
          title="Train a policy"
          intro={
            <>
              With tt_rsl_rl: rsl_rl&apos;s PPO on Blackhole through TTNN, or upstream PPO on the CPU to compare.
              {tasks.data?.tool && (
                <>
                  {' '}
                  Installed: <span className="font-vesper-mono">{tasks.data.tool.commit.slice(0, 7)}</span> (
                  {Object.entries(tasks.data.tool.components)
                    .filter(([, on]) => on)
                    .map(([c]) => c)
                    .join(', ') || 'nothing yet'}
                  ).
                </>
              )}
            </>
          }
        >
          {notInThisBuild(tasks.error) ? (
            <NotInThisBuild command="tt robotics train TASK" testId="tasks-missing">
              trains from a terminal on the box.
            </NotInThisBuild>
          ) : tasks.isLoading ? (
            <Skeleton height={320} className="rounded-vesper-2" />
          ) : (
            <TrainForm tasks={taskList} chips={chips.data?.chips ?? []} components={tasks.data?.tool.components ?? {}} onStarted={() => setSelected(null)} />
          )}
        </Section>

        <Section id="train-runs" testId="section-runs" title="Runs" intro="Every run on this box, newest first: where it ran, how far it got, its reward, and its checkpoint.">
          {notInThisBuild(runs.error) ? (
            <NotInThisBuild command="tt robotics train TASK --json" testId="runs-missing">
              prints a run&apos;s record when it ends, from a terminal on the box.
            </NotInThisBuild>
          ) : runs.isLoading ? (
            <Skeleton height={200} className="rounded-vesper-4" />
          ) : list.length === 0 ? (
            <EmptyState title="No runs yet" testId="runs-empty">
              Start one above. Cart-pole on the CPU takes about 20 seconds.
            </EmptyState>
          ) : (
            <>
              <Runs runs={list} tasks={taskList} selected={shown?.id ?? null} onSelect={setSelected} />
              {shown && <RunDetail key={shown.id} run={shown} task={taskList.find((t) => t.name === shown.task)} />}
            </>
          )}
        </Section>
      </div>
    </div>
  )
}
