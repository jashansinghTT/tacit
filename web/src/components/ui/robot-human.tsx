"use client"

import { useReducedMotion } from 'framer-motion'

// AsciiArt — "Robot + Human", made with the 21st ASCII editor and baked
// to its exact rendered output (looping video + poster). Zero dependencies:
// one <video> that fills its parent. Drop it behind or inside your content:
// <div className="relative h-96"><AsciiArt className="absolute inset-0" /></div>
// Remix the source recipe (styles, animation, palette) in the editor:
// https://21st.dev/community/ascii/editor?from=25c92651-8670-4900-9f54-3f80dec789cb
// Served from public/art (copies of the 21st assets) so the box works offline.
export function AsciiArt({ className }: { className?: string }) {
  const still = useReducedMotion()
  const style = { display: 'block', width: '100%', height: '100%', objectFit: 'cover' } as const
  if (still) {
    return <img className={className} src="/art/robot-human-poster.webp" alt="Robot + Human, ASCII art" style={style} />
  }
  return (
    <video
      className={className}
      src="/art/robot-human.mp4"
      poster="/art/robot-human-poster.webp"
      autoPlay
      loop
      muted
      playsInline
      aria-label="Robot + Human — animated ASCII art"
      style={style}
    />
  )
}
