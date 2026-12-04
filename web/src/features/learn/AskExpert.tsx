// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Chip } from '@tenstorrent/vesper/chip'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { ArrowUp, Microphone, Stop } from '@tenstorrent/vesper/icons'
import { ProgressBar } from '@tenstorrent/vesper/progress-bar'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { Tag } from '@tenstorrent/vesper/tag'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Typography } from '@tenstorrent/vesper/typography'
import { cn } from '@/lib/cn'
import { fmtMs } from '@/lib/format'
import { useMicrophone } from '@/lib/media'
import { useApp } from '@/lib/store'
import { MONO_STATUS } from '@/components/step/status'
import { useLessonCtx } from './context'
import { useNarration } from './narration'
import { firstName } from './StepDetail'
import { useLesson } from './store'
import { splitSentences, useTutor, type Turn } from './useTutor'

function lowerFirst(s: string) {
  return s ? s[0].toLowerCase() + s.slice(1) : s
}

// Starter questions in the lesson's language (`{n}` is the step number).
const SUGGEST: Record<string, [string, string, string]> = {
  es: ['¿Por qué se hace así el paso {n}?', '¿Cuál es el error más común en el paso {n}?', '¿Cómo sé que hice bien el paso {n}?'],
  fr: ["Pourquoi l'étape {n} se fait-elle ainsi ?", "Quelle est l'erreur la plus courante à l'étape {n} ?", "Comment savoir si l'étape {n} est bien faite ?"],
  de: ['Warum macht man Schritt {n} so?', 'Was ist der häufigste Fehler bei Schritt {n}?', 'Woran erkenne ich, dass Schritt {n} richtig ist?'],
  pt: ['Por que o passo {n} é feito assim?', 'Qual é o erro mais comum no passo {n}?', 'Como sei que fiz o passo {n} certo?'],
  hi: ['चरण {n} ऐसे क्यों किया जाता है?', 'चरण {n} में सबसे आम गलती क्या है?', 'मुझे कैसे पता चलेगा कि चरण {n} सही हुआ?'],
  zh: ['为什么第{n}步要这样做？', '第{n}步最常见的错误是什么？', '我怎么知道第{n}步做对了？'],
  ja: ['なぜステップ{n}はこのやり方なのですか？', 'ステップ{n}でよくある間違いは何ですか？', 'ステップ{n}が正しくできたかどうやって分かりますか？'],
  ko: ['왜 {n}단계는 이렇게 하나요?', '{n}단계에서 가장 흔한 실수는 무엇인가요?', '{n}단계를 제대로 했는지 어떻게 알 수 있나요?'],
}

function suggestionsFor(lang: string, title: string, n: number): string[] {
  const t = SUGGEST[lang]
  if (t) return t.map((q) => q.replace('{n}', String(n)))
  return [`Why ${lowerFirst(title)}?`, `What is the most common mistake in step ${n}?`, `How do I know step ${n} is done right?`]
}

/** A tutor source id as a chip: `st3` is step 3; `qa:…` is one of the expert's own answers. */
function Sources({ sources, expert, onStep }: { sources: string[]; expert: string; onStep: (n: number) => void }) {
  const steps = [...new Set(sources.filter((s) => /^st\d+$/.test(s)).map((s) => Number(s.slice(2))))]
  const answers = sources.filter((s) => s.startsWith('qa:')).length
  if (!steps.length && !answers) return null
  return (
    <div className="flex flex-wrap items-center gap-vesper-1" aria-label="Where the answer comes from" role="group">
      {steps.map((n) => (
        <Chip key={n} size="sm" onChange={() => onStep(n)} aria-label={`Go to step ${n}`} data-testid="tutor-source">
          Step {n}
        </Chip>
      ))}
      {answers > 0 && (
        <Tag size="sm" variant="accent-subtle">
          {answers === 1 ? `${expert}'s answer` : `${answers} of ${expert}'s answers`}
        </Tag>
      )}
    </div>
  )
}

function Answer({ turn, expert, onReplay, onRetry, onStep }: { turn: Turn; expert: string; onReplay: () => void; onRetry: () => void; onStep: (n: number) => void }) {
  const sentences = useMemo(() => splitSentences(turn.answer), [turn.answer])
  return (
    <div className="flex flex-col gap-vesper-2" data-testid="tutor-answer" data-status={turn.status} data-voicing={turn.voicing} lang={turn.lang}>
      <Typography as="span" variant="label-xs" className="text-vesper-text-tertiary">
        Tutor · from {expert}'s record
      </Typography>
      {turn.status === 'error' ? (
        <Admonition variant="danger" size="sm" role="alert" cta={turn.question ? { children: 'Try again', onClick: onRetry } : undefined} data-testid="tutor-error">
          {turn.error ?? 'The tutor did not answer.'}
        </Admonition>
      ) : (
        <Typography variant="copy-sm" className="text-vesper-text-primary" data-testid="tutor-answer-text">
          {sentences.map((s, i) => (
            <span
              key={i}
              className={cn(
                'transition-colors duration-vesper-fast',
                turn.speaking === i ? 'underline decoration-vesper-border-accent-base decoration-2 underline-offset-4' : turn.speaking !== null && 'text-vesper-text-secondary',
              )}
            >
              {s}
            </span>
          ))}
          {turn.status === 'streaming' && !turn.answer && <span className="text-vesper-text-tertiary">{turn.transcribing ? 'Listening to your question…' : 'Thinking…'}</span>}
        </Typography>
      )}
      {turn.status === 'done' && (
        <div className="flex flex-wrap items-center gap-x-vesper-3 gap-y-vesper-1">
          <Sources sources={turn.sources} expert={expert} onStep={onStep} />
          {turn.voicing && <StatusIndicator as="span" state="progress" animated label="Voicing on chip 1" className={MONO_STATUS} data-testid="tutor-voicing" />}
          {turn.speaking !== null && !turn.voicing && <StatusIndicator as="span" state="ready" label="Speaking" className={MONO_STATUS} data-testid="tutor-speaking" />}
          {!turn.voicing && turn.speaking === null && turn.audio.length > 0 && (
            <TextButton size="sm" variant="subtle" onClick={onReplay} data-testid="tutor-replay">
              Play again
            </TextButton>
          )}
          {turn.ms != null && (
            <Typography as="span" variant="label-xs-mono" className="ml-auto text-vesper-text-tertiary">
              {fmtMs(turn.ms)}
            </Typography>
          )}
        </div>
      )}
    </div>
  )
}

function Question({ turn }: { turn: Turn }) {
  return (
    <div className="flex justify-end" data-testid="tutor-question">
      <div className="flex max-w-[85%] flex-col gap-vesper-half rounded-vesper-3 rounded-br-vesper-1 bg-vesper-background-accent-base px-vesper-3 py-vesper-2">
        {turn.voice && (
          <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
            {turn.transcribing ? 'Transcribing on chip 1' : 'You said'}
          </Typography>
        )}
        <Typography as="span" variant="copy-sm" className="text-vesper-text-primary" lang={turn.lang}>
          {turn.question || (turn.transcribing ? '…' : '')}
        </Typography>
      </div>
    </div>
  )
}

/**
 * "Ask the expert" (design brief 9), built like TT Studio's chat: the tutor answers from the
 * expert's recording and answers, by text or voice, and speaks each sentence as it is written.
 * `header` is false inside the narrow-screen sheet, which has its own title.
 */
export function AskExpert({ className, header = true }: { className?: string; header?: boolean }) {
  const { lesson, step } = useLessonCtx()
  const goStep = useLesson((s) => s.goStep)
  const lang = useApp((s) => s.lang)
  const tutor = useTutor(lesson.skill_id)
  const [text, setText] = useState('')
  const scroller = useRef<HTMLDivElement>(null)
  const mic = useMicrophone({
    silenceMs: 1300,
    onUtterance: (wav) => void tutor.ask({ audio: wav, filename: 'question.wav' }, lang),
  })
  const recording = mic.state === 'recording'
  const expert = firstName(lesson.expert.name)

  // While the trainee asks or the answer is spoken, the lesson's own voice and auto-advance wait.
  const active = recording || tutor.busy || tutor.turns.some((t) => t.speaking !== null || (t.voicing && t.status !== 'error'))
  const setTutorActive = useLesson((s) => s.setTutorActive)
  useEffect(() => {
    setTutorActive(active)
    if (active && useNarration.getState().status === 'playing') useNarration.getState().pause()
  }, [active, setTutorActive])
  useEffect(() => () => setTutorActive(false), [setTutorActive])

  useEffect(() => {
    const el = scroller.current
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' })
  }, [tutor.turns])

  // Release the microphone once a question is recorded, so the browser's mic indicator goes off.
  const recorded = useRef(false)
  const stopMic = mic.stop
  useEffect(() => {
    if (mic.state === 'recording') recorded.current = true
    else if (mic.state === 'listening' && recorded.current) {
      recorded.current = false
      stopMic()
    }
  }, [mic.state, stopMic])

  const suggestions = useMemo(() => suggestionsFor(lesson.lang, step.title, step.index), [lesson.lang, step.title, step.index])
  const lastDone = [...tutor.turns].reverse().find((t) => t.status === 'done')

  const submit = (e?: FormEvent) => {
    e?.preventDefault()
    const q = text.trim()
    if (!q || tutor.busy) return
    setText('')
    void tutor.ask({ question: q }, lang)
  }

  return (
    <section className={cn('flex min-h-0 flex-col', className)} aria-labelledby={header ? 'ask-title' : undefined} aria-label={header ? undefined : 'Ask the expert'} data-testid="ask-expert">
      {header && (
        <div className="flex flex-col gap-vesper-1 border-b border-vesper-border-tertiary px-vesper-4 py-vesper-4">
          <Typography as="h2" id="ask-title" variant="heading-xs">
            Ask the expert
          </Typography>
          <Typography variant="copy-xs" className="text-vesper-text-tertiary">
            Answers come from {expert}'s recording and answers, written by gpt-oss-20b on chip 2 and spoken on chip 1.
          </Typography>
        </div>
      )}

      <div ref={scroller} tabIndex={0} aria-label="Conversation" className="flex min-h-56 flex-1 flex-col gap-vesper-5 overflow-y-auto px-vesper-4 py-vesper-4 outline-none focus-visible:shadow-vesper-focus-ring" data-testid="tutor-log">
        {tutor.turns.length === 0 ? (
          <div className="mt-auto flex flex-col gap-vesper-3">
            <Typography variant="copy-sm" className="text-vesper-text-secondary">
              Stuck on a step? Ask why {expert} does it this way, by voice or by typing.
            </Typography>
            <ul className="flex flex-col gap-vesper-2" lang={lesson.lang}>
              {suggestions.map((s) => (
                <li key={s}>
                  <button
                    type="button"
                    disabled={tutor.busy}
                    onClick={() => void tutor.ask({ question: s }, lang)}
                    className="w-full rounded-vesper-2 border border-vesper-border-tertiary bg-vesper-background-secondary px-vesper-3 py-vesper-2 text-left font-vesper-sans text-[0.8125rem] leading-vesper-normal text-vesper-text-secondary outline-none transition-colors duration-vesper-fast hover:bg-vesper-tint-neutral-200 hover:text-vesper-text-primary focus-visible:shadow-vesper-focus-ring disabled:opacity-50"
                    data-testid="tutor-suggestion"
                  >
                    {s}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ) : (
          tutor.turns.map((t) => (
            <div key={t.id} className="flex flex-col gap-vesper-3">
              {(t.question || t.voice) && <Question turn={t} />}
              <Answer turn={t} expert={expert} onReplay={() => tutor.replay(t.id)} onRetry={() => tutor.retry(t.id)} onStep={goStep} />
            </div>
          ))
        )}
      </div>
      <span role="status" className="sr-only">
        {lastDone ? `The tutor answered: ${lastDone.answer}` : ''}
      </span>

      <div className="flex flex-col gap-vesper-2 border-t border-vesper-border-tertiary p-vesper-3">
        {recording && (
          <div className="flex items-center gap-vesper-3" data-testid="tutor-recording">
            <StatusIndicator as="span" state="error" animated label="Listening" className={MONO_STATUS} />
            <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
              Stop when you are done, or just pause.
            </Typography>
            <ProgressBar size="sm" value={Math.round(mic.level * 100)} aria-label="Microphone level" className="ml-auto w-16" />
          </div>
        )}
        {mic.error && (
          <Typography variant="copy-xs" className="text-vesper-text-error" role="alert">
            {mic.error}
          </Typography>
        )}
        <form
          onSubmit={submit}
          className="flex flex-col gap-vesper-1 rounded-vesper-3 border border-vesper-border-secondary bg-vesper-background-primary p-vesper-2 focus-within:border-vesper-border-accent-base"
        >
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                submit()
              }
            }}
            rows={2}
            placeholder={`Ask ${expert} a question`}
            aria-label="Your question"
            data-testid="tutor-input"
            className="block max-h-28 w-full resize-none bg-transparent px-vesper-2 py-vesper-1 font-vesper-sans text-[0.875rem] leading-vesper-normal text-vesper-text-primary outline-none placeholder:text-vesper-text-tertiary"
          />
          <div className="flex items-center justify-between">
            <IconButton
              type="button"
              size="sm"
              variant={recording ? 'danger' : 'ghost'}
              icon={recording ? <Stop /> : <Microphone />}
              onClick={() => (recording ? mic.end() : void mic.begin())}
              disabled={tutor.busy && !recording}
              aria-pressed={recording}
              aria-label={recording ? 'Stop and send the question' : 'Ask by voice'}
              data-testid="tutor-mic"
            />
            {tutor.busy ? (
              <IconButton type="button" size="sm" variant="subtle" icon={<Stop />} onClick={tutor.cancel} aria-label="Stop the answer" data-testid="tutor-cancel" />
            ) : (
              <IconButton type="submit" size="sm" variant="primary" icon={<ArrowUp />} disabled={!text.trim()} aria-label="Send" data-testid="tutor-send" />
            )}
          </div>
        </form>
      </div>
    </section>
  )
}
