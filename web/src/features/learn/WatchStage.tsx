import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { Pause, Play } from 'lucide-react'
import { Button } from '@tenstorrent/vesper/button'
import { Chip } from '@tenstorrent/vesper/chip'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { Slider } from '@tenstorrent/vesper/slider'
import { Switch } from '@tenstorrent/vesper/switch'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Typography } from '@tenstorrent/vesper/typography'
import { usePointcloud, useTwin } from '@/lib/api/queries'
import type { LessonStep } from '@/lib/api/learn'
import { fmtDuration } from '@/lib/format'
import { ALL_LAYERS, type OverlayLayers } from '@/components/overlay/draw'
import { useSampleCredit } from '@/components/media/Credit'
import type { Skill } from '@/lib/api'
import { Captions } from './Captions'
import { useLessonCtx } from './context'
import { useNarration, type NarrationLine } from './narration'
import { StepVideo } from './StepVideo'
import { useLesson } from './store'

// three.js loads only when the trainee turns the 3D view on (design brief 8.2: lazy, off by default).
const TwinViewer = lazy(() => import('@/components/skill/TwinViewer').then((m) => ({ default: m.TwinViewer })))

const ADVANCE_SECONDS = 4

const SPEEDS: { rate: number; label: string }[] = [
  { rate: 0.25, label: '0.25×' },
  { rate: 0.5, label: '0.5×' },
  { rate: 1, label: '1×' },
]

const LAYERS: { key: keyof OverlayLayers; label: string }[] = [
  { key: 'hands', label: 'Hands' },
  { key: 'gaze', label: 'Gaze' },
  { key: 'objects', label: 'Parts' },
  { key: 'pose', label: 'Body' },
]

export function introLine(lesson: { intro_audio: string | null; intro_text: string; lang: string }): NarrationLine {
  return { key: 'intro', audio: lesson.intro_audio, text: lesson.intro_text, lang: lesson.lang }
}

export function stepLine(step: LessonStep, lang: string): NarrationLine {
  return { key: step.id, audio: step.narration_audio, text: step.narration_text ?? step.instruction, lang }
}

/** Keeps narration in step with the lesson: the intro once, then each step's line as it opens. */
function useNarrationDirector(active: boolean) {
  const { lesson, step, pb } = useLessonCtx()
  const narrate = useLesson((s) => s.narrate)
  const play = useNarration((s) => s.play)
  const stop = useNarration((s) => s.stop)
  const line = useNarration((s) => s.line)
  const status = useNarration((s) => s.status)
  const introPlayed = useRef(false)

  useEffect(() => {
    if (!active || !narrate) {
      stop()
      return
    }
    if (!introPlayed.current && step.index === 1 && lesson.intro_text) {
      introPlayed.current = true
      play(introLine(lesson))
      return
    }
    introPlayed.current = true
    play(stepLine(step, lesson.lang))
    // Re-run when the step, the mode, the language or the narration switch changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, narrate, step.id, lesson.lang])

  // After the intro, the first step's own line.
  useEffect(() => {
    if (active && narrate && line?.key === 'intro' && status === 'ended') play(stepLine(step, lesson.lang))
  }, [active, narrate, line, status, step, lesson.lang, play])

  // Pausing the video pauses the voice too; so does the tutor, until its answer has been spoken.
  const tutorActive = useLesson((s) => s.tutorActive)
  useEffect(() => {
    const n = useNarration.getState()
    if (!active || !n.line) return
    if ((!pb.playing || tutorActive) && n.status === 'playing') n.pause()
    else if (pb.playing && !tutorActive && n.status === 'paused') n.resume()
  }, [pb.playing, active, tutorActive])

  useEffect(() => () => useNarration.getState().stop(), [])
}

/** Counts how many times the step loop has wrapped since the step opened. */
function useLoopCount() {
  const { pb, step } = useLessonCtx()
  const [loops, setLoops] = useState(0)
  useEffect(() => {
    setLoops(0)
    let prev = pb.timeRef.current
    const id = setInterval(() => {
      const t = pb.timeRef.current
      if (t + 0.25 < prev) setLoops((l) => l + 1)
      prev = t
    }, 120)
    return () => clearInterval(id)
  }, [pb.timeRef, step.id])
  return loops
}

/** Moves on once the step has looped once and its line has been spoken, after a short count the trainee can stop. */
function useAutoAdvance(active: boolean) {
  const { step, pb } = useLessonCtx()
  const autoAdvance = useLesson((s) => s.autoAdvance)
  const narrate = useLesson((s) => s.narrate)
  const next = useLesson((s) => s.next)
  const line = useNarration((s) => s.line)
  const status = useNarration((s) => s.status)
  const tutorActive = useLesson((s) => s.tutorActive)
  const loops = useLoopCount()
  const [deadline, setDeadline] = useState<number | null>(null)
  const [skipped, setSkipped] = useState<string | null>(null)
  const [now, setNow] = useState(() => Date.now())

  const voiceDone = !narrate || status === 'blocked' || (line?.key === step.id && status === 'ended')
  const ready = active && autoAdvance && !tutorActive && pb.playing && voiceDone && loops >= 1 && skipped !== step.id

  useEffect(() => {
    if (!ready) {
      setDeadline(null)
      return
    }
    const at = Date.now() + ADVANCE_SECONDS * 1000
    setDeadline(at)
    const id = setInterval(() => {
      setNow(Date.now())
      if (Date.now() >= at) {
        clearInterval(id)
        setDeadline(null)
        next()
      }
    }, 200)
    return () => clearInterval(id)
  }, [ready, next])

  return {
    secondsLeft: deadline ? Math.max(1, Math.ceil((deadline - now) / 1000)) : null,
    cancel: () => setSkipped(step.id),
  }
}

/** "Sample footage: Name on Pexels" under a sample-based skill's video; nothing for the box's own captures. */
function FootageLine({ skill }: { skill: Skill | undefined }) {
  const c = useSampleCredit(skill?.source.kind === 'sample' ? skill.source.sample_id : null)
  if (!c) return null
  return (
    <Typography variant="copy-xs" className="text-vesper-text-tertiary" data-testid="footage-credit">
      Sample footage:{' '}
      {c.sourceUrl ? (
        <a href={c.sourceUrl} target="_blank" rel="noopener noreferrer" className="rounded-vesper-half text-vesper-text-secondary underline underline-offset-2 outline-none hover:text-vesper-text-primary focus-visible:shadow-vesper-focus-ring">
          {c.name}
          <span className="sr-only"> (opens in a new tab)</span>
        </a>
      ) : (
        c.name
      )}
      {c.site && ` on ${c.site}`}
    </Typography>
  )
}

/** The step's 3D twin, synced to the same clock as the video. */
function TwinView() {
  const { lesson, skill, step, pb } = useLessonCtx()
  const twin = useTwin(lesson.skill_id, true)
  const cloud = usePointcloud(skill?.verification.pointcloud)
  return (
    <div className="relative aspect-video bg-tacit-media" data-testid="twin-view">
      {twin.isError ? (
        <span className="absolute inset-0 grid place-items-center font-vesper-mono text-[0.75rem] text-vesper-static-white/80" data-testid="twin-missing">
          This skill has no 3D twin.
        </span>
      ) : twin.data ? (
        <Suspense fallback={<Skeleton className="absolute inset-0" />}>
          <TwinViewer twin={twin.data} timeRef={pb.timeRef} cloud={cloud.data?.points} highlight={step.objects[0] ?? null} className="absolute inset-0" />
        </Suspense>
      ) : (
        <Skeleton className="absolute inset-0" />
      )}
      <span className="pointer-events-none absolute top-vesper-3 left-vesper-3 rounded-vesper-1 bg-vesper-static-black/80 px-vesper-2 py-vesper-1 font-vesper-mono text-[0.6875rem] text-vesper-static-white/80">
        3D twin · drag to orbit
      </span>
    </div>
  )
}

/** Watch: the expert's recording looped over the step, narrated and captioned, with its controls. */
export function WatchStage({ view }: { view: 'video' | '3d' }) {
  const { lesson, skill, step, pb } = useLessonCtx()
  const mode = useLesson((s) => s.mode)
  const narrate = useLesson((s) => s.narrate)
  const setNarrate = useLesson((s) => s.setNarrate)
  const autoAdvance = useLesson((s) => s.autoAdvance)
  const setAutoAdvance = useLesson((s) => s.setAutoAdvance)
  const stepCount = useLesson((s) => s.stepCount)
  const next = useLesson((s) => s.next)
  const [layers, setLayers] = useState<OverlayLayers>(ALL_LAYERS)
  const narration = useNarration()
  const active = mode === 'watch'
  useNarrationDirector(active)
  const { secondsLeft, cancel } = useAutoAdvance(active)

  const t0 = step.t_start
  const span = Math.max(0.1, step.t_end - t0)
  const local = Math.max(0, Math.min(span, pb.time - t0))
  const speaking = narration.status === 'playing'
  const voiceState =
    narration.status === 'loading' ? 'Voicing the line' : speaking ? (narration.line?.key === 'intro' ? 'Introduction' : 'Narrating') : narration.status === 'blocked' ? 'Waiting for a click' : null

  return (
    <div className="flex flex-col gap-vesper-3" data-testid="watch-stage">
      <div className="relative overflow-hidden rounded-vesper-2 bg-tacit-media">
        <div className="relative">
          {view === 'video' ? (
            <StepVideo layers={layers}>
              <span className="pointer-events-none absolute top-vesper-3 left-vesper-3 rounded-vesper-1 bg-vesper-static-black/80 px-vesper-2 py-vesper-1 font-vesper-mono text-[0.6875rem] text-vesper-static-white/80" data-testid="step-badge">
                {String(step.index).padStart(2, '0')}/{String(stepCount).padStart(2, '0')} · looping this step
              </span>
            </StepVideo>
          ) : (
            <TwinView />
          )}
          {narration.status === 'blocked' && (
            <div className="absolute top-vesper-3 left-1/2 z-10 -translate-x-1/2">
              <Button size="xs" variant="contrast" onClick={() => narration.resume()} data-testid="narration-unblock">
                Play the narration
              </Button>
            </div>
          )}
          {secondsLeft !== null && (
            <div className="absolute right-vesper-3 bottom-vesper-3 z-10 flex items-center gap-vesper-2 rounded-vesper-2 bg-vesper-static-black/85 py-vesper-1 pr-vesper-1 pl-vesper-3" data-testid="auto-advance" role="status">
              <span className="font-vesper-mono text-[0.75rem] text-vesper-static-white">
                {step.index >= stepCount ? 'Quiz' : 'Next step'} in {secondsLeft}
              </span>
              <Button size="xs" variant="ghost" className="text-vesper-static-white" onClick={cancel} data-testid="auto-advance-stay">
                Stay
              </Button>
              <Button size="xs" variant="contrast" onClick={next} data-testid="auto-advance-go">
                Go
              </Button>
            </div>
          )}
        </div>
        {narrate && <Captions />}
      </div>
      {view === 'video' && <FootageLine skill={skill} />}

      <div className="flex items-center gap-vesper-3" data-testid="transport">
        <IconButton size="sm" variant="subtle" icon={pb.playing ? <Pause /> : <Play />} aria-label={pb.playing ? 'Pause' : 'Play'} onClick={pb.toggle} data-testid="play-toggle" />
        <Slider
          className="min-w-0 flex-1"
          min={0}
          max={Math.round(span * 10)}
          step={1}
          value={Math.round(local * 10)}
          onValueChange={(v) => pb.seek(t0 + v / 10)}
          thumbAriaLabel={`Position in step ${step.index}`}
          data-testid="seek"
        />
        <Typography as="span" variant="label-xs-mono" className="shrink-0 text-vesper-text-secondary tabular-nums">
          {fmtDuration(pb.time)} / {fmtDuration(step.t_end)}
        </Typography>
      </div>

      <div className="flex flex-wrap items-center gap-x-vesper-6 gap-y-vesper-3">
        <div className="flex items-center gap-vesper-1" role="group" aria-label="Playback speed">
          {SPEEDS.map((s) => (
            <Chip key={s.rate} size="sm" selected={pb.rate === s.rate} onChange={() => pb.setRate(s.rate)} data-testid={`speed-${s.rate}`}>
              {s.label}
            </Chip>
          ))}
        </div>
        {view === 'video' && (
          <div className="flex flex-wrap items-center gap-vesper-1" role="group" aria-label="Overlays on the video">
            {LAYERS.map((l) => (
              <Chip key={l.key} size="sm" selected={layers[l.key]} onChange={(on) => setLayers((v) => ({ ...v, [l.key]: on }))} data-testid={`layer-${l.key}`}>
                {l.label}
              </Chip>
            ))}
          </div>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-x-vesper-6 gap-y-vesper-3 border-t border-vesper-border-tertiary pt-vesper-3">
        <Switch size="sm" label="Narration" checked={narrate} onChange={(e) => setNarrate(e.currentTarget.checked)} data-testid="narration-toggle" />
        <Switch size="sm" label="Auto-advance" checked={autoAdvance} onChange={(e) => setAutoAdvance(e.currentTarget.checked)} data-testid="auto-advance-toggle" />
        <TextButton
          size="sm"
          variant="subtle"
          onClick={() => {
            if (!narrate) setNarrate(true)
            narration.play(stepLine(step, lesson.lang))
          }}
          data-testid="narration-replay"
        >
          Say it again
        </TextButton>
        <Typography as="span" variant="label-xs-mono" className="ml-auto text-vesper-text-tertiary" role="status" data-testid="narration-state">
          {voiceState ?? ''}
        </Typography>
      </div>
    </div>
  )
}
