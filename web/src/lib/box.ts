// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { qk } from '@/lib/api/queries'
import type { BoxChip, BoxStatus, PipelineStep } from '@/lib/api/types'

/** The shell's view of the box: polled every 10 s, shared with the Box page (which polls every 3 s). */
export function useBoxStatus(intervalMs = 10_000) {
  return useQuery({ queryKey: qk.box, queryFn: api.box, refetchInterval: intervalMs, staleTime: 2000, retry: false })
}

export type GroupState = 'serving' | 'booting' | 'starting' | 'blocked' | 'down' | 'off' | 'idle' | 'not_started'

/** A model group's display name: the chip's role in the recipe (CONTRACT 6). */
export function groupName(chip: Pick<BoxChip, 'group'>): string {
  const g = chip.group.toLowerCase()
  if (g.includes('vision')) return 'Vision'
  if (g.includes('speech')) return 'Speech'
  if (g.includes('gr00t')) return 'GR00T'
  if (g.includes('gpt') || g.includes('llm') || g.includes('oss')) return 'LLM'
  return chip.group
}

/** The serve step of a chip's group (it carries the board's state and whether the group is optional). */
export function serveFor(chip: Pick<BoxChip, 'id' | 'group'>, serves: PipelineStep[] | undefined): PipelineStep | undefined {
  return serves?.find((s) => s.key === 'serve' && (s.runs_on === `chip:${chip.id}` || s.group === chip.group))
}

/** Whether anyone asked for the chip's group (`demo up`, or `serve --stack`); backends before tacit#9 do not say: asked. */
export function groupRequested(chip: Pick<BoxChip, 'requested'>, serve?: PipelineStep): boolean {
  return serve?.requested ?? chip.requested ?? true
}

/** The board's word when the app has it (ready, booting, blocked, absent), else what the models say. */
export function groupState(chip: BoxChip, serve?: PipelineStep): GroupState {
  // a group nobody asked for (the reference app's models were never started) is not started, not down or blocked (tacit#9)
  const requested = groupRequested(chip, serve)
  switch (serve?.state) {
    case 'ready':
      return 'serving'
    case 'booting':
      return 'booting'
    case 'blocked':
      return requested ? 'blocked' : 'not_started'
    case 'absent':
      // an optional group that is not served is off, not down (DECISIONS 22)
      return !requested ? 'not_started' : serve.optional ? 'off' : 'down'
  }
  if (chip.status === 'ok') return 'serving'
  if (!requested) return 'not_started'
  if (chip.status === 'down') return 'down'
  if (chip.status === 'idle') return 'idle'
  return 'starting'
}

export const GROUP_STATE_LABEL: Record<GroupState, string> = {
  serving: 'Serving',
  booting: 'Booting',
  starting: 'Starting',
  blocked: 'Blocked',
  down: 'Down',
  off: 'Off',
  idle: 'Idle',
  not_started: 'Not started',
}

/** "booting (optional)", "down" */
export function groupStateText(chip: BoxChip, serve?: PipelineStep) {
  return `${GROUP_STATE_LABEL[groupState(chip, serve)].toLowerCase()}${serve?.optional ? ' (optional)' : ''}`
}

/** ok; degraded: only optional groups are not serving (DECISIONS 22); partial: a required one is not; idle: what was
 *  asked for serves and the rest was never started (the reference app's models are not up, tacit#9). */
export type BoxHealth = 'ok' | 'degraded' | 'partial' | 'idle' | 'offline' | 'loading'

export interface BoxSummary {
  health: BoxHealth
  healthy: number
  total: number
  /** "9/9 models", "7/9 models", "Not started", "Box offline": the models of groups nobody asked for do not count */
  label: string
  /** "P300C×2": one badge per board type, counting cards (two chips per p300c card). */
  hardware: string
  hardwareTone: 'success' | 'warning' | 'danger'
  avgTempC: number | null
  /** The groups that are not serving, in words: "GR00T booting (optional)", "Reference app's models not started" (the
   *  models, not the app: the web app that shows this note runs, tacit#9). */
  note: string | null
  /** A required group is not serving. */
  requiredDown: boolean
}

const CHIPS_PER_CARD: Record<string, number> = { p300c: 2, p300: 2 }

/** "p300c #2" → "p300c" */
export function boardType(board: string) {
  return board.replace(/\s*#\d+$/, '').toLowerCase()
}

/** The cards on the box, in order, each with its chips: by board name, else two chips per card. */
export function cardsOf(chips: BoxChip[]): { name: string; type: string; chips: BoxChip[] }[] {
  const named = chips.some((c) => c.board !== boardType(c.board))
  if (named) {
    const cards = new Map<string, BoxChip[]>()
    for (const c of chips) cards.set(c.board, [...(cards.get(c.board) ?? []), c])
    return [...cards.entries()].map(([name, cs]) => ({ name, type: boardType(name), chips: cs }))
  }
  const per = CHIPS_PER_CARD[boardType(chips[0]?.board ?? '')] ?? 2
  return Array.from({ length: Math.ceil(chips.length / per) }, (_, i) => {
    const cs = chips.slice(i * per, (i + 1) * per)
    return { name: cs[0]?.board ?? 'card', type: boardType(cs[0]?.board ?? 'card'), chips: cs }
  })
}

export function summarizeBox(box: BoxStatus | undefined, failed: boolean, serves?: PipelineStep[]): BoxSummary {
  if (!box) {
    return {
      note: null,
      requiredDown: false,
      health: failed ? 'offline' : 'loading',
      healthy: 0,
      total: 0,
      label: failed ? 'Box offline' : 'Checking box',
      hardware: '---',
      hardwareTone: failed ? 'danger' : 'warning',
      avgTempC: null,
    }
  }
  const stateOf = (c: BoxChip) => groupState(c, serveFor(c, serves))
  const notStarted = box.chips.filter((c) => stateOf(c) === 'not_started')
  const asked = box.chips.filter((c) => stateOf(c) !== 'not_started')
  // the models of groups nobody asked for are not counted: "0/9 models" read as an outage (tacit#9)
  const askedModels = notStarted.length ? asked.flatMap((c) => c.models) : null
  const total = askedModels ? askedModels.length : box.totals.models
  const healthy = askedModels ? askedModels.filter((m) => m.healthy).length : box.totals.healthy
  // the app names boards "p300c #1", "p300c #2"; older payloads just "p300c" (two chips per card)
  const byType = new Map<string, Set<string>>()
  const chipsOfType = new Map<string, number>()
  for (const c of box.chips) {
    const type = boardType(c.board)
    if (!byType.has(type)) byType.set(type, new Set())
    if (c.board !== type) byType.get(type)!.add(c.board)
    chipsOfType.set(type, (chipsOfType.get(type) ?? 0) + 1)
  }
  const hardware =
    [...byType.entries()].map(([type, named]) => `${type.toUpperCase()}×${named.size || Math.ceil((chipsOfType.get(type) ?? 0) / (CHIPS_PER_CARD[type] ?? 1))}`).join(' ') || '---'
  const temps = (box.devices ?? []).map((d) => d.temperature_c).filter((t): t is number => typeof t === 'number')
  const devicesBad = (box.devices ?? []).some((d) => d.dram_status && d.dram_status !== 'ok')
  const notServing = asked.filter((c) => stateOf(c) !== 'serving')
  const requiredDown = notServing.some((c) => !serveFor(c, serves)?.optional)
  const health: BoxHealth =
    notServing.length === 0 && healthy === total ? (notStarted.length ? 'idle' : 'ok') : requiredDown || notServing.length === 0 ? 'partial' : 'degraded'
  const notes = notServing.map((c) => `${groupName(c)} ${groupStateText(c, serveFor(c, serves))}`)
  if (notStarted.length) notes.push(asked.length ? `${notStarted.map(groupName).join(', ')} not started` : "Reference app's models not started")
  return {
    health,
    requiredDown: requiredDown || (notServing.length === 0 && healthy < total),
    note: notes.length ? notes.join(', ') : null,
    healthy,
    total,
    label: total || !notStarted.length ? `${healthy}/${total} models` : 'Not started',
    hardware,
    hardwareTone: devicesBad ? 'danger' : health === 'ok' || health === 'idle' ? 'success' : 'warning',
    avgTempC: temps.length ? Math.round((temps.reduce((a, b) => a + b, 0) / temps.length) * 10) / 10 : null,
  }
}
