import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { qk } from '@/lib/api/queries'
import type { BoxChip, BoxStatus } from '@/lib/api/types'

/** The shell's view of the box: polled every 10 s, shared with the Box page (which polls every 3 s). */
export function useBoxStatus(intervalMs = 10_000) {
  return useQuery({ queryKey: qk.box, queryFn: api.box, refetchInterval: intervalMs, staleTime: 2000, retry: false })
}

export type GroupState = 'serving' | 'starting' | 'down' | 'idle'

/** A model group's display name: the chip's role in the recipe (CONTRACT 6). */
export function groupName(chip: Pick<BoxChip, 'group'>): string {
  const g = chip.group.toLowerCase()
  if (g.includes('vision')) return 'Vision'
  if (g.includes('speech')) return 'Speech'
  if (g.includes('gr00t')) return 'GR00T'
  if (g.includes('gpt') || g.includes('llm') || g.includes('oss')) return 'LLM'
  return chip.group
}

export function groupState(chip: BoxChip): GroupState {
  if (chip.status === 'ok') return 'serving'
  if (chip.status === 'down') return 'down'
  if (chip.status === 'idle') return 'idle'
  return 'starting'
}

export const GROUP_STATE_LABEL: Record<GroupState, string> = { serving: 'Serving', starting: 'Starting', down: 'Down', idle: 'Idle' }

export type BoxHealth = 'ok' | 'partial' | 'offline' | 'loading'

export interface BoxSummary {
  health: BoxHealth
  healthy: number
  total: number
  /** "9/9 models", "7/9 models", "Box offline" */
  label: string
  /** "P300C×2": one badge per board type, counting cards (two chips per p300c card). */
  hardware: string
  hardwareTone: 'success' | 'warning' | 'danger'
  avgTempC: number | null
}

const CHIPS_PER_CARD: Record<string, number> = { p300c: 2, p300: 2 }

export function summarizeBox(box: BoxStatus | undefined, failed: boolean): BoxSummary {
  if (!box) {
    return {
      health: failed ? 'offline' : 'loading',
      healthy: 0,
      total: 0,
      label: failed ? 'Box offline' : 'Checking box',
      hardware: '---',
      hardwareTone: failed ? 'danger' : 'warning',
      avgTempC: null,
    }
  }
  const total = box.totals.models
  const healthy = box.totals.healthy
  const boards = new Map<string, number>()
  for (const c of box.chips) boards.set(c.board, (boards.get(c.board) ?? 0) + 1)
  const hardware = [...boards.entries()].map(([b, n]) => `${b.toUpperCase()}×${Math.ceil(n / (CHIPS_PER_CARD[b.toLowerCase()] ?? 1))}`).join(' ') || '---'
  const temps = (box.devices ?? []).map((d) => d.temperature_c).filter((t): t is number => typeof t === 'number')
  const devicesBad = (box.devices ?? []).some((d) => d.dram_status && d.dram_status !== 'ok')
  const health: BoxHealth = total > 0 && healthy === total ? 'ok' : 'partial'
  return {
    health,
    healthy,
    total,
    label: `${healthy}/${total} models`,
    hardware,
    hardwareTone: devicesBad ? 'danger' : health === 'ok' ? 'success' : 'warning',
    avgTempC: temps.length ? Math.round((temps.reduce((a, b) => a + b, 0) / temps.length) * 10) / 10 : null,
  }
}
