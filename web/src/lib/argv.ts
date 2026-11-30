/**
 * Shell quoting that matches Python's `shlex.quote`, so a command previewed here reads exactly like
 * the one the backend renders with `shlex.join` (CONTRACT 2c). The UI never builds a command from
 * scratch: it shows the backend's `command`, and only previews edits to it.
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

export interface FlagEdit {
  flag: string
  /** `true` adds a bare flag, `false` or `null` removes it; anything else is the flag's value. */
  value: string | number | boolean | null
}

/**
 * The backend's argv with edited flags applied: a flag already there gets its new value (or is
 * removed), a new one is appended. Positionals and other flags are left alone.
 */
export function applyFlags(argv: readonly string[], edits: readonly FlagEdit[]): string[] {
  let out = [...argv]
  for (const { flag, value } of edits) {
    const at = out.findIndex((a) => a === flag || a.startsWith(`${flag}=`))
    const hasValue = at >= 0 && !out[at].includes('=') && at + 1 < out.length && !out[at + 1].startsWith('--')
    if (value === false || value === null) {
      if (at >= 0) out = [...out.slice(0, at), ...out.slice(at + (hasValue ? 2 : 1))]
      continue
    }
    if (value === true) {
      if (at < 0) out.push(flag)
      continue
    }
    if (at < 0) out.push(flag, String(value))
    else if (out[at].includes('=')) out[at] = `${flag}=${value}`
    else if (hasValue) out[at + 1] = String(value)
    else out = [...out.slice(0, at + 1), String(value), ...out.slice(at + 1)]
  }
  return out
}
