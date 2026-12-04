// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import { parseCsv, parseEpisodes } from './episodes'

describe('parseCsv', () => {
  it('splits plain rows and ignores a trailing newline', () => {
    expect(parseCsv('a,b\n1,2\n')).toEqual([
      ['a', 'b'],
      ['1', '2'],
    ])
  })

  it('reads quoted fields with commas, doubled quotes, newlines and CRLF', () => {
    expect(parseCsv('a,b\r\n"x, y","say ""hi""\nthen"\r\n')).toEqual([
      ['a', 'b'],
      ['x, y', 'say "hi"\nthen'],
    ])
  })

  it('keeps empty fields', () => {
    expect(parseCsv('a,b,c\n1,,\n')).toEqual([
      ['a', 'b', 'c'],
      ['1', '', ''],
    ])
  })
})

describe('parseEpisodes', () => {
  // the header and two rows as the app writes them (an eval on the real box)
  const csv = [
    'split,arm,seed,success,steps,seconds,tasks_done,regrasps,category,reason',
    'test_id,target,3000000,True,355,11.833,1,0,,',
    'test_id,baseline,3000006,False,540,18.0,0,2,dropped,"bracket slipped, on transfer"',
  ].join('\n')

  it('types each column', () => {
    const [ok, failed] = parseEpisodes(csv)
    expect(ok).toEqual({ split: 'test_id', arm: 'target', seed: 3000000, success: true, steps: 355, seconds: 11.833, tasks_done: 1, regrasps: 0, category: null, reason: null })
    expect(failed).toMatchObject({ arm: 'baseline', seed: 3000006, success: false, regrasps: 2, category: 'dropped', reason: 'bracket slipped, on transfer' })
  })

  it('reads columns by name, so a missing column is null', () => {
    expect(parseEpisodes('seed,success,split\n7,true,val')).toEqual([
      { split: 'val', arm: 'target', seed: 7, success: true, steps: null, seconds: null, tasks_done: null, regrasps: null, category: null, reason: null },
    ])
  })

  it('is empty for an empty file', () => {
    expect(parseEpisodes('')).toEqual([])
  })
})
