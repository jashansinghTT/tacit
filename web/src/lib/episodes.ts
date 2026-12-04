// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

/** One evaluation episode, a row of the eval's `episodes.csv` (docs/API.md "Robot v2"). */
export interface Episode {
  split: string
  /** `target` (the policy evaluated) or `baseline`. */
  arm: string
  seed: number
  success: boolean
  steps: number | null
  seconds: number | null
  tasks_done: number | null
  regrasps: number | null
  category: string | null
  reason: string | null
}

/** CSV rows (RFC 4180: quoted fields, doubled quotes, commas and newlines inside quotes). */
export function parseCsv(text: string): string[][] {
  const rows: string[][] = []
  let row: string[] = []
  let field = ''
  let quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') {
        field += '"'
        i++
      } else if (c === '"') quoted = false
      else field += c
    } else if (c === '"') quoted = true
    else if (c === ',') {
      row.push(field)
      field = ''
    } else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++
      row.push(field)
      rows.push(row)
      row = []
      field = ''
    } else field += c
  }
  if (field !== '' || row.length) {
    row.push(field)
    rows.push(row)
  }
  return rows.filter((r) => r.length > 1 || r[0] !== '')
}

const num = (v: string | undefined) => (v == null || v === '' || Number.isNaN(Number(v)) ? null : Number(v))

/** The episodes in `episodes.csv`, by its header (columns it does not have are null). */
export function parseEpisodes(text: string): Episode[] {
  const [head, ...rows] = parseCsv(text)
  if (!head) return []
  const col = (name: string) => head.indexOf(name)
  const at = (r: string[], name: string) => {
    const i = col(name)
    return i >= 0 ? r[i] : undefined
  }
  return rows.map((r) => ({
    split: at(r, 'split') ?? '',
    arm: at(r, 'arm') ?? 'target',
    seed: num(at(r, 'seed')) ?? 0,
    success: /^(true|1)$/i.test(at(r, 'success') ?? ''),
    steps: num(at(r, 'steps')),
    seconds: num(at(r, 'seconds')),
    tasks_done: num(at(r, 'tasks_done')),
    regrasps: num(at(r, 'regrasps')),
    category: at(r, 'category') || null,
    reason: at(r, 'reason') || null,
  }))
}
