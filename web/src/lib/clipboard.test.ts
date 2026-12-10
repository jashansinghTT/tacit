// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, describe, expect, it, vi } from 'vitest'
import { copyText } from './clipboard'

function setSecure(secure: boolean) {
  Object.defineProperty(window, 'isSecureContext', { value: secure, configurable: true })
}

function setClipboard(writeText: ((t: string) => Promise<void>) | undefined) {
  Object.defineProperty(navigator, 'clipboard', { value: writeText ? { writeText } : undefined, configurable: true })
}

describe('copyText', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    document.body.innerHTML = ''
  })

  it('uses the Clipboard API in a secure context', async () => {
    setSecure(true)
    const writeText = vi.fn().mockResolvedValue(undefined)
    setClipboard(writeText)
    const exec = vi.fn().mockReturnValue(true)
    document.execCommand = exec
    await expect(copyText('tt robotics status')).resolves.toBe('clipboard')
    expect(writeText).toHaveBeenCalledWith('tt robotics status')
    expect(exec).not.toHaveBeenCalled()
  })

  it('falls back to a hidden textarea on plain HTTP (no navigator.clipboard)', async () => {
    setSecure(false)
    setClipboard(undefined)
    let copied = ''
    document.execCommand = vi.fn((cmd: string) => {
      const ta = document.querySelector('textarea')
      copied = cmd === 'copy' && ta ? ta.value.slice(ta.selectionStart, ta.selectionEnd) : ''
      return true
    })
    await expect(copyText("tt robotics demo skill ingest 'my clip.mp4'")).resolves.toBe('fallback')
    expect(copied).toBe("tt robotics demo skill ingest 'my clip.mp4'")
    // the textarea is gone again
    expect(document.querySelector('textarea')).toBeNull()
  })

  it('falls back when the Clipboard API rejects', async () => {
    setSecure(true)
    setClipboard(vi.fn().mockRejectedValue(new Error('denied')))
    document.execCommand = vi.fn().mockReturnValue(true)
    await expect(copyText('x')).resolves.toBe('fallback')
  })

  it('selects the text on screen when nothing can copy', async () => {
    setSecure(false)
    setClipboard(undefined)
    document.execCommand = vi.fn().mockReturnValue(false)
    const code = document.createElement('code')
    code.textContent = 'tt model ps'
    document.body.appendChild(code)
    await expect(copyText('tt model ps', code)).resolves.toBe('selected')
    expect(window.getSelection()?.toString()).toBe('tt model ps')
  })

  it('reports failure when there is nothing to select', async () => {
    setSecure(false)
    setClipboard(undefined)
    document.execCommand = vi.fn(() => {
      throw new Error('not supported')
    })
    await expect(copyText('x')).resolves.toBe('failed')
  })

  it('gives focus back to the copy button after the fallback', async () => {
    setSecure(false)
    setClipboard(undefined)
    document.execCommand = vi.fn().mockReturnValue(true)
    const button = document.createElement('button')
    document.body.appendChild(button)
    button.focus()
    await copyText('x')
    expect(document.activeElement).toBe(button)
  })
})
