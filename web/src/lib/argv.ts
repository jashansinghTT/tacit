// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

/**
 * Shell quoting that matches Python's `shlex.quote`, as the backend's `shlex.join` does (CONTRACT 2c).
 * The UI never builds a command: it shows the backend's `command`, and edited params are previewed by
 * the backend too (DECISIONS 25). Only mock mode renders commands, through this.
 */
const UNSAFE = /[^\w@%+=:,./-]/

export function shellQuote(s: string): string {
  if (s === '') return "''"
  if (!UNSAFE.test(s)) return s
  return `'${s.replace(/'/g, `'"'"'`)}'`
}

export function formatArgv(argv: readonly string[]): string {
  return argv.map(shellQuote).join(' ')
}
