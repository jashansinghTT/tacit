// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import { ApiError } from './api/client'
import { ageLabel, alsoStops, chipsLabel, notInThisBuild, runningById, stopsWith, toLogLines, type RunningModel } from './robotics'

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

  it("a stop of a bundle's unnamed instance also takes the other instances it names, one row per container", () => {
    const xvla = { model: 'changh95/xvla-base-p150', bundle: 'changh95/xvla-base-p150' }
    const all = [
      model('xvla-base-p150', { ...xvla, also_stops: ['rf-e2e-other', 'pair'] }),
      model('rf-e2e-other', { ...xvla, instance: 'rf-e2e-other', chips: [1] }),
      model('a', { group: 'pair', container: 'c-pair' }),
      model('b', { group: 'pair', container: 'c-pair' }),
      model('llm'),
    ]
    expect(alsoStops(all[0], all).map((m) => m.group ?? m.name)).toEqual(['rf-e2e-other', 'pair'])
    expect(alsoStops(all[1], all)).toEqual([])
  })

  it('says how old the catalog rows are', () => {
    expect(ageLabel(null)).toBeNull()
    expect(ageLabel(12.4)).toBe('12 s')
    expect(ageLabel(600)).toBe('10 min')
    expect(ageLabel(3 * 3600 + 120)).toBe('3 h')
  })

  it('finds what runs by bundle id; a co-host bundle by its first member', () => {
    // as core's status rows: a member's model is its own name, its bundle the co-host's (core slice 4)
    const speech = { group: 'speech', bundle: 'jashansinghTT/cohost-speech-blackhole' }
    const m = runningById([
      model('gr00t', { model: 'changh95/GR00T-N1.7-3B-p150', bundle: 'changh95/GR00T-N1.7-3B-p150' }),
      model('whisper', { model: 'Whisper large-v3', ...speech }),
      model('s2pro', { model: 'S2 Pro', ...speech }),
      // an older build's row has no bundle: its model is the id
      model('xvla', { model: 'changh95/xvla-base-p150' }),
    ])
    expect(m.get('changh95/GR00T-N1.7-3B-p150')?.name).toBe('gr00t')
    expect(m.get('jashansinghTT/cohost-speech-blackhole')?.name).toBe('whisper')
    expect(m.has('Whisper large-v3')).toBe(false)
    expect(m.get('changh95/xvla-base-p150')?.name).toBe('xvla')
  })

  it('tells an endpoint this build lacks from a real not-found', () => {
    // the backend's catch-all: GET of an unknown /api path is a 404 naming the path, a POST is a 405
    expect(notInThisBuild(new ApiError(404, 'not_found', '/api/robotics/status'))).toBe(true)
    expect(notInThisBuild(new ApiError(405, 'bad_request', 'Method Not Allowed'))).toBe(true)
    expect(notInThisBuild(new ApiError(404, 'not_found', 'nothing called gr00t runs here'))).toBe(false)
    expect(notInThisBuild(new ApiError(502, 'catalog_unavailable', 'tt failed'))).toBe(false)
    expect(notInThisBuild(new Error('/api/x'))).toBe(false)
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
