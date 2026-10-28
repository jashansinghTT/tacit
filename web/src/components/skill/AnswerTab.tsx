import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, Keyboard, Play, Send } from 'lucide-react'
import { api, type QA, type Skill } from '@/lib/api'
import { qk } from '@/lib/api/queries'
import { useMicrophone, useSpeaker } from '@/lib/media'
import { fmtClock } from '@/lib/format'
import { Button, EmptyState, toast } from '@/components/ui'
import { Caption, TalkButton } from '@/components/speech/Speech'
import { Section } from './Section'

function QuestionCard({ skill, q, onSaved }: { skill: Skill; q: QA; onSaved: (s: Skill) => void }) {
  const step = skill.steps.find((s) => s.id === q.step_id)
  const [draft, setDraft] = useState('')
  const [typing, setTyping] = useState(false)
  const [busy, setBusy] = useState<'stt' | 'save' | null>(null)
  const speaker = useSpeaker()
  const step_index = step?.index
  const send = async (input: { audio?: Blob; text?: string }) => {
    setBusy(input.audio ? 'stt' : 'save')
    try {
      const r = await api.answer(skill.id, { ...input, step_index, question: q.question })
      setDraft(r.text)
      onSaved(r.skill)
      toast.ok('Answer saved', step ? `Step ${step.index}, "${step.title}", now explains it in the expert's words.` : undefined)
    } catch (e) {
      toast.error('Could not save the answer', (e as Error).message)
    } finally {
      setBusy(null)
    }
  }
  const mic = useMicrophone({ onUtterance: (wav) => void send({ audio: wav }) })
  const save = () => {
    if (draft.trim()) void send({ text: draft.trim() })
  }
  return (
    <article className="py-8" data-testid={`question-${q.id ?? q.step_id}`}>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-fg-subtle">
        {step && (
          <span>
            Step {step.index} · {step.title}
          </span>
        )}
        <span className="telemetry text-fg-faint">at {fmtClock(q.t)}</span>
      </div>
      <p className="mt-3 text-lg leading-snug tracking-[-0.01em] text-fg">{q.question}</p>
      <button
        onClick={() => speaker.say({ id: q.id ?? q.step_id, text: q.question, audio: q.question_audio ?? null, who: 'Coach' })}
        className="mt-2 inline-flex items-center gap-1.5 text-xs text-fg-subtle hover:text-fg disabled:hover:text-fg-subtle"
        disabled={!q.question_audio}
      >
        <Play className="size-3 fill-current" /> {q.question_audio ? 'Play the question' : 'No audio for this question'}
      </button>
      <Caption text={speaker.playing ? speaker.current?.text : null} who="Coach" speaking className="mt-3" />
      {step?.why_source === 'inferred' && (
        <p className="mt-5 border-l border-line-strong pl-4 text-[13px] leading-relaxed text-fg-subtle">
          <span className="text-fg-muted">The model's guess:</span> {step.why}
        </p>
      )}
      <div className="mt-6 space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <TalkButton state={mic.state} level={mic.level} onBegin={() => void mic.begin()} onEnd={mic.end} disabled={busy !== null} />
          <Button size="sm" variant="ghost" icon={<Keyboard className="size-3.5" />} onClick={() => setTyping((t) => !t)}>
            Type instead
          </Button>
        </div>
        {(typing || draft || busy === 'stt') && (
          <div className="space-y-3">
            <textarea
              value={busy === 'stt' ? 'Transcribing with Whisper on chip 1…' : draft}
              onChange={(e) => setDraft(e.target.value)}
              rows={2}
              disabled={busy === 'stt'}
              placeholder="Say it the way you would explain it to a new hire."
              aria-label="Your answer"
              className="w-full resize-none rounded-lg bg-transparent p-3 text-[13px] text-fg shadow-[inset_0_0_0_1px_var(--color-line-strong)] outline-none placeholder:text-fg-faint focus:shadow-[inset_0_0_0_1px_var(--color-line-bright)]"
            />
            <div className="flex items-center justify-end gap-3">
              <Button size="sm" variant="primary" icon={<Send className="size-3.5" />} onClick={save} loading={busy === 'save'} disabled={!draft.trim() || busy === 'stt'} data-testid="save-answer">
                Save answer
              </Button>
            </div>
          </div>
        )}
      </div>
    </article>
  )
}

/** The expert answers the coach's pending "why" questions by voice; each answer joins its step. */
export function AnswerTab({ skill }: { skill: Skill }) {
  const qc = useQueryClient()
  const pending = skill.qa.filter((q) => !q.answer)
  const answered = skill.qa.filter((q) => q.answer)
  const onSaved = (s: Skill) => qc.setQueryData(qk.skill(skill.id), s)
  return (
    <div className="grid gap-x-12 gap-y-14 xl:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
      <Section title={`Waiting for ${skill.expert.name.split(' ')[0]}`} meta={<span className="telemetry">{pending.length} open</span>} data-testid="pending-questions">
        {pending.length === 0 ? (
          <EmptyState icon={<CheckCircle2 className="size-5 text-ok" />} title="Every question has an answer" className="border-t border-line">
            The lesson and the tutor use these answers in the expert's own words.
          </EmptyState>
        ) : (
          <div className="divide-y divide-line border-t border-line">
            {pending.map((q, i) => (
              <QuestionCard key={`${q.id}-${i}`} skill={skill} q={q} onSaved={onSaved} />
            ))}
          </div>
        )}
      </Section>
      <Section as="aside" title="Answered" meta={`${answered.length} answers in the expert's words`}>
        <ul className="divide-y divide-line border-t border-line">
          {answered.map((q, i) => {
            const step = skill.steps.find((s) => s.id === q.step_id)
            return (
              <li key={`${q.id}-${i}`} className="py-5">
                <div className="text-[11px] text-fg-subtle">{step ? `Step ${step.index} · ${step.title}` : q.step_id}</div>
                <div className="mt-1.5 text-[13px] text-fg-muted">{q.question}</div>
                <div className="mt-2 border-l border-line-strong pl-3 text-[13px] text-fg italic">"{q.answer}"</div>
              </li>
            )
          })}
          {answered.length === 0 && <li className="py-10 text-xs text-fg-subtle">No answers yet.</li>}
        </ul>
      </Section>
    </div>
  )
}
