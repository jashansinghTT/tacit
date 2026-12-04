// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

/** How a copy went: through the Clipboard API, the execCommand fallback, or only selected on screen. */
export type CopyResult = 'clipboard' | 'fallback' | 'selected' | 'failed'

/**
 * Copies text, also on a plain-HTTP LAN address (design brief 10.5). `navigator.clipboard` exists
 * only in a secure context, so `http://<box>:8710` needs the old hidden-textarea fallback; when
 * both fail, the text in `selectEl` is selected so the user can press Ctrl+C.
 */
export async function copyText(text: string, selectEl?: HTMLElement | null): Promise<CopyResult> {
  if (typeof window !== 'undefined' && window.isSecureContext && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text)
      return 'clipboard'
    } catch {
      /* denied or not focused: try the fallback */
    }
  }
  if (copyWithTextarea(text)) return 'fallback'
  if (selectEl && selectContents(selectEl)) return 'selected'
  return 'failed'
}

function copyWithTextarea(text: string): boolean {
  const ta = document.createElement('textarea')
  ta.value = text
  ta.setAttribute('readonly', '')
  // off screen, but focusable and selectable; 16px so iOS does not zoom
  ta.style.cssText = 'position:fixed;top:0;left:-9999px;opacity:0;font-size:16px;'
  const active = document.activeElement as HTMLElement | null
  document.body.appendChild(ta)
  try {
    ta.select()
    ta.setSelectionRange(0, text.length)
    return document.execCommand('copy')
  } catch {
    return false
  } finally {
    ta.remove()
    active?.focus?.()
  }
}

function selectContents(el: HTMLElement): boolean {
  const sel = window.getSelection()
  if (!sel) return false
  const range = document.createRange()
  range.selectNodeContents(el)
  sel.removeAllRanges()
  sel.addRange(range)
  return true
}
