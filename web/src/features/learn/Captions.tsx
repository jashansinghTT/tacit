// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useMemo, useRef } from 'react'
import { cn } from '@/lib/cn'
import { narrationAudio, useNarration } from './narration'

/**
 * Captions for the narration, over the video (always the dark media surface, so the colours are
 * the static ones). Words light up as the line plays, timed by the audio's progress since the
 * speech model gives no word timings, so the trainee can read along.
 */
export function Captions({ className }: { className?: string }) {
  const line = useNarration((s) => s.line)
  const status = useNarration((s) => s.status)
  const words = useMemo(() => (line ? line.text.split(/\s+/).filter(Boolean) : []), [line])
  const refs = useRef<(HTMLSpanElement | null)[]>([])
  const visible = Boolean(line) && (status === 'loading' || status === 'playing' || status === 'paused' || status === 'blocked')

  useEffect(() => {
    if (!visible) return
    let raf = 0
    // Weight each word by its length so long words take longer, as they do when spoken.
    const weights = words.map((w) => w.length + 2)
    const total = weights.reduce((a, b) => a + b, 0) || 1
    const tick = () => {
      raf = requestAnimationFrame(tick)
      const a = narrationAudio()
      const loading = useNarration.getState().status === 'loading'
      const p = !loading && a && a.duration ? a.currentTime / a.duration : 0
      let acc = 0
      for (let i = 0; i < words.length; i++) {
        const span = refs.current[i]
        if (span) span.dataset.on = acc / total <= p ? '1' : '0'
        acc += weights[i]
      }
    }
    tick()
    return () => cancelAnimationFrame(raf)
  }, [visible, words])

  return (
    <div className={cn('flex min-h-[4.25rem] items-center justify-center border-t border-vesper-static-white/10 bg-tt-robotics-media px-vesper-6 py-vesper-3', className)} data-testid="captions">
      {visible && line && (
        <p key={line.key} lang={line.lang} className="max-w-[44rem] text-center font-vesper-sans text-[0.9375rem] leading-vesper-normal text-pretty">
          {status === 'loading' && (
            <span className="mb-vesper-1 block font-vesper-mono text-[0.6875rem] tracking-wide text-vesper-static-white/70 uppercase" data-testid="captions-voicing">
              Voicing on chip 1
            </span>
          )}
          {words.map((w, i) => (
            <span
              key={i}
              ref={(r) => {
                refs.current[i] = r
              }}
              data-on="0"
              className="text-vesper-static-white/60 transition-colors duration-vesper-fast data-[on='1']:text-vesper-static-white"
            >
              {w}{' '}
            </span>
          ))}
        </p>
      )}
    </div>
  )
}
