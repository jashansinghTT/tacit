import { useState } from 'react'
import { motion } from 'framer-motion'
import { useQueryClient } from '@tanstack/react-query'
import { Award, Check, Download, ExternalLink, RotateCcw, X } from 'lucide-react'
import { cn } from '@/lib/cn'
import { ApiError } from '@/lib/api'
import { learnApi } from '@/lib/api/learn'
import { useApp } from '@/lib/store'
import { Badge, Button, ScoreRing, toast } from '@/components/ui'
import { useLessonCtx } from './context'
import { useLesson } from './store'

interface Result {
  score: number
  passed: boolean
  certificate: string | null
}

/** Renders the SVG certificate onto a canvas and saves it as a PNG. */
async function downloadPng(url: string, name: string) {
  const img = new Image()
  img.src = url
  await img.decode()
  const c = document.createElement('canvas')
  c.width = 2400
  c.height = 1600
  c.getContext('2d')?.drawImage(img, 0, 0, c.width, c.height)
  const blob = await new Promise<Blob | null>((r) => c.toBlob(r, 'image/png'))
  if (!blob) return
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `${name}.png`
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 2000)
}

function Certificate({ url, title }: { url: string; title: string }) {
  const slug = `tacit-certificate-${title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}`
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }} className="mt-8" data-testid="certificate">
      <img src={url} alt={`Certificate for ${title}`} className="block w-full rounded-lg bg-ink-950 ring-1 ring-line-strong" data-testid="certificate-image" />
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <a
          href={url}
          download={`${slug}.svg`}
          className="inline-flex h-9 items-center gap-2 rounded-md bg-ion px-3.5 text-[13px] font-medium text-ion-ink transition-colors hover:bg-white"
          data-testid="certificate-download"
        >
          <Download className="size-4" /> Download certificate
        </a>
        <Button size="sm" variant="outline" onClick={() => void downloadPng(url, slug).catch(() => toast.error('Could not render the PNG'))}>
          Save as PNG
        </Button>
        <a href={url} target="_blank" rel="noreferrer" className="inline-flex h-8 items-center gap-1.5 rounded-md px-3 text-[13px] text-fg-muted hover:bg-white/5 hover:text-fg">
          <ExternalLink className="size-3.5" /> Open
        </a>
      </div>
    </motion.div>
  )
}

export function QuizPanel({ onPassed }: { onPassed?: () => void }) {
  const { lesson } = useLessonCtx()
  const lang = useApp((s) => s.lang)
  const goStep = useLesson((s) => s.goStep)
  const qc = useQueryClient()
  const quiz = lesson.quiz
  const [answers, setAnswers] = useState<(number | null)[]>(() => quiz.map(() => null))
  const [result, setResult] = useState<Result | null>(null)
  const [busy, setBusy] = useState(false)
  const answered = answers.filter((a) => a !== null).length
  const ready = answered === quiz.length

  const submit = async () => {
    setBusy(true)
    const L = useLesson.getState()
    const picks = answers.map((a) => a ?? -1)
    try {
      let sid = await L.ensureSession(lang)
      let r: Result
      try {
        r = await learnApi.complete(sid, picks)
      } catch (e) {
        // The backend forgets sessions when it restarts; open a fresh one and try once more.
        if (!(e instanceof ApiError) || e.status !== 404) throw e
        L.dropSession()
        sid = await L.ensureSession(lang)
        r = await learnApi.complete(sid, picks)
      }
      setResult(r)
      void qc.invalidateQueries({ queryKey: ['learn'] })
      if (r.passed) onPassed?.()
    } catch (e) {
      toast.error('The quiz was not saved', (e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const retry = () => {
    setAnswers(quiz.map(() => null))
    setResult(null)
  }

  return (
    <section data-testid="quiz" aria-labelledby="quiz-title">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-line pb-6">
        <div>
          <div className="eyebrow">Last step</div>
          <h2 id="quiz-title" className="mt-2 text-[26px] leading-tight font-medium tracking-[-0.025em] text-fg">
            Check what you learned
          </h2>
          <p className="mt-2 max-w-xl text-[13.5px] text-fg-muted">
            {quiz.length ? `${quiz.length} questions from ${lesson.expert.name}'s lesson. Two out of three right earns the certificate.` : 'This lesson has no quiz. Finish it to get the certificate.'}
          </p>
        </div>
        {!result && quiz.length > 0 && (
          <span className="telemetry text-xs text-fg-subtle">
            {answered}/{quiz.length} answered
          </span>
        )}
      </div>

      <ol className="divide-y divide-line">
        {quiz.map((q, qi) => {
          const pick = answers[qi]
          return (
            <li key={qi} className="py-7" data-testid={`quiz-q-${qi}`}>
              <fieldset disabled={Boolean(result) || busy}>
                <legend className="flex gap-3 text-[16px] leading-snug font-medium text-fg">
                  <span className="telemetry pt-px text-[13px] text-fg-faint">{String(qi + 1).padStart(2, '0')}</span>
                  {q.q}
                </legend>
                <div className="mt-4 grid gap-1 pl-8">
                  {q.choices.map((c, ci) => {
                    const chosen = pick === ci
                    const right = result && ci === q.answer
                    const wrong = result && chosen && ci !== q.answer
                    return (
                      <label
                        key={ci}
                        className={cn(
                          '-ml-3 flex cursor-pointer items-center gap-3 rounded-md px-3 py-2.5 text-[14px] transition-colors',
                          right ? 'bg-ok-soft text-fg ring-1 ring-ok/40' : wrong ? 'bg-fault-soft text-fg ring-1 ring-fault/40' : chosen ? 'bg-white/[0.06] text-fg ring-1 ring-line-strong' : 'text-fg-muted hover:bg-white/[0.03] hover:text-fg',
                          result && 'cursor-default',
                        )}
                        data-testid={`quiz-q-${qi}-c-${ci}`}
                      >
                        <input type="radio" name={`q${qi}`} className="peer sr-only" checked={chosen} onChange={() => setAnswers((a) => a.map((v, i) => (i === qi ? ci : v)))} />
                        <span
                          className={cn(
                            'grid size-[18px] shrink-0 place-items-center rounded-full transition-colors peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-ion',
                            right ? 'bg-ok text-ink-950' : wrong ? 'bg-fault text-white' : chosen ? 'bg-ion text-ion-ink' : 'shadow-[inset_0_0_0_1.5px_var(--color-line-bright)]',
                          )}
                          aria-hidden
                        >
                          {right ? <Check className="size-3" strokeWidth={3} /> : wrong ? <X className="size-3" strokeWidth={3} /> : chosen ? <span className="size-1.5 rounded-full bg-ion-ink" /> : null}
                        </span>
                        {c}
                      </label>
                    )
                  })}
                </div>
                {result && q.explain && (
                  <p className="mt-4 ml-8 border-l border-line-strong pl-3 text-[13px] leading-relaxed text-fg-subtle">{q.explain}</p>
                )}
              </fieldset>
            </li>
          )
        })}
      </ol>

      {!result ? (
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-6">
          <Button variant="ghost" size="sm" onClick={() => goStep(lesson.steps.length)}>
            Back to the steps
          </Button>
          <Button variant="primary" size="md" icon={<Award className="size-4" />} disabled={!ready} loading={busy} onClick={submit} data-testid="quiz-submit">
            {quiz.length ? 'Submit answers' : 'Finish the lesson'}
          </Button>
        </div>
      ) : (
        <div className="border-t border-line pt-8" data-testid="quiz-result" data-passed={result.passed}>
          <div className="flex flex-wrap items-center gap-6">
            <ScoreRing value={result.score} size={96} stroke={7} sub="quiz" label="Quiz score" />
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <h3 className="text-lg font-medium text-fg">{result.passed ? 'Passed. Well done.' : 'Not quite yet'}</h3>
                <Badge tone={result.passed ? 'ok' : 'warn'}>{result.passed ? 'Certified' : 'Below 66%'}</Badge>
              </div>
              <p className="mt-1 text-[13px] text-fg-muted">
                {result.passed
                  ? 'Your certificate is ready. Your manager sees it on the Team page.'
                  : 'Look at the explanations, rewatch the steps they point to, and try again.'}
              </p>
            </div>
            {!result.passed && (
              <Button variant="outline" icon={<RotateCcw className="size-4" />} onClick={retry} data-testid="quiz-retry">
                Try again
              </Button>
            )}
          </div>
          {result.passed && result.certificate && <Certificate url={result.certificate} title={lesson.title} />}
        </div>
      )}
    </section>
  )
}
