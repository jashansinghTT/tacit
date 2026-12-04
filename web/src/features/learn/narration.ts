// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { create } from 'zustand'
import { api } from '@/lib/api'

export interface NarrationLine {
  key: string
  /** The lesson's own recording of the line; when missing, the line is voiced on demand. */
  audio: string | null
  text: string
  lang?: string
}

export type NarrationStatus = 'idle' | 'loading' | 'playing' | 'paused' | 'ended' | 'blocked'

interface NarrationState {
  line: NarrationLine | null
  status: NarrationStatus
  play: (line: NarrationLine) => void
  pause: () => void
  resume: () => void
  stop: () => void
}

let el: HTMLAudioElement | null = null
let token = 0

/** The one audio element narration plays through; captions read its clock directly. */
export function narrationAudio(): HTMLAudioElement | null {
  if (typeof Audio === 'undefined') return null
  if (!el) {
    el = new Audio()
    el.preload = 'auto'
    el.addEventListener('ended', () => useNarration.setState({ status: 'ended' }))
    el.addEventListener('pause', () => {
      const s = useNarration.getState().status
      if (s === 'playing' && !el!.ended) useNarration.setState({ status: 'paused' })
    })
    el.addEventListener('play', () => useNarration.setState({ status: 'playing' }))
    el.addEventListener('error', () => {
      const s = useNarration.getState()
      if (s.line && s.status !== 'loading') useNarration.setState({ status: 'ended' })
    })
  }
  return el
}

export const useNarration = create<NarrationState>((set, get) => ({
  line: null,
  status: 'idle',
  play: (line) => {
    const a = narrationAudio()
    if (!a) return
    const mine = ++token
    const go = (src: string) => {
      if (mine !== token) return
      if (a.getAttribute('src') !== src) a.src = src
      a.currentTime = 0
      set({ status: 'playing' })
      a.play().catch((e: Error) => {
        // Autoplay without a gesture is refused; the UI offers a play button instead.
        if (mine === token) set({ status: e.name === 'NotAllowedError' ? 'blocked' : 'ended' })
      })
    }
    a.pause()
    if (line.audio) {
      set({ line, status: 'playing' })
      go(line.audio)
      return
    }
    // Not voiced yet (a new translation, or narration still being made): ask for it now.
    set({ line, status: 'loading' })
    api
      .tts(line.text, line.lang ?? 'en')
      .then((r) => {
        if (mine !== token) return
        set({ line: { ...line, audio: r.audio } })
        go(r.audio)
      })
      .catch(() => {
        if (mine === token) set({ status: 'ended' })
      })
  },
  pause: () => narrationAudio()?.pause(),
  resume: () => {
    const a = narrationAudio()
    if (!a || !get().line?.audio) return
    a.play().catch(() => set({ status: 'blocked' }))
  },
  stop: () => {
    token++
    const a = narrationAudio()
    if (a) {
      a.pause()
      a.removeAttribute('src')
      a.load()
    }
    set({ line: null, status: 'idle' })
  },
}))
