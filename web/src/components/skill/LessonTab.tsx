// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { lazy, Suspense, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Pause, Play } from 'lucide-react'
import { useQueryClient } from '@tanstack/react-query'
import { Button } from '@tenstorrent/vesper/button'
import { Chip } from '@tenstorrent/vesper/chip'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { ArrowRight, Microphone, Stop } from '@tenstorrent/vesper/icons'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { Slider } from '@tenstorrent/vesper/slider'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { Tag } from '@tenstorrent/vesper/tag'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Toggle } from '@tenstorrent/vesper/toggle'
import { Typography } from '@tenstorrent/vesper/typography'
import { api, type QA, type Skill, type Step, type Tracks } from '@/lib/api'
import { qk, usePointcloud, useTracks, useTwin } from '@/lib/api/queries'
import { cn } from '@/lib/cn'
import { fmtDuration } from '@/lib/format'
import { nearestFrame } from '@/lib/geometry'
import { useMicrophone } from '@/lib/media'
import { usePlayback, type Playback } from '@/lib/playback'
import { ALL_LAYERS, type OverlayLayers } from '@/components/overlay/draw'
import { OverlayCanvas } from '@/components/overlay/OverlayCanvas'
import { FootageLine } from '@/components/media/FootageLine'
import { MONO_STATUS } from '@/components/step/status'

// three.js loads only when the 3D view is picked.
const TwinViewer = lazy(() => import('@/components/skill/TwinViewer').then((m) => ({ default: m.TwinViewer })))

const LAYERS: { key: keyof OverlayLayers; label: string }[] = [
  { key: 'hands', label: 'Hands' },
  { key: 'gaze', label: 'Gaze' },
  { key: 'objects', label: 'Parts' },
  { key: 'pose', label: 'Body' },
]

const two = (n: number) => String(n).padStart(2, '0')
const first = (name: string) => name.split(' ')[0] || name

/** The step under the playhead, if any. */
const stepAt = (skill: Skill, t: number) => skill.steps.find((s) => t >= s.t_start && t < s.t_end)

/** A step the expert should answer: its why was drafted from the video, or the coach's question is still open. */
export function needsAnswer(skill: Pick<Skill, 'qa'>, step: Pick<Step, 'id' | 'why_source'>): boolean {
  return step.why_source === 'inferred' || skill.qa.some((q) => q.step_id === step.id && !q.answer)
}

/** How many steps wait for the expert's own answer (the count on the Lesson tab). */
export function pendingWhys(skill: Pick<Skill, 'qa' | 'steps'>): number {
  return skill.steps.filter((s) => needsAnswer(skill, s)).length
}

/** The whole recording with the analysis drawn over it, on one clock with the step list. */
function SkillVideo({ skill, tracks, pb, view, onView }: { skill: Skill; tracks: Tracks | undefined; pb: Playback; view: 'video' | '3d'; onView: (v: 'video' | '3d') => void }) {
  const [layers, setLayers] = useState<OverlayLayers>(ALL_LAYERS)
  const [failed, setFailed] = useState(false)
  const twin = useTwin(skill.id, view === '3d')
  const cloud = usePointcloud(view === '3d' ? skill.verification.pointcloud : null)
  const W = tracks?.width || skill.source.width || 1280
  const H = tracks?.height || skill.source.height || 720
  const duration = skill.source.duration || skill.steps.at(-1)?.t_end || 0
  const current = stepAt(skill, pb.time)
  return (
    <div className="flex flex-col gap-vesper-3" data-testid="skill-video">
      <div className="relative overflow-hidden rounded-vesper-2 bg-tt-robotics-media" style={{ aspectRatio: `${W} / ${H}` }}>
        {view === 'video' ? (
          <>
            {skill.source.video && !failed ? (
              <video
                ref={pb.bindVideo}
                src={skill.source.video}
                className="absolute inset-0 size-full object-contain"
                playsInline
                muted
                preload="auto"
                onError={() => setFailed(true)}
                onClick={pb.toggle}
                aria-label={`${skill.expert.name} doing ${skill.title}`}
              />
            ) : (
              <span className="absolute inset-0 grid place-items-center font-vesper-mono text-[0.75rem] text-vesper-static-white/80">Video unavailable: motion overlay only</span>
            )}
            <OverlayCanvas
              getFrame={() => {
                if (!tracks) return null
                const f = nearestFrame(tracks.frames, pb.timeRef.current)
                return f && Math.abs(f.t - pb.timeRef.current) < 0.35 ? f : null
              }}
              srcW={W}
              srcH={H}
              layers={layers}
              highlightObject={current?.objects[0] ?? null}
            />
          </>
        ) : twin.isError ? (
          <span className="absolute inset-0 grid place-items-center font-vesper-mono text-[0.75rem] text-vesper-static-white/80">This skill has no 3D twin.</span>
        ) : twin.data ? (
          <Suspense fallback={<Skeleton className="absolute inset-0" />}>
            <TwinViewer twin={twin.data} timeRef={pb.timeRef} cloud={cloud.data?.points} highlight={current?.objects[0] ?? null} className="absolute inset-0" />
          </Suspense>
        ) : (
          <Skeleton className="absolute inset-0" />
        )}
        {current && (
          <span className="pointer-events-none absolute top-vesper-3 left-vesper-3 rounded-vesper-1 bg-vesper-static-black/80 px-vesper-2 py-vesper-1 font-vesper-mono text-[0.6875rem] text-vesper-static-white/80" data-testid="skill-video-step">
            {two(current.index)} · {current.title}
          </span>
        )}
      </div>
      {view === 'video' && <FootageLine skill={skill} />}
      <div className="flex items-center gap-vesper-3">
        <IconButton size="sm" variant="subtle" icon={pb.playing ? <Pause /> : <Play />} aria-label={pb.playing ? 'Pause' : 'Play'} onClick={pb.toggle} data-testid="skill-video-play" />
        <Slider className="min-w-0 flex-1" min={0} max={Math.max(1, Math.round(duration * 10))} step={1} value={Math.round(pb.time * 10)} onValueChange={(v) => pb.seek(v / 10)} thumbAriaLabel="Position in the video" />
        <Typography as="span" variant="label-xs-mono" className="shrink-0 text-vesper-text-secondary tabular-nums">
          {fmtDuration(pb.time)} / {fmtDuration(duration)}
        </Typography>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-vesper-3">
        {view === 'video' ? (
          <div className="flex flex-wrap items-center gap-vesper-1" role="group" aria-label="Overlays on the video">
            {LAYERS.map((l) => (
              <Chip key={l.key} size="sm" selected={layers[l.key]} onChange={(on) => setLayers((v) => ({ ...v, [l.key]: on }))} data-testid={`skill-layer-${l.key}`}>
                {l.label}
              </Chip>
            ))}
          </div>
        ) : (
          <span />
        )}
        <Toggle
          size="sm"
          aria-label="View"
          options={[
            { value: 'video', text: 'Video' },
            { value: '3d', text: '3D', ariaLabel: '3D twin' },
          ]}
          value={view}
          onValueChange={(v) => onView(v as 'video' | '3d')}
          data-testid="skill-video-view"
        />
      </div>
    </div>
  )
}

/** The expert answers a why in their own words, by voice (Whisper on chip 1) or by typing; it replaces the draft. */
function AnswerForm({ skill, step, question, onDone }: { skill: Skill; step: Step; question: QA | undefined; onDone: (saved: boolean) => void }) {
  const qc = useQueryClient()
  const [text, setText] = useState('')
  const [busy, setBusy] = useState<'stt' | 'save' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const send = async (input: { audio?: Blob; text?: string }) => {
    setBusy(input.audio ? 'stt' : 'save')
    setError(null)
    try {
      const r = await api.answer(skill.id, { ...input, step_index: step.index, question: question?.question ?? `Why ${step.title.charAt(0).toLowerCase()}${step.title.slice(1)}?` })
      qc.setQueryData(qk.skill(skill.id), r.skill)
      // The lesson and the tutor read the new why.
      void qc.invalidateQueries({ queryKey: ['learn'] })
      onDone(true)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(null)
    }
  }
  const mic = useMicrophone({ silenceMs: 1500, onUtterance: (wav) => void send({ audio: wav }) })
  const recording = mic.state === 'recording'
  // Release the microphone once the answer is recorded.
  const stopMic = mic.stop
  const heard = useRef(false)
  useEffect(() => {
    if (recording) heard.current = true
    else if (mic.state === 'listening' && heard.current) {
      heard.current = false
      stopMic()
    }
  }, [mic.state, recording, stopMic])
  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (text.trim()) void send({ text: text.trim() })
  }
  const id = `answer-${step.id}`
  return (
    <form onSubmit={submit} className="flex flex-col gap-vesper-2" data-testid={`answer-form-${step.index}`}>
      <label htmlFor={id}>
        <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
          {first(skill.expert.name)}'s answer
        </Typography>
      </label>
      <textarea
        id={id}
        value={busy === 'stt' ? '' : text}
        onChange={(e) => setText(e.target.value)}
        rows={3}
        disabled={busy !== null}
        placeholder={busy === 'stt' ? 'Transcribing on chip 1…' : 'Say it the way you would explain it to a new hire.'}
        className="w-full resize-none rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary px-vesper-3 py-vesper-2 font-vesper-sans text-[0.875rem] leading-vesper-normal text-vesper-text-primary outline-none placeholder:text-vesper-text-tertiary focus-visible:border-vesper-border-accent-base disabled:opacity-60"
        data-testid={`answer-text-${step.index}`}
      />
      {error && (
        <Typography variant="copy-xs" role="alert" className="text-vesper-text-error">
          The answer was not saved: {error}
        </Typography>
      )}
      {mic.error && (
        <Typography variant="copy-xs" role="alert" className="text-vesper-text-error">
          {mic.error}
        </Typography>
      )}
      <div className="flex flex-wrap items-center gap-vesper-2">
        <Button
          type="button"
          size="sm"
          variant={recording ? 'danger' : 'subtle'}
          iconLeft={recording ? <Stop /> : <Microphone />}
          onClick={() => (recording ? mic.end() : void mic.begin())}
          disabled={busy !== null && !recording}
          aria-pressed={recording}
          data-testid={`answer-mic-${step.index}`}
        >
          {recording ? 'Stop and save' : 'Answer by voice'}
        </Button>
        <Button type="submit" size="sm" variant="primary" disabled={!text.trim() || busy !== null} data-testid={`answer-save-${step.index}`}>
          {busy === 'save' ? 'Saving' : 'Save answer'}
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={() => onDone(false)} disabled={busy !== null}>
          Cancel
        </Button>
        {(recording || busy === 'stt') && <StatusIndicator as="span" state={recording ? 'error' : 'progress'} animated label={recording ? 'Listening' : 'Transcribing'} className={MONO_STATUS} />}
      </div>
    </form>
  )
}

/** One step as a trainee gets it, with the why in the expert's words or an Answer action when it is a draft. */
function StepCard({ skill, step, active, onPlay }: { skill: Skill; step: Step; active: boolean; onPlay: () => void }) {
  const [answering, setAnswering] = useState(false)
  const [saved, setSaved] = useState(false)
  const question = skill.qa.find((q) => q.step_id === step.id && !q.answer) ?? skill.qa.find((q) => q.step_id === step.id)
  const own = step.why_source === 'expert'
  const open = needsAnswer(skill, step)
  const name = first(skill.expert.name)
  const playQuestion = () => question?.question_audio && void new Audio(question.question_audio).play().catch(() => undefined)
  return (
    <li
      className={cn('flex gap-vesper-4 rounded-vesper-2 border bg-vesper-background-primary p-vesper-4', active ? 'border-vesper-border-accent-base' : 'border-vesper-border-secondary')}
      data-testid={`lesson-step-${step.index}`}
      data-open={open}
      aria-current={active ? 'step' : undefined}
    >
      <button type="button" onClick={onPlay} className="relative hidden aspect-video w-36 shrink-0 overflow-hidden rounded-vesper-1 bg-tt-robotics-media outline-none focus-visible:shadow-vesper-focus-ring sm:block" aria-label={`Play step ${step.index}: ${step.title}`}>
        {step.keyframe && <img src={step.keyframe} alt="" loading="lazy" className="absolute inset-0 size-full object-cover" />}
      </button>
      <div className="flex min-w-0 flex-1 flex-col gap-vesper-3">
        <div className="flex flex-wrap items-baseline justify-between gap-vesper-2">
          <Typography as="h3" variant="label-md" className="flex gap-vesper-3 text-vesper-text-primary">
            <span className="font-vesper-mono text-vesper-text-tertiary">{two(step.index)}</span>
            {step.title}
          </Typography>
          <TextButton size="sm" variant="subtle" onClick={onPlay}>
            <span className="sr-only">Play step {step.index}, </span>
            {fmtDuration(step.t_start)}–{fmtDuration(step.t_end)}
          </TextButton>
        </div>
        <Typography variant="copy-sm" className="text-vesper-text-primary">
          {step.instruction}
        </Typography>
        {(step.why || open) && (
          <div className="flex flex-col gap-vesper-2 border-l-2 border-vesper-border-accent-base pl-vesper-4" data-testid={`lesson-why-${step.index}`} data-source={step.why_source}>
            <div className="flex flex-wrap items-center gap-vesper-2">
              <Typography as="span" variant="label-xs" className="text-vesper-text-tertiary">
                Why
              </Typography>
              {own && !open ? (
                <Tag size="sm" variant="accent-subtle">
                  In {name}'s words
                </Tag>
              ) : (
                <Tag size="sm" variant="warning-subtle">
                  {own ? 'Question open' : 'Inferred'}
                </Tag>
              )}
            </div>
            {step.why && (
              <Typography variant="copy-sm" className={own ? 'text-vesper-text-primary' : 'text-vesper-text-secondary'}>
                {step.why}
              </Typography>
            )}
            {question && !question.answer && (
              <Typography variant="copy-xs" className="text-vesper-text-tertiary">
                Asked during the capture: “{question.question}”{' '}
                {question.question_audio && (
                  <TextButton size="sm" variant="subtle" onClick={playQuestion}>
                    Play the question
                  </TextButton>
                )}
              </Typography>
            )}
            {open && !answering && (
              <div>
                <Button size="xs" variant="tertiary" onClick={() => setAnswering(true)} aria-label={`Answer why for step ${step.index}`} data-testid={`answer-open-${step.index}`}>
                  Answer
                </Button>
              </div>
            )}
            {answering && (
              <AnswerForm
                skill={skill}
                step={step}
                question={question}
                onDone={(ok) => {
                  setAnswering(false)
                  setSaved(ok)
                }}
              />
            )}
          </div>
        )}
        <span role="status" className="sr-only">
          {saved ? `Saved. Step ${step.index} now explains it in ${name}'s words.` : ''}
        </span>
      </div>
    </li>
  )
}

/** The work instruction in Vesper's type, not a v1 prose style. */
const MD: Components = {
  h1: ({ children }) => (
    <Typography as="h3" variant="heading-xs" className="mt-vesper-4 first:mt-0">
      {children}
    </Typography>
  ),
  h2: ({ children }) => (
    <Typography as="h4" variant="label-md" className="mt-vesper-4 first:mt-0">
      {children}
    </Typography>
  ),
  h3: ({ children }) => (
    <Typography as="h5" variant="label-sm" className="mt-vesper-3 text-vesper-text-secondary">
      {children}
    </Typography>
  ),
  p: ({ children }) => (
    <Typography variant="copy-sm" className="text-vesper-text-primary">
      {children}
    </Typography>
  ),
  ul: ({ children }) => <ul className="flex list-disc flex-col gap-vesper-1 pl-vesper-5 font-vesper-sans text-[0.875rem] text-vesper-text-primary marker:text-vesper-text-tertiary">{children}</ul>,
  ol: ({ children }) => <ol className="flex list-decimal flex-col gap-vesper-1 pl-vesper-5 font-vesper-sans text-[0.875rem] text-vesper-text-primary marker:font-vesper-mono marker:text-vesper-text-tertiary">{children}</ol>,
  table: ({ children }) => (
    <div className="overflow-x-auto">
      <table className="w-full border-separate border-spacing-0 font-vesper-sans text-[0.8125rem]">{children}</table>
    </div>
  ),
  th: ({ children }) => <th className="border-b border-vesper-border-secondary px-vesper-2 py-vesper-1 text-left font-normal text-vesper-text-secondary">{children}</th>,
  td: ({ children }) => <td className="border-b border-vesper-border-tertiary px-vesper-2 py-vesper-1 text-vesper-text-primary">{children}</td>,
  strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
  code: ({ children }) => <code className="rounded-vesper-1 border border-vesper-border-tertiary bg-vesper-tint-neutral-200 px-vesper-1 font-vesper-mono text-[0.8125em]">{children}</code>,
}

function download(name: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/markdown' }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function Section({ id, title, action, children, testId }: { id: string; title: string; action?: ReactNode; children: ReactNode; testId?: string }) {
  return (
    <section id={id} aria-labelledby={`${id}-title`} className="flex scroll-mt-vesper-6 flex-col gap-vesper-4" data-testid={testId}>
      <div className="flex flex-wrap items-center justify-between gap-vesper-3">
        <Typography as="h2" id={`${id}-title`} variant="heading-xs">
          {title}
        </Typography>
        {action}
      </div>
      {children}
    </section>
  )
}

/**
 * Skill → Lesson (design brief 9): the editor's view of what trainees get. The recording with its
 * overlays, each step with its why (an inferred why gets an inline Answer, which replaced the old
 * Answer-questions tab), the safety notes, the work instruction and a quiz preview. `focus` comes from
 * old links (`?tab=sop|answer|twin`).
 */
export function LessonTab({ skill, focus }: { skill: Skill; focus?: 'overview' | 'twin' | 'sop' | 'answer' }) {
  const tracks = useTracks(skill.id)
  const duration = skill.source.duration || skill.steps.at(-1)?.t_end || 1
  const pb = usePlayback(duration)
  const { seek, setLoop, play } = pb
  const [view, setView] = useState<'video' | '3d'>(focus === 'twin' ? '3d' : 'video')
  const [looping, setLooping] = useState<string | null>(null)
  const current = stepAt(skill, pb.time)
  const open = useMemo(() => skill.steps.filter((s) => needsAnswer(skill, s)), [skill])
  const slug = skill.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')

  // Old links land on the part they named.
  useEffect(() => {
    const target = focus === 'sop' ? 'lesson-sop' : focus === 'answer' && open[0] ? `lesson-step-${open[0].index}` : null
    if (target) document.querySelector(`#${target},[data-testid="${target}"]`)?.scrollIntoView({ block: 'start' })
    // only on arrival
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const playStep = (s: Step) => {
    setLooping(s.id)
    setLoop([s.t_start, Math.max(s.t_start + 0.2, Math.min(s.t_end, duration - 0.08))])
    seek(s.t_start)
    play()
  }

  return (
    <div className="mx-auto flex w-full max-w-tt-robotics-column flex-col gap-vesper-10 px-vesper-6 pb-vesper-16" data-testid="lesson-tab">
      <div className="flex flex-wrap items-center justify-between gap-vesper-3">
        <Typography variant="copy-sm" className="max-w-xl text-vesper-text-secondary">
          What trainees get from this skill.{' '}
          {open.length
            ? `${open.length} step${open.length === 1 ? '' : 's'} still ${open.length === 1 ? 'has' : 'have'} a drafted why: answer in ${first(skill.expert.name)}'s own words and the lesson and the tutor use it.`
            : `Every why is in ${first(skill.expert.name)}'s own words.`}
        </Typography>
        <Button as={Link} to={`/lessons/${skill.id}`} size="sm" variant="subtle" iconRight={<ArrowRight />} data-testid="open-as-trainee">
          Open as a trainee
        </Button>
      </div>

      <SkillVideo skill={skill} tracks={tracks.data} pb={pb} view={view} onView={setView} />

      <Section
        id="lesson-steps"
        title="Steps"
        action={
          looping && (
            <TextButton
              size="sm"
              variant="subtle"
              onClick={() => {
                setLooping(null)
                setLoop(null)
              }}
            >
              Play the whole video
            </TextButton>
          )
        }
      >
        <ol className="flex flex-col gap-vesper-3">
          {skill.steps.map((s) => (
            <StepCard key={s.id} skill={skill} step={s} active={current?.id === s.id} onPlay={() => playStep(s)} />
          ))}
        </ol>
      </Section>

      {skill.safety.length > 0 && (
        <Section id="lesson-safety-notes" title="Safety" testId="lesson-tab-safety">
          <ul className="flex list-disc flex-col gap-vesper-1 rounded-vesper-2 border border-vesper-border-warning-subtle bg-vesper-background-warning-subtle py-vesper-4 pr-vesper-4 pl-vesper-8">
            {skill.safety.map((t, i) => (
              <li key={i}>
                <Typography as="span" variant="copy-sm" className="text-vesper-text-primary">
                  {t}
                </Typography>
              </li>
            ))}
          </ul>
        </Section>
      )}

      <Section
        id="lesson-sop"
        title="Work instruction"
        testId="lesson-sop"
        action={
          skill.sop_markdown && (
            <Button size="sm" variant="tertiary" onClick={() => download(`${slug}-work-instruction.md`, skill.sop_markdown)} data-testid="sop-download">
              Download .md
            </Button>
          )
        }
      >
        {/* Lines of about 70 characters read best; the card keeps the column's width. */}
        <article className="flex flex-col gap-vesper-3 rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary p-vesper-6 [&>*]:max-w-[70ch]" data-testid="sop-article">
          {skill.sop_markdown ? (
            <ReactMarkdown remarkPlugins={[remarkGfm]} components={MD}>
              {skill.sop_markdown}
            </ReactMarkdown>
          ) : (
            <Typography variant="copy-sm" className="text-vesper-text-tertiary">
              No work instruction yet. It is written when the video is processed.
            </Typography>
          )}
        </article>
      </Section>

      <Section id="lesson-quiz" title="Quiz" testId="lesson-quiz-preview">
        {skill.quiz.length ? (
          <ol className="flex flex-col gap-vesper-3">
            {skill.quiz.map((q, i) => (
              <li key={i} className="flex flex-col gap-vesper-2 rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary p-vesper-4">
                <Typography variant="copy-sm" className="flex gap-vesper-3 text-vesper-text-primary">
                  <span className="font-vesper-mono text-vesper-text-tertiary">{two(i + 1)}</span>
                  {q.q}
                </Typography>
                <ul className="flex flex-col gap-vesper-1 pl-vesper-7">
                  {q.choices.map((c, ci) => (
                    <li key={ci} className="flex flex-wrap items-center gap-vesper-2">
                      <Typography as="span" variant="copy-sm" className={ci === q.answer ? 'text-vesper-text-primary' : 'text-vesper-text-secondary'}>
                        {c}
                      </Typography>
                      {ci === q.answer && (
                        <Tag size="sm" variant="success-subtle">
                          Right answer
                        </Tag>
                      )}
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ol>
        ) : (
          <Typography variant="copy-sm" className="text-vesper-text-tertiary">
            No quiz for this lesson.
          </Typography>
        )}
      </Section>
    </div>
  )
}
