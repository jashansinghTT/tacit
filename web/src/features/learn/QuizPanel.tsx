// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { ArrowLeft } from '@tenstorrent/vesper/icons'
import { RadioGroup } from '@tenstorrent/vesper/radio-group'
import { Tag } from '@tenstorrent/vesper/tag'
import { Typography } from '@tenstorrent/vesper/typography'
import { ApiError } from '@/lib/api'
import { learnApi } from '@/lib/api/learn'
import { useApp } from '@/lib/store'
import { useLessonCtx } from './context'
import { firstName } from './StepDetail'
import { useLesson } from './store'
import { useTrainee, withTrainee } from './trainee'

interface Result {
  score: number
  passed: boolean
  at: Date
}

const day = (d: Date) => d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })

/** The last stop in the rail: a few questions from the lesson; two out of three right passes. */
export function QuizPanel() {
  const { lesson } = useLessonCtx()
  const lang = useApp((s) => s.lang)
  const trainee = useTrainee((s) => s.name)
  const goStep = useLesson((s) => s.goStep)
  const qc = useQueryClient()
  const quiz = lesson.quiz
  const [answers, setAnswers] = useState<(number | null)[]>(() => quiz.map(() => null))
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const answered = answers.filter((a) => a !== null).length
  const ready = answered === quiz.length
  const right = quiz.filter((q, i) => answers[i] === q.answer).length
  const resultRef = useRef<HTMLDivElement>(null)
  // The result sits under the questions: bring it into view when it arrives.
  useEffect(() => {
    if (result) resultRef.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  }, [result])

  const save = async () => {
    setBusy(true)
    setError(null)
    const L = useLesson.getState()
    const picks = answers.map((a) => a ?? -1)
    try {
      let sid = await L.ensureSession(lang)
      let r: { score: number; passed: boolean }
      try {
        r = await learnApi.complete(sid, picks)
      } catch (e) {
        // The backend forgets sessions when it restarts; open a fresh one and try once more.
        if (!(e instanceof ApiError) || e.status !== 404) throw e
        L.dropSession()
        sid = await L.ensureSession(lang)
        r = await learnApi.complete(sid, picks)
      }
      setResult({ score: r.score, passed: r.passed, at: new Date() })
      void qc.invalidateQueries({ queryKey: ['learn'] })
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const retry = () => {
    setAnswers(quiz.map(() => null))
    setResult(null)
  }

  return (
    <section className="flex flex-col gap-vesper-6" data-testid="quiz" aria-labelledby="quiz-title" lang={lesson.lang}>
      <div className="flex flex-wrap items-end justify-between gap-vesper-3">
        <div className="flex flex-col gap-vesper-1">
          <Typography as="h2" id="quiz-title" variant="heading-sm">
            Quiz
          </Typography>
          <Typography variant="copy-sm" className="text-vesper-text-secondary">
            {quiz.length
              ? `${quiz.length} question${quiz.length === 1 ? '' : 's'} from ${firstName(lesson.expert.name)}'s lesson. Two out of three right passes.`
              : 'This lesson has no quiz. Finish it to record that you passed.'}
          </Typography>
        </div>
        {!result && quiz.length > 0 && (
          <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary" data-testid="quiz-count">
            {answered}/{quiz.length} answered
          </Typography>
        )}
      </div>

      {quiz.length > 0 && (
        <ol className="flex flex-col gap-vesper-4">
          {quiz.map((q, qi) => {
            const pick = answers[qi]
            const correct = pick === q.answer
            return (
              <li key={qi} className="flex flex-col gap-vesper-3 rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary p-vesper-4" data-testid={`quiz-q-${qi}`}>
                <Typography as="p" id={`quiz-q-${qi}-text`} variant="copy-md" className="flex gap-vesper-3 text-vesper-text-primary">
                  <span className="font-vesper-mono text-vesper-text-tertiary">{String(qi + 1).padStart(2, '0')}</span>
                  {q.q}
                </Typography>
                {result ? (
                  // Answered: the choices as plain text at full contrast, the trainee's pick and the right one tagged.
                  <ul className="flex flex-col gap-vesper-2 pl-vesper-6" aria-labelledby={`quiz-q-${qi}-text`} data-testid={`quiz-q-${qi}-choices`}>
                    {q.choices.map((c, ci) => (
                      <li key={ci} className="flex flex-wrap items-center gap-vesper-2">
                        <Typography as="span" variant="copy-sm" className={ci === q.answer || ci === pick ? 'text-vesper-text-primary' : 'text-vesper-text-secondary'}>
                          {c}
                        </Typography>
                        {ci === pick && (
                          <Tag size="sm" variant={correct ? 'success-subtle' : 'danger-subtle'}>
                            Your answer
                          </Tag>
                        )}
                        {ci === q.answer && ci !== pick && (
                          <Tag size="sm" variant="success-subtle">
                            Right answer
                          </Tag>
                        )}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <RadioGroup
                    name={`quiz-${qi}`}
                    size="sm"
                    aria-labelledby={`quiz-q-${qi}-text`}
                    disabled={busy}
                    options={q.choices.map((c, ci) => ({ value: String(ci), label: c, id: `quiz-q-${qi}-c-${ci}` }))}
                    value={pick === null ? '' : String(pick)}
                    onChange={(v) => setAnswers((a) => a.map((x, i) => (i === qi ? Number(v) : x)))}
                    className="pl-vesper-6"
                    data-testid={`quiz-q-${qi}-choices`}
                  />
                )}
                {result && (
                  <div className="flex flex-col gap-vesper-1 border-l-2 pl-vesper-4 data-[ok=true]:border-vesper-border-success-base data-[ok=false]:border-vesper-border-error-base" data-ok={correct} data-testid={`quiz-q-${qi}-mark`}>
                    <Typography variant="label-sm" className={correct ? 'text-vesper-text-success' : 'text-vesper-text-error'}>
                      {correct ? 'Right' : `Not quite. The answer is: ${q.choices[q.answer]}`}
                    </Typography>
                    {q.explain && (
                      <Typography variant="copy-sm" className="text-vesper-text-secondary">
                        {q.explain}
                      </Typography>
                    )}
                  </div>
                )}
              </li>
            )
          })}
        </ol>
      )}

      {error && (
        <Admonition variant="danger" size="sm" role="alert" data-testid="quiz-error">
          The quiz was not saved: {error}
        </Admonition>
      )}

      {result ? (
        <div ref={resultRef} role="status" className="flex scroll-mt-vesper-6 flex-col gap-vesper-4" data-testid="quiz-result" data-passed={result.passed}>
          {result.passed ? (
            <Admonition variant="success" data-testid="quiz-passed">
              Passed · {day(result.at)} · {quiz.length ? `${right} of ${quiz.length} right` : 'no questions'}. Saved for {trainee}; it shows on the Progress tab.
            </Admonition>
          ) : (
            <Admonition variant="warning" cta={{ children: 'Try again', onClick: retry }} data-testid="quiz-failed">
              {right} of {quiz.length} right; two out of three passes. Read the explanations, watch the steps they point to again, and try once more.
            </Admonition>
          )}
          <div className="flex flex-wrap items-center justify-between gap-vesper-3">
            <Button variant="tertiary" size="sm" iconLeft={<ArrowLeft />} onClick={() => goStep(1)} data-testid="quiz-review">
              Watch the steps again
            </Button>
            {result.passed && (
              <Button as={Link} to="/lessons" variant="subtle" size="sm" data-testid="quiz-lessons">
                All lessons
              </Button>
            )}
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-vesper-3">
          <Button variant="tertiary" size="sm" iconLeft={<ArrowLeft />} onClick={() => goStep(lesson.steps.length)}>
            Back to the steps
          </Button>
          <Button variant="primary" onClick={() => withTrainee(() => void save())} disabled={!ready || busy} title={ready ? undefined : 'Answer every question first'} data-testid="quiz-submit">
            {busy ? 'Saving' : quiz.length ? 'Submit answers' : 'Finish the lesson'}
          </Button>
        </div>
      )}
    </section>
  )
}
