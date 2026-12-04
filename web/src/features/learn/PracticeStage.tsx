// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useRef } from 'react'
import { Button } from '@tenstorrent/vesper/button'
import { Checkmark, Lock } from '@tenstorrent/vesper/icons'
import { ProgressBar } from '@tenstorrent/vesper/progress-bar'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { Typography } from '@tenstorrent/vesper/typography'
import { cn } from '@/lib/cn'
import { fmtMs } from '@/lib/format'
import { MONO_STATUS } from '@/components/step/status'
import { useLessonCtx } from './context'
import { coverFit, drawHands, fitCanvas } from './overlay'
import { firstName } from './StepDetail'
import { StepVideo } from './StepVideo'
import { useLesson } from './store'
import { withTrainee } from './trainee'
import { usePractice, type LiveHands } from './usePractice'

/** The trainee's tracked hands over their mirrored camera view, fading out when the data is stale. */
function HandsCanvas({ hands }: { hands: React.MutableRefObject<LiveHands | null> }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    let raf = 0
    const tick = () => {
      raf = requestAnimationFrame(tick)
      const c = ref.current
      const ctx = c?.getContext('2d')
      if (!c || !ctx) return
      const { w, h, dpr } = fitCanvas(c)
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      ctx.clearRect(0, 0, w, h)
      const live = hands.current
      if (!live) return
      const age = performance.now() - live.at
      if (age > 900) return
      ctx.globalAlpha = age < 400 ? 1 : 1 - (age - 400) / 500
      drawHands(ctx, live.hands, coverFit(live.size[0], live.size[1], w, h, true))
      ctx.globalAlpha = 1
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [hands])
  return <canvas ref={ref} className="pointer-events-none absolute inset-0 size-full" aria-hidden data-testid="trainee-overlay" />
}

/** Words for a match score, so the number is never the only signal. */
function matchWord(v: number) {
  return v >= 0.8 ? 'close match' : v >= 0.6 ? 'getting there' : 'keep adjusting'
}

const OVER = 'rounded-vesper-1 bg-vesper-static-black/85 font-vesper-mono text-[0.6875rem] text-vesper-static-white'

/** Practise: do the step on camera; the box lines your hands up with the expert's and scores the match live. */
export function PracticeStage() {
  const { lesson, step } = useLessonCtx()
  const practice = useLesson((s) => s.practice)
  const goStep = useLesson((s) => s.goStep)
  const openQuiz = useLesson((s) => s.openQuiz)
  const video = useRef<HTMLVideoElement>(null)
  const p = usePractice(video)
  const live = p.state === 'live'
  const mine = practice[step.index]
  const name = firstName(lesson.expert.name)
  const last = step.index >= lesson.steps.length

  useEffect(() => {
    if (video.current && p.stream && video.current.srcObject !== p.stream) {
      video.current.srcObject = p.stream
      void video.current.play().catch(() => undefined)
    }
  }, [p.stream])

  const score = p.feedback?.score ?? null
  const phase = p.feedback?.phase ?? 0

  return (
    <div className="flex flex-col gap-vesper-4" data-testid="practice-stage" data-state={p.state}>
      <div className="relative aspect-video overflow-hidden rounded-vesper-2 bg-tt-robotics-media">
        <video
          ref={video}
          muted
          playsInline
          autoPlay
          aria-label="Your camera, mirrored"
          className={cn('absolute inset-0 size-full -scale-x-100 object-cover transition-opacity duration-vesper-default', p.stream ? 'opacity-100' : 'opacity-0')}
          data-testid="practice-camera"
        />
        {p.stream && <HandsCanvas hands={p.hands} />}

        {!p.stream && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-vesper-4 px-vesper-8 text-center">
            <Typography as="h3" variant="heading-xs" className="text-vesper-static-white">
              Practise step {step.index} on camera
            </Typography>
            <Typography variant="copy-sm" className="max-w-md text-vesper-static-white/80">
              Do the step in front of your camera. TT-Robotics tracks your hands, lines your motion up with {name}'s and gives you one thing to fix at a time.
            </Typography>
            {p.error && (
              <Typography variant="copy-sm" role="alert" className="rounded-vesper-1 bg-vesper-static-black/85 px-vesper-3 py-vesper-2 text-vesper-static-white" data-testid="practice-error">
                {p.error}
              </Typography>
            )}
            <Button variant="primary" onClick={() => withTrainee(() => void p.start())} disabled={p.state === 'starting'} data-testid="practice-start">
              {p.state === 'starting' ? 'Starting the camera' : 'Start camera'}
            </Button>
            <Typography variant="copy-xs" className="flex items-center gap-vesper-1 text-vesper-static-white/70">
              <Lock className="size-3.5" aria-hidden /> Frames are analysed on this box and not stored.
            </Typography>
          </div>
        )}

        {p.stream && (
          <>
            <div className="pointer-events-none absolute top-vesper-3 left-vesper-3 flex items-center gap-vesper-2">
              <span className={cn(OVER, 'px-vesper-2 py-vesper-1 uppercase')} data-testid="practice-live">
                {live ? 'Live' : 'Connecting'}
              </span>
              {p.latency != null && <span className={cn(OVER, 'px-vesper-2 py-vesper-1')}>{fmtMs(p.latency)} a frame</span>}
            </div>
            <div className="absolute top-vesper-3 right-vesper-3 w-[32%] min-w-44 overflow-hidden rounded-vesper-1 border border-vesper-static-white/30">
              <StepVideo testId="practice-expert" className="w-full" />
              <span className={cn(OVER, 'pointer-events-none absolute bottom-vesper-1 left-vesper-1 px-vesper-1')}>
                {name} · step {step.index}
              </span>
            </div>
            {p.hint && !p.celebrate && (
              <div className="absolute inset-x-0 bottom-0 flex justify-center p-vesper-4">
                <p className="max-w-xl rounded-vesper-2 bg-vesper-static-black/85 px-vesper-4 py-vesper-3 text-[0.9375rem] leading-vesper-normal text-vesper-static-white" data-testid="practice-hint">
                  {p.hint}
                </p>
              </div>
            )}
            {p.celebrate && (
              <div className="absolute inset-0 grid place-items-center" data-testid="step-done-banner">
                <div className="flex items-center gap-vesper-3 rounded-vesper-2 bg-vesper-static-black/90 px-vesper-5 py-vesper-4">
                  <Checkmark className="size-6 text-vesper-icon-success" aria-hidden />
                  <span className="flex flex-col">
                    <span className="text-[0.9375rem] text-vesper-static-white">Step {p.celebrate.step} done</span>
                    <span className="font-vesper-mono text-[0.75rem] text-vesper-static-white/80">match {Math.round(p.celebrate.score * 100)}%</span>
                  </span>
                </div>
              </div>
            )}
          </>
        )}
      </div>
      {/* One polite announcement for hints and finished steps; the overlay above is for sighted trainees. */}
      <span role="status" className="sr-only">
        {p.celebrate ? `Step ${p.celebrate.step} done, match ${Math.round(p.celebrate.score * 100)} percent.` : (p.hint ?? '')}
      </span>

      <section className="flex flex-col gap-vesper-4 rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary p-vesper-4" aria-label="Your match" data-testid="practice-hud">
        <div className="grid gap-vesper-6 sm:grid-cols-2">
          <div className="flex flex-col gap-vesper-2" data-testid="score-ring">
            <div className="flex items-baseline justify-between gap-vesper-2">
              <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
                Match with {name}
              </Typography>
              <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary">
                {score === null ? '' : matchWord(score)}
              </Typography>
            </div>
            <Typography as="span" variant="heading-md" className="font-vesper-mono tabular-nums" data-testid="match-score">
              {score === null ? '---' : `${Math.round(score * 100)}%`}
            </Typography>
            <ProgressBar size="sm" value={score === null ? 0 : score * 100} aria-label="Live match score" />
          </div>
          <div className="flex flex-col gap-vesper-2" data-testid="phase-bar">
            <div className="flex items-baseline justify-between gap-vesper-2">
              <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
                Through the step
              </Typography>
              <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary">
                done past 85%
              </Typography>
            </div>
            <Typography as="span" variant="heading-md" className="font-vesper-mono tabular-nums">
              {live ? `${Math.round(phase * 100)}%` : '---'}
            </Typography>
            <ProgressBar size="sm" value={phase * 100} aria-label="How far through the step you are" />
          </div>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-vesper-3 border-t border-vesper-border-tertiary pt-vesper-4">
          <Typography as="div" variant="copy-sm" className="min-w-0 text-vesper-text-secondary">
            {live ? (
              score === null ? (
                'Waiting for your hands.'
              ) : (
                <>Best on this step: {Math.round((mine?.best ?? 0) * 100)}%. A step is done past 85% with a match above 55%.</>
              )
            ) : p.saving ? (
              <StatusIndicator as="span" state="progress" animated label="Saving your progress" className={MONO_STATUS} data-testid="practice-saving" />
            ) : p.finished ? (
              <span data-testid="practice-finished">Every step practised. Take the quiz to finish the lesson.</span>
            ) : p.saved ? (
              <span data-testid="practice-saved">
                Saved: {p.saved.steps_done} of {lesson.steps.length} steps practised, best match {Math.round(p.saved.best_score * 100)}%.
              </span>
            ) : (
              'Start the camera to get a live score.'
            )}
          </Typography>
          <div className="flex items-center gap-vesper-2">
            {live && !last && (
              <Button size="sm" variant="ghost" onClick={() => goStep(step.index + 1)} data-testid="practice-skip">
                Skip step
              </Button>
            )}
            {(p.finished || (live && last)) && (
              <Button size="sm" variant="subtle" onClick={openQuiz} data-testid="practice-quiz">
                Take the quiz
              </Button>
            )}
            {live && (
              <Button size="sm" variant="tertiary" onClick={p.stop} data-testid="practice-stop">
                Stop and save
              </Button>
            )}
          </div>
        </div>
      </section>
    </div>
  )
}
