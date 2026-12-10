// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import { ageLabel, chipsLabel, runningById, stopsWith, toLogLines, type RunningModel } from './robotics'

const model = (name: string, extra: Partial<RunningModel> = {}): RunningModel => ({
  name,
  model: `org/${name}`,
  role: 'perception',
  group: null,
  chips: [0],
  endpoint: null,
  health: 'ready',
  uptime_s: 1,
  container: `c-${name}`,
  stack: null,
  started_by: 'tt-robotics',
  commands: {},
  ...extra,
})

describe('robotics display helpers', () => {
  it('names chips the way the CLI does, and a CPU server as CPU', () => {
    expect(chipsLabel([])).toBe('CPU')
    expect(chipsLabel([3])).toBe('chip 3')
    expect(chipsLabel([1, 0])).toBe('chips 0-1')
    expect(chipsLabel([0, 2])).toBe('chips 0, 2')
  })

  it('a stop takes down the other members of the same co-host container, and nothing else', () => {
    const vision = { group: 'vision', container: 'tt-model-cohost-vision-default' }
    const all = [model('hamer', vision), model('gaze', vision), model('llm'), model('whisper', { group: 'speech', container: 'speech' })]
    expect(stopsWith(all[0], all).map((m) => m.name)).toEqual(['gaze'])
    expect(stopsWith(all[2], all)).toEqual([])
  })

  it('says how old the catalog rows are', () => {
    expect(ageLabel(null)).toBeNull()
    expect(ageLabel(12.4)).toBe('12 s')
    expect(ageLabel(600)).toBe('10 min')
    expect(ageLabel(3 * 3600 + 120)).toBe('3 h')
  })

  it('finds what runs by bundle id', () => {
    const m = runningById([model('gr00t', { model: 'changh95/GR00T-N1.7-3B-p150' })])
    expect(m.get('changh95/GR00T-N1.7-3B-p150')?.name).toBe('gr00t')
  })

  it('reads a container log without inventing levels or times, and marks errors and warnings', () => {
    const lines = toLogLines(['INFO:     Started server', 'Traceback (most recent call last):', 'WARNING: slow', { text: 'x', level: 'debug', t: 5 }])
    expect(lines.map((l) => [l.n, l.level, l.t])).toEqual([
      [1, '', 0],
      [2, 'error', 0],
      [3, 'warn', 0],
      [4, 'debug', 5],
    ])
  })
})
