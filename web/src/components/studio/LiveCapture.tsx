// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Accordion } from '@tenstorrent/vesper/accordion'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { Chip } from '@tenstorrent/vesper/chip'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { ArrowUp, Microphone, Stop } from '@tenstorrent/vesper/icons'
import { ProgressBar } from '@tenstorrent/vesper/progress-bar'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { Switch } from '@tenstorrent/vesper/switch'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import { api, type ServedBy } from '@/lib/api'
import { cn } from '@/lib/cn'
import { fmtClock } from '@/lib/format'
import { useCamera, useMicrophone, useSpeaker } from '@/lib/media'
import { OverlayCanvas } from '@/components/overlay/OverlayCanvas'
import { ALL_LAYERS, type OverlayLayers } from '@/components/overlay/draw'
import { MONO_STATUS } from '@/components/step/status'
import { useCapture, type ChatLine } from './useCapture'

const LAYERS: { key: keyof OverlayLayers; label: string }[] = [
  { key: 'hands', label: 'Hands' },
  { key: 'gaze', label: 'Gaze' },
  { key: 'objects', label: 'Parts' },
  { key: 'pose', label: 'Body' },
]

/** The per-frame models, with the latency each should stay under. */
const MODELS: { key: string; label: string; where: string; budget: number }[] = [
  { key: 'mediapipe', label: 'MediaPipe: hands, pose, face', where: 'CPU', budget: 60 },
  { key: 'hamer', label: 'HaMeR: 3D hands', where: 'chip 0', budget: 100 },
  { key: 'gaze', label: 'Gaze-LLE: gaze target', where: 'chip 0', budget: 100 },
  { key: 'rfdetr', label: 'RF-DETR: parts', where: 'chip 0', budget: 100 },
]

const EVENT: Record<string, string> = { grasp: 'grasp', release: 'release', move: 'move', look: 'look', pause: 'pause' }

/** Per-frame model latency, frame rate and skipped frames: under the video, folded (design brief 8.2). */
function Telemetry({ timing, served, stats, live, events }: { timing: Record<string, number>; served: ServedBy[]; stats: { sent: number; analysed: number; dropped: number; fps: number; lagMs: number }; live: boolean; events: { t: number; kind: string; hand?: string | null; object?: string | null }[] }) {
  const byModel = (key: string) => served.find((s) => s.model.toLowerCase().replace(/[^a-z]/g, '').includes(key.replace('gaze', 'gazelle').replace(/[^a-z]/g, '')))
  const summary = [timing.total ? `${Math.round(timing.total)} ms a frame` : null, live && stats.fps ? `${stats.fps.toFixed(1)} fps` : null].filter(Boolean).join(', ')
  return (
    <Accordion title={`Telemetry${summary ? ` · ${summary}` : ''}`} data-testid="capture-telemetry">
      <div className="flex flex-col gap-vesper-4">
        <ul className="flex flex-col gap-vesper-2" data-testid="latency-hud">
          {MODELS.map((m) => {
            const s = byModel(m.key)
            // HaMeR runs once per hand: the backend reports hamer_left / hamer_right
            const perHand = Object.entries(timing).filter(([k]) => k.startsWith(`${m.key}_`)).map(([, v]) => v)
            const ms = timing[m.key] ?? (perHand.length ? perHand.reduce((a, b) => a + b, 0) : undefined) ?? s?.ms
            const where = s ? (s.backend !== 'tt' ? `${s.backend}${s.chip != null ? ` · chip ${s.chip}` : ''}` : s.chip != null ? `chip ${s.chip}` : 'CPU') : m.where
            return (
              <li key={m.key} className="grid grid-cols-[minmax(0,1fr)_5rem_6rem] items-center gap-vesper-3" data-testid={`latency-${m.key}`}>
                <Typography as="span" variant="copy-xs" className="truncate text-vesper-text-secondary">
                  {m.label}
                  {perHand.length > 1 ? `, ${perHand.length} hands` : ''} <span className="text-vesper-text-tertiary">· {where}</span>
                </Typography>
                <ProgressBar size="sm" value={ms ? Math.min(100, (ms / m.budget) * 100) : 0} aria-label={`${m.label} latency against its ${m.budget} ms budget`} />
                <Typography as="span" variant="copy-xs-mono" className="text-right tabular-nums">
                  {ms ? `${ms.toFixed(1)} ms` : '---'}
                </Typography>
              </li>
            )
          })}
        </ul>
        <dl className="grid grid-cols-4 gap-vesper-3">
          {[
            ['Total', timing.total ? `${Math.round(timing.total)} ms` : '---'],
            ['Analysed', live ? `${stats.fps.toFixed(1)} fps` : '---'],
            ['Round trip', live && stats.lagMs ? `${Math.round(stats.lagMs)} ms` : '---'],
            ['Skipped', `${stats.dropped} frames`],
          ].map(([k, v]) => (
            <div key={k} className="flex flex-col gap-vesper-1">
              <Typography as="dt" variant="label-xs" className="text-vesper-text-tertiary">
                {k}
              </Typography>
              <Typography as="dd" variant="copy-sm-mono" className="tabular-nums">
                {v}
              </Typography>
            </div>
          ))}
        </dl>
        {events.length > 0 && (
          <ol className="flex max-h-40 flex-col gap-vesper-1 overflow-y-auto" aria-label="Events: grasps, releases and gaze shifts">
            {events.map((e, i) => (
              <li key={`${e.t}-${i}`} className="flex items-baseline justify-between gap-vesper-3">
                <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
                  <span className="font-vesper-mono text-vesper-text-primary">{EVENT[e.kind] ?? e.kind}</span> {[e.hand && `${e.hand} hand`, e.object].filter(Boolean).join(' · ')}
                </Typography>
                <Typography as="span" variant="copy-xs-mono" className="text-vesper-text-tertiary tabular-nums">
                  {e.t.toFixed(1)} s
                </Typography>
              </li>
            ))}
          </ol>
        )}
      </div>
    </Accordion>
  )
}

/** The coach's spoken "why" questions with captions, and the expert's answers (voice or typed). */
function Coach({
  chat,
  live,
  expert,
  mic,
  handsFree,
  onHandsFree,
  onSay,
  onReplay,
}: {
  chat: ChatLine[]
  live: boolean
  expert: string
  mic: { state: string; level: number; error: string | null; begin: () => void; end: () => void }
  handsFree: boolean
  onHandsFree: (v: boolean) => void
  onSay: (text: string) => void
  onReplay: (l: ChatLine) => void
}) {
  const [text, setText] = useState('')
  const list = useRef<HTMLOListElement>(null)
  useEffect(() => {
    list.current?.scrollTo({ top: list.current.scrollHeight })
  }, [chat.length])
  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (!text.trim()) return
    onSay(text.trim())
    setText('')
  }
  const recording = mic.state === 'recording'
  return (
    <aside className="flex min-h-[28rem] flex-col rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary" aria-labelledby="coach-title" data-testid="coach-panel">
      <div className="flex flex-col gap-vesper-1 border-b border-vesper-border-tertiary p-vesper-4">
        <Typography as="h2" id="coach-title" variant="heading-xs">
          Coach
        </Typography>
        <Typography variant="copy-xs" className="text-vesper-text-secondary">
          Asks why at each step, out loud, with captions. Questions by gpt-oss-20b, voice by S2 Pro, transcripts by Whisper.
        </Typography>
      </div>
      <ol ref={list} className="flex max-h-[26rem] min-h-40 flex-1 flex-col gap-vesper-3 overflow-y-auto p-vesper-4" aria-live="polite" aria-label="Questions and answers">
        {chat.length === 0 && (
          <li>
            <Typography variant="copy-xs" className="text-vesper-text-tertiary">
              {live ? 'Work as usual. When a step closes, the coach asks one short question about why.' : 'Start the capture. The coach asks why at each step.'}
            </Typography>
          </li>
        )}
        {chat.map((l) => (
          <li key={l.id} className={cn('flex flex-col gap-vesper-1', l.who === 'expert' && 'items-end')} data-testid={l.who === 'coach' ? 'coach-question' : 'expert-answer'}>
            <Typography as="span" variant="label-xs" className="text-vesper-text-tertiary">
              {l.who === 'coach' ? 'Coach' : expert || 'Expert'} · <span className="font-vesper-mono">{l.t.toFixed(1)} s</span>
              {l.ms ? <span className="font-vesper-mono"> · Whisper {Math.round(l.ms)} ms</span> : null}
            </Typography>
            <div className={cn('max-w-[90%] rounded-vesper-2 px-vesper-3 py-vesper-2', l.who === 'coach' ? 'bg-vesper-background-accent-subtle' : 'bg-vesper-tint-neutral-200')}>
              <Typography as="p" variant="copy-sm" className={l.text ? 'text-vesper-text-primary' : 'text-vesper-text-tertiary'}>
                {l.text || 'Transcribing…'}
              </Typography>
            </div>
            {l.who === 'coach' &&
              (l.pendingAudio ? (
                <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
                  Voice coming…
                </Typography>
              ) : l.audio ? (
                <button type="button" onClick={() => onReplay(l)} className="self-start rounded-vesper-half text-[0.75rem] text-vesper-text-secondary underline decoration-vesper-border-primary underline-offset-2 outline-none hover:text-vesper-text-primary focus-visible:shadow-vesper-focus-ring">
                  Hear it again
                </button>
              ) : null)}
          </li>
        ))}
      </ol>
      <div className="flex flex-col gap-vesper-3 border-t border-vesper-border-tertiary p-vesper-4">
        <div className="flex flex-wrap items-center gap-vesper-3">
          <Button
            type="button"
            size="sm"
            variant={recording ? 'danger' : 'tertiary'}
            iconLeft={recording ? <Stop /> : <Microphone />}
            onClick={() => (recording ? mic.end() : mic.begin())}
            disabled={!live}
            aria-pressed={recording}
            data-testid="coach-talk"
          >
            {recording ? 'Done answering' : 'Answer by voice'}
          </Button>
          {recording && <ProgressBar size="sm" value={Math.round(mic.level * 100)} aria-label="Microphone level" className="w-16" />}
          <Switch size="sm" label="Hands-free" checked={handsFree} disabled={!live} onChange={(e) => onHandsFree(e.currentTarget.checked)} data-testid="coach-hands-free" />
        </div>
        <Typography variant="copy-xs" className="text-vesper-text-tertiary">
          Hands-free listens after each question and stops when you go quiet.
        </Typography>
        {mic.error && (
          <Typography variant="copy-xs" className="text-vesper-text-error" role="alert">
            {mic.error}
          </Typography>
        )}
        <form onSubmit={submit} className="flex items-center gap-vesper-2">
          <TextInput size="sm" value={text} onChange={(e) => setText(e.currentTarget.value)} disabled={!live} placeholder="Or type an answer" aria-label="Type an answer" className="min-w-0 flex-1" />
          <IconButton type="submit" size="sm" variant="primary" icon={<ArrowUp />} disabled={!live || !text.trim()} aria-label="Send answer" />
        </form>
      </div>
    </aside>
  )
}

/**
 * Record with the webcam (design brief 9, "Webcam capture view"): the video with overlays on a media
 * surface, the coach on the right, telemetry folded under the video, and "Stop and process", which opens
 * the skill's pipeline with step 01 at work. Frames stream to the box over `WS /ws/capture/{skill}`; the
 * name, expert and consent come from New skill's form.
 */
export function LiveCapture({ title, expert, consent }: { title: string; expert: string; consent: boolean }) {
  const navigate = useNavigate()
  const [layers, setLayers] = useState<OverlayLayers>(ALL_LAYERS)
  const [handsFree, setHandsFree] = useState(true)
  const [busy, setBusy] = useState(false)
  const [startError, setStartError] = useState<string | null>(null)
  const video = useRef<HTMLVideoElement>(null)
  const cam = useCamera()
  const cap = useCapture()
  const speaker = useSpeaker()
  const live = cap.phase === 'live'

  // the coach's voice: play each question as its audio arrives; hands-free listening pauses meanwhile
  const [speakingLine, setSpeakingLine] = useState<ChatLine | null>(null)
  const playLine = useCallback(
    async (l: ChatLine, audio: string | null) => {
      setSpeakingLine(l)
      await speaker.say({ id: l.id, text: l.text, audio, who: 'Coach' })
      setTimeout(() => setSpeakingLine((s) => (s?.id === l.id ? null : s)), 2500)
    },
    [speaker],
  )
  useEffect(() => {
    cap.listeners.current.onCoach = (l) => {
      if (l.audio) void playLine(l, l.audio)
      else setSpeakingLine(l)
    }
    cap.listeners.current.onCoachAudio = (id, audio) => {
      const l = cap.chat.find((x) => x.id === id) ?? { id, who: 'coach' as const, text: '', t: 0 }
      void playLine({ ...l, audio }, audio)
    }
  })

  const lastQuestion = useMemo(() => [...cap.chat].reverse().find((l) => l.who === 'coach')?.questionId ?? null, [cap.chat])
  // questions asked and not answered yet: hands-free listens as soon as one's text arrives (its voice can lag)
  const openQuestions = useMemo(() => {
    const answered = new Set(cap.chat.filter((l) => l.who === 'expert').map((l) => l.questionId))
    return cap.chat.filter((l) => l.who === 'coach' && !answered.has(l.questionId))
  }, [cap.chat])
  const newestOpen = openQuestions.at(-1)?.questionId ?? null
  // an utterance answers the question open when the expert started speaking, even if a newer one arrives
  const answeringFor = useRef<string | null>(null)
  const mic = useMicrophone({
    autoStart: handsFree && live && openQuestions.length > 0,
    silenceMs: 1000,
    // while the coach speaks, only clearly louder speech opens an answer (echo guard)
    threshold: speaker.playing ? 0.06 : 0.02,
    onUtterance: (wav) => void cap.answer(wav, answeringFor.current ?? newestOpen ?? lastQuestion),
  })
  useEffect(() => {
    if (mic.state === 'recording') {
      answeringFor.current = newestOpen ?? lastQuestion
      speaker.duck(true)
    } else {
      speaker.duck(false)
    }
    // pin the question when recording starts only
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mic.state])
  useEffect(() => {
    if (live) void mic.start()
    else mic.stop()
    // the microphone follows the capture
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [live])

  useEffect(() => {
    const v = video.current
    if (v && cam.stream) {
      v.srcObject = cam.stream
      void v.play().catch(() => undefined)
    }
  }, [cam.stream])

  // saved: the skill's pipeline shows step 01 at work
  useEffect(() => {
    if (cap.phase === 'saved' && cap.skillId) navigate(`/skills/${cap.skillId}`)
  }, [cap.phase, cap.skillId, navigate])

  const start = async () => {
    const v = video.current
    if (!v) return
    setBusy(true)
    setStartError(null)
    try {
      if (!cam.stream) {
        const s = await cam.start()
        if (!s) return
        v.srcObject = s
        await v.play().catch(() => undefined)
      }
      const r = await api.createSkill({
        source: 'live',
        ...(title.trim() ? { title: title.trim() } : {}),
        ...(expert.trim() ? { expert: expert.trim() } : {}),
        ...(consent ? { consent: true } : {}),
      })
      cap.start(r.skill_id, v)
    } catch (e) {
      setStartError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  const stop = () => {
    cap.stop()
    video.current?.pause()
    speaker.stop()
  }

  const latest = cap.latest
  const state: { state: StatusIndicatorState; label: string } =
    live
      ? { state: 'error', label: `Recording ${fmtClock(cap.elapsed)}` }
      : cap.phase === 'connecting'
        ? { state: 'progress', label: 'Connecting to the box' }
        : cap.phase === 'stopping' || cap.phase === 'saved'
          ? { state: 'progress', label: 'Saving the capture' }
          : cam.stream
            ? { state: 'ready', label: 'Camera on' }
            : { state: 'cancelled', label: 'Camera off' }
  const steps = cap.steps.filter((s) => s.t_start != null && s.t_end != null)
  const event = live ? cap.events[0] : undefined

  return (
    <section className="mx-auto grid w-full max-w-[90rem] gap-vesper-6 px-vesper-6 lg:grid-cols-[minmax(0,1fr)_var(--tt-robotics-aside-width)]" aria-label="Webcam capture" data-testid="live-capture">
      <div className="flex min-w-0 flex-col gap-vesper-4">
        <div className="flex flex-wrap items-center gap-vesper-3">
          <StatusIndicator as="span" state={state.state} animated={live || cap.phase === 'connecting' || cap.phase === 'stopping'} label={state.label} className={MONO_STATUS} data-testid="capture-state" />
          <div className="ml-auto flex items-center gap-vesper-3">
            {!cam.stream && cap.phase === 'idle' && (
              <Button type="button" size="sm" variant="tertiary" onClick={() => void cam.start()} disabled={cam.state === 'starting'} data-testid="camera-preview">
                Preview the camera
              </Button>
            )}
            {live || cap.phase === 'connecting' ? (
              <Button type="button" size="sm" variant="contrast" iconLeft={<Stop />} onClick={stop} data-testid="capture-stop">
                Stop and process
              </Button>
            ) : cap.phase === 'stopping' || cap.phase === 'saved' ? (
              <Button type="button" size="sm" variant="contrast" disabled>
                Saving the capture
              </Button>
            ) : (
              <Button type="button" size="sm" onClick={() => void start()} disabled={busy} data-testid="capture-start">
                Start the capture
              </Button>
            )}
          </div>
        </div>
        {(cam.error || cap.error || startError) && (
          <Admonition variant="danger" role="alert" data-testid="capture-error">
            {cam.error ?? cap.error ?? `Could not start the capture: ${startError}`}
          </Admonition>
        )}

        <div className="relative aspect-video overflow-hidden rounded-vesper-2 bg-tt-robotics-media" data-testid="live-stage">
          <video ref={video} className="absolute inset-0 size-full object-contain" playsInline muted aria-label="Live camera" />
          {!cam.stream && (
            <div className="absolute inset-0 grid place-items-center p-vesper-6 text-center">
              <Typography variant="copy-sm" className="max-w-md text-white/80">
                Point the camera at the bench so both hands, the face and the parts are in view. Nothing is recorded until you press Start.
              </Typography>
            </div>
          )}
          <OverlayCanvas getFrame={() => (live || cap.phase === 'stopping' ? latest.current : null)} srcW={latest.current?.width ?? cap.sentSize.current.w} srcH={latest.current?.height ?? cap.sentSize.current.h} layers={layers} />
          {live && (
            <span className="pointer-events-none absolute top-vesper-3 left-vesper-3 rounded-vesper-1 bg-vesper-background-error-base px-vesper-2 py-vesper-1 font-vesper-mono text-[0.6875rem] text-white">
              REC {fmtClock(cap.elapsed)}
            </span>
          )}
          {event && (
            <span className="pointer-events-none absolute top-vesper-3 right-vesper-3 rounded-vesper-1 bg-black/70 px-vesper-2 py-vesper-1 font-vesper-mono text-[0.6875rem] text-white" data-testid="capture-event">
              {EVENT[event.kind] ?? event.kind}
              {event.hand ? ` · ${event.hand} hand` : ''}
              {event.object ? ` · ${event.object}` : ''}
            </span>
          )}
          {speakingLine && (
            <div className="pointer-events-none absolute inset-x-vesper-4 bottom-vesper-4 flex justify-center">
              <p className="max-w-2xl rounded-vesper-2 bg-black/75 px-vesper-4 py-vesper-2 text-center text-[0.875rem] text-white" data-testid="coach-caption">
                <span className="font-semibold">Coach: </span>
                {speakingLine.text}
              </p>
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-vesper-2" role="group" aria-label="Show on the video">
          {LAYERS.map((l) => (
            <Chip key={l.key} size="sm" selected={layers[l.key]} onChange={(on) => setLayers((v) => ({ ...v, [l.key]: on }))} data-testid={`capture-layer-${l.key}`}>
              {l.label}
            </Chip>
          ))}
          <Typography as="span" variant="copy-xs" className="ml-auto text-vesper-text-tertiary">
            {cam.stream ? (cam.stream.getVideoTracks()[0]?.label ?? 'Camera') : 'No camera yet'}
          </Typography>
        </div>

        <div className="flex flex-col gap-vesper-2" data-testid="capture-steps">
          <Typography as="h2" variant="label-sm" className="text-vesper-text-primary">
            Steps <span className="text-vesper-text-tertiary">({steps.length} closed)</span>
          </Typography>
          {steps.length ? (
            <ol className="flex flex-col divide-y divide-vesper-border-tertiary rounded-vesper-1 border border-vesper-border-tertiary">
              {steps.map((s, i) => (
                <li key={s.id ?? i} className="flex items-baseline gap-vesper-3 px-vesper-3 py-vesper-2">
                  <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary tabular-nums">
                    {String(i + 1).padStart(2, '0')}
                  </Typography>
                  <Typography as="span" variant="copy-sm" className="min-w-0 flex-1">
                    {s.title ?? (s as { draft?: string }).draft ?? `Step ${i + 1}`}
                  </Typography>
                  <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary tabular-nums">
                    {fmtClock(s.t_start!)}–{fmtClock(s.t_end!)}
                  </Typography>
                </li>
              ))}
            </ol>
          ) : (
            <Typography variant="copy-xs" className="text-vesper-text-tertiary">
              {live ? 'A step closes when a hand finishes working with a part.' : 'Steps appear here as they close.'}
            </Typography>
          )}
        </div>

        <Telemetry timing={cap.timing} served={cap.served} stats={cap.stats} live={live} events={cap.events} />
      </div>

      <Coach
        chat={cap.chat}
        live={live}
        expert={expert.trim()}
        mic={{ state: mic.state, level: mic.level, error: mic.error, begin: () => void mic.begin(), end: mic.end }}
        handsFree={handsFree}
        onHandsFree={setHandsFree}
        onSay={(t) => cap.say(t, newestOpen ?? lastQuestion)}
        onReplay={(l) => void playLine(l, l.audio ?? null)}
      />
    </section>
  )
}
