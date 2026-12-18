// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useState } from 'react'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { Chip as ChipIcon, Ellipses, Reset } from '@tenstorrent/vesper/icons'
import { Menu, type MenuItemProps } from '@tenstorrent/vesper/menu'
import { Modal } from '@tenstorrent/vesper/modal'
import { ProgressBar } from '@tenstorrent/vesper/progress-bar'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { Tag } from '@tenstorrent/vesper/tag'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { addToast } from '@tenstorrent/vesper/toast'
import { Typography } from '@tenstorrent/vesper/typography'
import type { BoxChip, BoxDevice, BoxModel, PipelineStep } from '@/lib/api/types'
import { cardsOf, GROUP_STATE_LABEL, groupName, groupState, serveFor, summarizeBox, useBoxStatus, type GroupState } from '@/lib/box'
import { copyText } from '@/lib/clipboard'
import { cn } from '@/lib/cn'
import { usePipeline } from '@/lib/jobs'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { EmptyState } from '@/components/ui/EmptyPill'
import { PipelineStepPanel } from '@/components/step/PipelineStepPanel'
import { MONO_STATUS } from '@/components/step/status'

const DOT: Record<GroupState, { state: StatusIndicatorState; animated?: boolean }> = {
  serving: { state: 'ready' },
  booting: { state: 'progress', animated: true },
  starting: { state: 'progress', animated: true },
  blocked: { state: 'error' },
  down: { state: 'error' },
  off: { state: 'cancelled' },
  idle: { state: 'cancelled' },
  not_started: { state: 'cancelled' },
}

const TILE: Record<GroupState, string> = {
  serving: 'bg-vesper-teal-500',
  booting: 'bg-vesper-amber-300 animate-pulse',
  starting: 'bg-vesper-amber-300 animate-pulse',
  blocked: 'bg-vesper-red-400',
  down: 'bg-vesper-red-400',
  off: 'bg-vesper-stone-300',
  idle: 'bg-vesper-stone-300',
  not_started: 'bg-vesper-stone-300',
}

const ms = (v: number | null | undefined) => (v == null ? '---' : v >= 1000 ? `${(v / 1000).toFixed(2)} s` : `${v.toFixed(1)} ms`)

/** TT Studio's 2×2 device glyph, coloured by the group's state. */
function Glyph({ state }: { state: GroupState }) {
  return (
    <div className="flex h-12 w-12 items-center justify-center rounded-vesper-1 border border-vesper-border-secondary bg-vesper-background-secondary" aria-hidden>
      <div className="grid grid-cols-2 gap-vesper-half">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className={cn('h-3.5 w-3.5 rounded-vesper-half', TILE[state])} />
        ))}
      </div>
    </div>
  )
}

function Metric({ label, value, percent }: { label: string; value: string | null; percent: number | null }) {
  return (
    <div className="flex flex-col gap-vesper-2">
      <div className="flex items-center justify-between gap-vesper-2">
        <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
          {label}
        </Typography>
        <Typography as="span" variant="label-xs-mono" className="text-vesper-text-secondary tabular-nums">
          {value ?? '---'}
        </Typography>
      </div>
      <ProgressBar size="sm" value={percent ?? 0} aria-label={`${label} ${value ?? 'unknown'}`} />
    </div>
  )
}

type ModelDown = 'booting' | 'off' | 'down' | 'not started'

/** What a model that does not answer is doing: its group is booting, off (optional), never started or down. */
function modelDown(state: GroupState, serve: PipelineStep | undefined): ModelDown {
  if (state === 'booting' || state === 'starting') return 'booting'
  if (state === 'not_started') return 'not started'
  return state === 'off' || serve?.optional ? 'off' : 'down'
}

const pct = (v: number | null | undefined, max: number) => (v == null ? null : Math.max(0, Math.min(100, (v / max) * 100)))

async function copyCommand(command: string, what: string) {
  const how = await copyText(command)
  addToast(
    how === 'clipboard' || how === 'fallback'
      ? { variant: 'success', timeout: 3000, content: `Copied the ${what}.` }
      : { variant: 'danger', timeout: false, content: `Couldn't copy the ${what}: ${command}` },
  )
}

function DeviceCard({ chip, device, serve }: { chip: BoxChip; device: BoxDevice | undefined; serve: PipelineStep | undefined }) {
  const state = groupState(chip, serve)
  const items: MenuItemProps[] = []
  if (chip.serve_command) items.push({ text: 'Copy serve command', onSelect: () => void copyCommand(chip.serve_command!, 'serve command') })
  if (serve?.logs_command) items.push({ text: 'Copy logs command', onSelect: () => void copyCommand(serve.logs_command!, 'logs command') })
  return (
    <article
      data-testid={`device-${chip.id}`}
      data-state={state}
      aria-label={`chip ${chip.id}: ${groupName(chip)}, ${GROUP_STATE_LABEL[state].toLowerCase()}${serve?.optional ? ' (optional)' : ''}`}
      className={cn(
        'flex w-60 flex-col gap-vesper-5 rounded-vesper-2 border bg-vesper-background-primary p-vesper-5',
        state === 'serving'
          ? 'border-vesper-border-accent-base'
          : (state === 'down' || state === 'blocked') && !serve?.optional
            ? 'border-vesper-border-error-subtle'
            : state === 'booting' || state === 'starting'
              ? 'border-vesper-border-warning-subtle'
              : 'border-vesper-border-secondary',
      )}
    >
      <div className="flex items-center justify-between gap-vesper-5">
        <Tag size="md" icon={<ChipIcon />}>
          <span className="font-vesper-mono normal-case">chip {chip.id}</span>
        </Tag>
        {items.length > 0 && <Menu as={IconButton} size="xs" variant="ghost" icon={<Ellipses />} aria-label={`Actions for chip ${chip.id}`} align="end" items={items} />}
      </div>
      <div className="flex flex-col items-center gap-vesper-3">
        <Glyph state={state} />
        <StatusIndicator as="span" state={DOT[state].state} animated={DOT[state].animated} label={GROUP_STATE_LABEL[state]} className={MONO_STATUS} />
        {serve?.held_by && (state === 'not_started' || state === 'blocked') && (
          <Typography as="span" variant="copy-xs" className="max-w-full truncate text-vesper-text-secondary" title={serve.held_by} data-testid={`device-${chip.id}-held`}>
            Runs {serve.held_by}
          </Typography>
        )}
      </div>
      <div className="flex flex-col gap-vesper-2">
        <div className="flex items-center gap-vesper-2">
          <Typography as="h3" variant="heading-xs">
            {groupName(chip)}
          </Typography>
          {serve?.optional && (
            <Tag size="sm" variant="default">
              Optional
            </Tag>
          )}
        </div>
        <ul className="flex flex-col gap-vesper-1">
          {chip.models.map((m) => {
            const why = modelDown(state, serve)
            return (
              <li key={m.name} className="flex items-baseline justify-between gap-vesper-2">
                <Typography as="span" variant="copy-xs" className={m.healthy || why !== 'down' ? 'text-vesper-text-secondary' : 'text-vesper-text-error'}>
                  {m.name}
                </Typography>
                <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary tabular-nums">
                  {m.healthy ? ms(m.p50_ms) : why}
                </Typography>
              </li>
            )
          })}
        </ul>
      </div>
      <div className="flex flex-col gap-vesper-3">
        <Metric label="TEMP" value={device?.temperature_c != null ? `${device.temperature_c.toFixed(1)}°C` : null} percent={pct(device?.temperature_c, 100)} />
        <Metric label="POWER" value={device?.power_w != null ? `${device.power_w.toFixed(0)} W` : null} percent={pct(device?.power_w, 150)} />
        <Metric label="VOLTAGE" value={device?.voltage_v != null ? `${device.voltage_v.toFixed(2)} V` : null} percent={pct(device?.voltage_v, 1)} />
        <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary tabular-nums">
          AICLK {device?.aiclk_mhz != null ? `${device.aiclk_mhz} MHz` : '---'}
        </Typography>
      </div>
    </article>
  )
}

function CardGroup({ index, board, chips, devices, serves }: { index: number; board: string; chips: BoxChip[]; devices: BoxDevice[]; serves: PipelineStep[] }) {
  // the tag names the board type; the card's number comes from its order
  const label = `Card ${String(index + 1).padStart(2, '0')}`
  return (
    <section className="flex flex-col gap-vesper-2" aria-label={`${board} ${label}`} data-testid={`card-${index}`}>
      <div className="flex items-center gap-vesper-4">
        <Tag size="sm" icon={<ChipIcon />}>
          {board}
        </Tag>
        <Typography as="h2" variant="label-sm-mono" className="font-normal text-vesper-text-secondary">
          {label}
        </Typography>
      </div>
      <div className="flex flex-wrap gap-vesper-4 rounded-vesper-4 border border-vesper-border-primary bg-vesper-background-primary p-vesper-4">
        {chips.map((c) => (
          <DeviceCard key={c.id} chip={c} device={devices.find((d) => d.index === c.id)} serve={serveFor(c, serves)} />
        ))}
      </div>
    </section>
  )
}

function ModelHealth({ model, why }: { model: BoxModel; why: ModelDown }) {
  if (model.healthy) return <StatusIndicator as="span" state={model.busy ? 'progress' : 'ready'} label={model.busy ? 'Busy' : 'Answering'} className={MONO_STATUS} />
  if (why === 'booting') return <StatusIndicator as="span" state="progress" animated label="Booting" className={MONO_STATUS} />
  if (why === 'off') return <StatusIndicator as="span" state="cancelled" label="Off" className={MONO_STATUS} />
  if (why === 'not started') return <StatusIndicator as="span" state="cancelled" label="Not started" className={MONO_STATUS} />
  return <StatusIndicator as="span" state="error" label="Down" className={MONO_STATUS} />
}

function ModelsTable({ chips, serves, onLogs }: { chips: BoxChip[]; serves: PipelineStep[]; onLogs: (model: BoxModel, chip: BoxChip) => void }) {
  return (
    <div className="overflow-x-auto rounded-vesper-4 bg-vesper-background-secondary p-vesper-6">
      <table className="w-full min-w-[56rem] border-separate border-spacing-0 [&_td_.vesper-typography]:whitespace-nowrap" aria-label="Models on this box" data-testid="models-table">
        <thead>
          <tr>
            {['Model', 'Chip', 'Port', 'Health', 'p50', 'Calls', 'Device memory', ''].map((h, i) => (
              <th key={h || i} scope="col" className="border-b border-vesper-border-secondary px-vesper-4 pb-vesper-4 text-left font-normal">
                <Typography as="span" variant="label-md" className="text-vesper-text-secondary">
                  {h || <span className="sr-only">Logs</span>}
                </Typography>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="[&>tr:first-child>td]:pt-vesper-4">
          {chips.flatMap((c) =>
            c.models.map((m) => (
              <tr key={`${c.id}-${m.name}`} data-testid={`model-${m.name}`} className="odd:[&>td]:bg-vesper-tint-neutral-200 [&>td:first-child]:rounded-l-vesper-2 [&>td:last-child]:rounded-r-vesper-2">
                <td className="px-vesper-4 py-vesper-3 whitespace-nowrap">
                  <Typography as="span" variant="label-md">
                    {m.name}
                  </Typography>
                  {/* secondary, not tertiary: tertiary falls under 4.5:1 on the zebra rows in light */}
                  <Typography as="span" variant="copy-xs" className="block text-vesper-text-secondary">
                    {m.role}
                  </Typography>
                </td>
                <td className="px-vesper-4 py-vesper-3 whitespace-nowrap">
                  <Typography as="span" variant="copy-sm-mono">
                    chip {c.id}
                  </Typography>
                </td>
                <td className="px-vesper-4 py-vesper-3 whitespace-nowrap">
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {m.port}
                  </Typography>
                </td>
                <td className="px-vesper-4 py-vesper-3 whitespace-nowrap">
                  <ModelHealth model={m} why={modelDown(groupState(c, serveFor(c, serves)), serveFor(c, serves))} />
                </td>
                <td className="px-vesper-4 py-vesper-3 whitespace-nowrap">
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {m.healthy ? ms(m.p50_ms) : '---'}
                  </Typography>
                </td>
                <td className="px-vesper-4 py-vesper-3 whitespace-nowrap">
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {m.calls.toLocaleString()}
                  </Typography>
                </td>
                <td className="px-vesper-4 py-vesper-3 whitespace-nowrap">
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {m.dram_gib != null ? `${m.dram_gib.toFixed(2)} GiB` : '---'}
                  </Typography>
                </td>
                <td className="px-vesper-4 py-vesper-3 text-right whitespace-nowrap">
                  <TextButton type="button" variant="contrast" size="sm" onClick={() => onLogs(m, c)} aria-label={`Logs for ${m.name}, chip ${c.id}`}>
                    Logs
                  </TextButton>
                </td>
              </tr>
            )),
          )}
        </tbody>
      </table>
    </div>
  )
}

/** A serve step's state in the board's words: ready, booting, blocked, absent (an optional group is off, not down; one
 *  nobody asked for is not started, tacit#9). */
function serveLabels(step: PipelineStep) {
  const asked = step.requested !== false
  const off = !asked ? 'Not started' : step.optional ? 'Off' : 'Down'
  return { done: 'Serving', running: step.state === 'booting' ? 'Booting' : 'Starting', idle: off, failed: step.state === 'blocked' && asked ? 'Blocked' : off, cancelled: 'Stopped', waiting: off } as const
}

/**
 * The box (design brief 9, TT Studio's Hardware page): two p300c cards with their chips, what each
 * chip serves and its telemetry, every model, and the steps that serve them. TT-Robotics only shows the
 * commands that serve or stop a model group: the chips belong to whoever started them.
 */
export default function BoxPage() {
  const box = useBoxStatus(3000)
  const pipeline = usePipeline()
  const [logsFor, setLogsFor] = useState<{ model: BoxModel; chip: BoxChip } | null>(null)
  const data = box.data
  const serves = (pipeline.data ?? []).filter((s) => s.key === 'serve')
  const chips = data?.chips ?? []
  const devices = data?.devices ?? []
  const stateOf = (c: BoxChip) => groupState(c, serveFor(c, serves))
  const optional = (c: BoxChip) => Boolean(serveFor(c, serves)?.optional)
  const down = chips.filter((c) => ['down', 'idle', 'blocked'].includes(stateOf(c)) && !optional(c))
  const booting = chips.filter((c) => stateOf(c) === 'booting' && !optional(c))
  const starting = chips.filter((c) => stateOf(c) === 'starting' && !optional(c))
  const optionalOff = chips.filter((c) => stateOf(c) !== 'serving' && stateOf(c) !== 'not_started' && optional(c))
  const blocked = chips.filter((c) => stateOf(c) === 'blocked')
  // the reference app's models were never started (no `demo up`): their groups are not down, nobody asked for them (tacit#9)
  const notStarted = chips.filter((c) => stateOf(c) === 'not_started')
  const oneNotStarted = notStarted.length === 1 && chips.length > 1
  const held = notStarted.filter((c) => serveFor(c, serves)?.held_by)
  const heldNeeded = held.filter((c) => !optional(c))   // `demo up` waits for these chips; an optional group is skipped
  const summary = summarizeBox(data, box.isError, serves)
  const badDevices = devices.filter((d) => d.dram_status && d.dram_status !== 'ok')
  const cards = cardsOf(chips)
  const logsCommand = logsFor ? serves.find((s) => s.runs_on === `chip:${logsFor.chip.id}`)?.logs_command : null

  return (
    <div data-testid="page-box" className="flex min-h-full flex-col">
      <div className="flex items-center justify-end gap-vesper-5 p-vesper-6">
        {data && (
          <Typography as="span" variant="label-sm-mono" className="text-vesper-text-tertiary">
            {data.host} · {summary.total || !notStarted.length ? `${summary.healthy}/${summary.total} models answering` : "reference app's models not started"}
          </Typography>
        )}
        <Button
          type="button"
          size="sm"
          variant="subtle"
          iconLeft={<Reset className={cn(box.isFetching && 'animate-spin')} />}
          onClick={() => {
            void box.refetch()
            void pipeline.refetch()
          }}
          data-testid="box-recheck"
        >
          Re-check
        </Button>
      </div>

      <div className="flex flex-col gap-vesper-10 px-vesper-6 pb-vesper-16 lg:px-vesper-10">
        {box.isError && !data && (
          <EmptyState title="The box is not answering" command={<CommandBlock command="tt robotics demo status" />}>
            TT-Robotics could not read the box. Check that the app is running; this command shows what each chip serves.
          </EmptyState>
        )}
        {down.length > 0 && (
          <Admonition variant="danger" className="mx-auto w-full max-w-3xl" data-testid="box-alert">
            {down.map((c) => `${groupName(c)} on chip ${c.id}`).join(', ')} {down.length === 1 ? 'is' : 'are'} not serving.{' '}
            {down.some((c) => groupName(c) === 'GR00T') ? 'Evaluating against GR00T fails until it serves again. ' : ''}
            Its serve command is below; check the chips with <code className="font-vesper-mono">tt device status</code>, and ask the box owner (or TT Studio) for a reset.
          </Admonition>
        )}
        {blocked.length > 0 && (
          <Admonition variant="danger" className="mx-auto w-full max-w-3xl">
            {blocked.map((c) => `${groupName(c)} on chip ${c.id}: ${serveFor(c, serves)?.summary || 'something else holds the chip'}`).join('. ')}.
          </Admonition>
        )}
        {notStarted.length > 0 && (
          <Admonition variant="info" subtle className="mx-auto w-full max-w-3xl" data-testid="box-not-started">
            {/* name what is not started, the models: the app itself may well run ("Reference app: running at …" on Models) */}
            {notStarted.length === chips.length ? (
              <>
                The reference app&apos;s models are not started (<code className="font-vesper-mono">tt robotics demo up</code> has not run here): nothing is down.
              </>
            ) : (
              // another group was asked for and may be down (red alert above): say only that these were not asked for
              `${notStarted.map((c) => `${groupName(c)} on chip ${c.id}`).join(', ')} ${oneNotStarted ? 'is' : 'are'} not started (nobody asked for ${oneNotStarted ? 'it' : 'them'}), so ${oneNotStarted ? 'it is' : 'they are'} not down.`
            )}{' '}
            {held.length > 0 && `${held.map((c) => `Chip ${c.id} runs ${serveFor(c, serves)?.held_by}`).join('; ')}. `}
            <code className="font-vesper-mono">tt robotics demo up</code> serves {oneNotStarted ? 'it' : 'them'}
            {heldNeeded.length > 0 && ` once chip${heldNeeded.length === 1 ? '' : 's'} ${heldNeeded.map((c) => c.id).join(', ')} ${heldNeeded.length === 1 ? 'is' : 'are'} free`}; the
            Robotics pages (Models, Train, Datasets) do not need {oneNotStarted ? 'it' : 'them'}.
          </Admonition>
        )}
        {optionalOff.length > 0 && (
          <Admonition variant="info" subtle className="mx-auto w-full max-w-3xl" data-testid="box-optional">
            {optionalOff.map((c) => `${groupName(c)} on chip ${c.id} is ${['booting', 'starting'].includes(stateOf(c)) ? 'booting' : 'not serving'}`).join(', ')}. {optionalOff.length === 1 ? 'It is' : 'They are'} optional:
            skills, lessons and your own policies work without {optionalOff.length === 1 ? 'it' : 'them'}; only the{' '}
            {optionalOff.some((c) => groupName(c) === 'GR00T') ? 'GR00T baseline waits' : 'steps that need them wait'}.
          </Admonition>
        )}
        {booting.length > 0 && (
          <Admonition variant="warning" subtle className="mx-auto w-full max-w-3xl" data-testid="box-booting">
            {booting.map((c) => `${groupName(c)} on chip ${c.id}`).join(', ')} {booting.length === 1 ? 'is' : 'are'} booting: the container runs, the models do not answer yet.
            Steps that need {booting.length === 1 ? 'it' : 'them'} wait until {booting.length === 1 ? 'it does' : 'they do'}.
          </Admonition>
        )}
        {starting.length > 0 && (
          <Admonition variant="warning" subtle className="mx-auto w-full max-w-3xl">
            {starting.map((c) => `${groupName(c)} on chip ${c.id}`).join(', ')} {starting.length === 1 ? 'is' : 'are'} starting: some of its models answer, some not yet.
          </Admonition>
        )}
        {badDevices.length > 0 && (
          <Admonition variant="danger" className="mx-auto w-full max-w-3xl">
            {badDevices.map((d) => `chip ${d.index}`).join(', ')} report{badDevices.length === 1 ? 's' : ''} a bad state. Run <code className="font-vesper-mono">tt device status</code>; resets belong to the box owner.
          </Admonition>
        )}

        <div className="flex flex-wrap justify-center gap-x-vesper-12 gap-y-vesper-12" data-testid="board">
          {!data && !box.isError && [0, 1].map((i) => <Skeleton key={i} width={528} height={420} className="rounded-vesper-4" />)}
          {cards.map((card, i) => (
            <CardGroup key={card.name} index={i} board={card.type} chips={card.chips} devices={devices} serves={serves} />
          ))}
        </div>

        {chips.length > 0 && (
          <section className="mx-auto flex w-full max-w-tt-robotics-column-wide flex-col gap-vesper-4" aria-labelledby="box-models">
            <Typography as="h2" id="box-models" variant="heading-xs">
              Models
            </Typography>
            <ModelsTable chips={chips} serves={serves} onLogs={(model, chip) => setLogsFor({ model, chip })} />
          </section>
        )}

        <section className="mx-auto flex w-full max-w-tt-robotics-column flex-col gap-vesper-4" aria-labelledby="box-serve" data-testid="serve-steps">
          <div className="flex flex-col gap-vesper-1">
            <Typography as="h2" id="box-serve" variant="heading-xs">
              Setup and serving
            </Typography>
            <Typography variant="copy-sm" className="text-vesper-text-secondary">
              Each group serves through tt on its own chip. These are the commands <code className="font-vesper-mono">tt robotics demo up</code> runs; run one
              yourself to bring a group back.
            </Typography>
          </div>
          {pipeline.isLoading && [0, 1, 2].map((i) => <Skeleton key={i} height={120} className="rounded-vesper-2" />)}
          {(pipeline.data ?? []).map((step, i) => (
            <PipelineStepPanel
              key={`${step.key}-${step.group ?? i}`}
              step={step}
              index={i + 1}
              skillId={null}
              statusLabels={step.key === 'serve' ? serveLabels(step) : undefined}
              summary={step.optional ? `${step.description} Optional: TT-Robotics runs without it.` : step.description}
              menu={step.cancel_command ? [{ text: 'Copy stop command', onSelect: () => void copyCommand(step.cancel_command!, 'stop command') }] : []}
            />
          ))}
        </section>
      </div>

      <Modal
        open={logsFor !== null}
        onOpenChange={(open) => !open && setLogsFor(null)}
        title={logsFor ? `${logsFor.model.name} logs` : 'Logs'}
        description="A model's log lives in its container. Follow it in a terminal on the box:"
        width={640}
        closeOnClickOutside
      >
        {logsCommand ? <CommandBlock command={logsCommand} label="Logs command" /> : <CommandBlock command="tt model ps" label="Command" note="Lists the running models and their names." />}
      </Modal>
    </div>
  )
}
