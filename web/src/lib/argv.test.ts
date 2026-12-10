// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import { formatArgv, shellQuote } from './argv'

describe('shellQuote (Python shlex.quote)', () => {
  it.each([
    ['tt', 'tt'],
    ['--device-id', '--device-id'],
    ['ds_8k2m', 'ds_8k2m'],
    ['~/videos/clip.mp4', "'~/videos/clip.mp4'"],
    ['Kit bracket set', "'Kit bracket set'"],
    ["Maria's way", `'Maria'"'"'s way'`],
    ['', "''"],
    ['a=b,c:d@e%f+g', 'a=b,c:d@e%f+g'],
    ['$HOME', "'$HOME'"],
    ['test-id,test-ood', 'test-id,test-ood'],
  ])('%s → %s', (input, out) => {
    expect(shellQuote(input)).toBe(out)
  })
})

describe('formatArgv', () => {
  it('joins like shlex.join', () => {
    expect(formatArgv(['tt', 'robotics', 'demo', 'skill', 'ingest', 'my clip.mp4', '--title', 'Check candle jars'])).toBe(
      "tt robotics demo skill ingest 'my clip.mp4' --title 'Check candle jars'",
    )
  })
})
