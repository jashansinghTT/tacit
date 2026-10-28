import { useEffect, useRef, useState, type FormEvent } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { Bot, Loader2, Send, Volume2 } from 'lucide-react'
import { cn } from '@/lib/cn'
import type { MicState } from '@/lib/media'
import { ChipTag, IconButton, Switch, TextInput } from '@/components/ui'
import { Caption, TalkButton } from '@/components/speech/Speech'
import { Section } from '@/components/skill/Section'
import type { ChatLine } from './useCapture'

interface CoachPanelProps {
  chat: ChatLine[]
  live: boolean
  speaking: ChatLine | null
  mic: { state: MicState; level: number; begin: () => void; end: () => void }
  handsFree: boolean
  onHandsFree: (v: boolean) => void
  onSay: (text: string) => void
  onReplay: (l: ChatLine) => void
  expertName: string
  className?: string
}

function Elapsed({ since }: { since: number }) {
  const [, tick] = useState(0)
  useEffect(() => {
    const iv = setInterval(() => tick((x) => x + 1), 1000)
    return () => clearInterval(iv)
  }, [])
  return <span className="telemetry text-fg-faint">{Math.floor((performance.now() - since) / 1000)} s</span>
}

/** The coach's spoken "why" questions with captions, and the expert's transcribed answers. */
export function CoachPanel({ chat, live, speaking, mic, handsFree, onHandsFree, onSay, onReplay, expertName, className }: CoachPanelProps) {
  const [text, setText] = useState('')
  const list = useRef<HTMLDivElement>(null)
  useEffect(() => {
    list.current?.scrollTo({ top: list.current.scrollHeight, behavior: 'smooth' })
  }, [chat.length])
  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (!text.trim()) return
    onSay(text.trim())
    setText('')
  }
  const openQuestion = [...chat].reverse().find((l) => l.who === 'coach')
  return (
    <Section
      title="Coach"
      meta="asks why at each step"
      actions={
        <span className="hidden items-center gap-1 sm:flex">
          <ChipTag chip={2} />
          <ChipTag chip={1} />
        </span>
      }
      className={className}
      data-testid="coach-panel"
    >
      <div ref={list} className="max-h-[340px] min-h-[150px] space-y-4 overflow-y-auto" aria-live="polite">
        {chat.length === 0 && (
          <div className="flex h-[150px] flex-col items-center justify-center gap-3 rounded-lg text-center shadow-[inset_0_0_0_1px_var(--color-line)]">
            <Bot className="size-5 text-fg-faint" />
            <p className="max-w-[260px] text-xs leading-relaxed text-fg-subtle">
              {live ? 'Work as usual. When a step closes, the coach asks one short question about why.' : 'Start a capture. The coach asks why at each step, out loud, with captions.'}
            </p>
          </div>
        )}
        <AnimatePresence initial={false}>
          {chat.map((l) => (
            <motion.div key={l.id} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className={cn('flex gap-2.5', l.who === 'expert' && 'flex-row-reverse')} data-testid={l.who === 'coach' ? 'coach-question' : 'expert-answer'}>
              <div className={cn('grid size-6 shrink-0 place-items-center rounded-full text-[10px] font-semibold', l.who === 'coach' ? 'text-fg-muted ring-1 ring-line-strong' : 'bg-white/[0.08] text-fg-muted')}>
                {l.who === 'coach' ? <Bot className="size-3.5" /> : expertName.slice(0, 1)}
              </div>
              <div className={cn('max-w-[85%] rounded-lg px-3 py-2 text-[13px] leading-relaxed text-fg', l.who === 'coach' ? 'rounded-tl-sm ring-1 ring-line' : 'rounded-tr-sm bg-white/[0.06]')}>
                {l.text || (
                  <span className="flex items-center gap-1.5 text-fg-subtle">
                    <Loader2 className="size-3 animate-spin" /> Transcribing with Whisper…
                    {l.sentAt !== undefined && <Elapsed since={l.sentAt} />}
                  </span>
                )}
                <div className="mt-1 flex items-center gap-2 text-[10px] text-fg-subtle">
                  <span className="telemetry">{l.t.toFixed(1)} s</span>
                  {l.who === 'coach' &&
                    (l.pendingAudio ? (
                      <span className="flex items-center gap-1">
                        <Loader2 className="size-2.5 animate-spin" /> voice coming
                      </span>
                    ) : l.audio ? (
                      <button onClick={() => onReplay(l)} className="flex items-center gap-1 hover:text-fg">
                        <Volume2 className="size-3" /> replay
                      </button>
                    ) : null)}
                  {l.ms ? <span className="telemetry">Whisper {Math.round(l.ms)} ms</span> : null}
                </div>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
      <div className="mt-6 space-y-4">
        <Caption text={speaking?.text} who="Coach" speaking />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <TalkButton state={mic.state} level={mic.level} onBegin={mic.begin} onEnd={mic.end} disabled={!live} label={openQuestion ? 'Answer' : 'Talk'} />
          <label className="flex items-center gap-2 text-xs text-fg-muted">
            <Switch checked={handsFree} onChange={onHandsFree} label="Hands-free answers" disabled={!live} />
            Hands-free
          </label>
        </div>
        <form onSubmit={submit} className="flex gap-2">
          <TextInput value={text} onChange={(e) => setText(e.target.value)} disabled={!live} placeholder="Or type an answer" aria-label="Type an answer" className="min-w-0 flex-1 has-[:disabled]:opacity-50" />
          <IconButton type="submit" label="Send answer" variant="outline" size="md" disabled={!live || !text.trim()}>
            <Send className="size-4" />
          </IconButton>
        </form>
        <p className="text-[11px] leading-relaxed text-fg-faint">
          Hands-free listens after each question and stops when you go quiet. Questions by gpt-oss-20b (chip 2), voice by S2 Pro and transcripts by Whisper (chip 1).
        </p>
      </div>
    </Section>
  )
}
