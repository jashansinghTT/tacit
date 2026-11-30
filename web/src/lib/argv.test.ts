import { describe, expect, it } from 'vitest'
import { applyFlags, formatArgv, shellQuote } from './argv'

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
    expect(formatArgv(['tt', 'tacit', 'skill', 'ingest', 'my clip.mp4', '--title', 'Check candle jars'])).toBe(
      "tt tacit skill ingest 'my clip.mp4' --title 'Check candle jars'",
    )
  })
})

describe('applyFlags', () => {
  const base = ['tt', 'tacit', 'train', 'ds_8k2m', '--steps', '20000', '--seeds', '3']

  it('replaces the value of a flag that is there', () => {
    expect(applyFlags(base, [{ flag: '--steps', value: 5000 }])).toEqual(['tt', 'tacit', 'train', 'ds_8k2m', '--steps', '5000', '--seeds', '3'])
  })

  it('appends a flag that is not there', () => {
    expect(applyFlags(base, [{ flag: '--preset', value: 'quick' }])).toEqual([...base, '--preset', 'quick'])
  })

  it('adds and removes bare flags', () => {
    const on = applyFlags(base, [{ flag: '--dagger', value: true }])
    expect(on).toEqual([...base, '--dagger'])
    expect(applyFlags(on, [{ flag: '--dagger', value: false }])).toEqual(base)
  })

  it('removes a flag and its value', () => {
    expect(applyFlags(base, [{ flag: '--seeds', value: null }])).toEqual(['tt', 'tacit', 'train', 'ds_8k2m', '--steps', '20000'])
  })

  it('handles --flag=value', () => {
    expect(applyFlags(['tt', 'x', '--port=21031'], [{ flag: '--port', value: 21032 }])).toEqual(['tt', 'x', '--port=21032'])
  })

  it('leaves the input untouched', () => {
    const argv = [...base]
    applyFlags(argv, [{ flag: '--steps', value: 1 }])
    expect(argv).toEqual(base)
  })
})
