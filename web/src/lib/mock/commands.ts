// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode only: a port of the backend's `tt-robotics.commands` (CONTRACT 2c), so the fake backend renders
// commands with the same rules as the real one. The UI itself never builds a command string.
import { formatArgv } from '../argv'

export interface Rendered {
  command: string
  argv: string[]
}

type Opt = string | number | boolean | null | undefined | (string | number)[]

const value = (v: string | number) => (typeof v === 'number' && Number.isInteger(v) ? String(v) : String(v))

function argvOf(words: string[], args: (string | number | null | undefined)[], opts: Record<string, Opt>): string[] {
  const argv = [...words, ...args.filter((a): a is string | number => a != null).map(value)]
  for (const [name, v] of Object.entries(opts)) {
    if (v == null || v === false) continue
    const flag = `--${name.replace(/_/g, '-')}`
    if (v === true) argv.push(flag)
    else if (Array.isArray(v)) argv.push(flag, v.map(value).join(','))
    else argv.push(flag, value(v))
  }
  return argv
}

const out = (argv: string[]): Rendered => ({ command: formatArgv(argv), argv })

/** `tt robotics demo <verb> <args> <--opts>`: a verb of the reference app (v3 D3) */
export function render(verb: string, args: (string | number | null | undefined)[] = [], opts: Record<string, Opt> = {}): Rendered {
  return out(argvOf(['tt', 'robotics', 'demo', ...verb.split(' ')], args, opts))
}

/** `tt robotics <verb> <args> <--opts>` (v3 D11: what the commands renderer writes for the Robotics section). */
export function renderRobotics(verb: string, args: (string | number | null | undefined)[] = [], opts: Record<string, Opt> = {}): Rendered {
  return out(argvOf(['tt', 'robotics', ...verb.split(' ')], args, opts))
}

/** `tt robotics <verb> <args> <--opts>` (v3 D11: what the commands renderer writes for the Robotics section). */
export function renderRobotics(verb: string, args: (string | number | null | undefined)[] = [], opts: Record<string, Opt> = {}): Rendered {
  return out(argvOf(['tt', 'robotics', ...verb.split(' ')], args, opts))
}

/** Any other `tt` command (`tt serve …`, `tt model logs …`). */
export function renderTt(args: (string | number)[], opts: Record<string, Opt> = {}): Rendered {
  return out(argvOf(['tt'], args, opts))
}

export const logsCommand = (jobId: string, follow = true) => renderRobotics('logs', [jobId], { follow }).command
export const cancelCommand = (jobId: string) => render('cancel', [jobId]).command
