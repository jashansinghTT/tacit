import { useEffect, useMemo, useRef, useState, type DragEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { Button } from '@tenstorrent/vesper/button'
import { Checkbox } from '@tenstorrent/vesper/checkbox'
import { Choicebox } from '@tenstorrent/vesper/choicebox'
import { Upload } from '@tenstorrent/vesper/icons'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { addToast } from '@tenstorrent/vesper/toast'
import { Typography } from '@tenstorrent/vesper/typography'
import { api } from '@/lib/api'
import { ApiError } from '@/lib/api/client'
import { useSamples } from '@/lib/api/queries'
import { cn } from '@/lib/cn'
import { fmtDuration } from '@/lib/format'
import { useCommandPreview } from '@/lib/jobs'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { SampleCreditLine } from '@/components/media/Credit'
import { LegacyPage } from '@/components/layout/LegacyPage'
import { fmtBytes } from '@/components/pipeline/StepResults'
import StudioPage from './Studio'

type Source = 'upload' | 'webcam' | 'sample'

const SOURCES = [
  { value: 'upload', label: 'Upload a video', description: 'MP4 or MOV, processed on the box. The language model drafts each "why"; it is marked inferred until the expert answers.' },
  { value: 'webcam', label: 'Record with the webcam', description: 'The coach asks why at each step, out loud, while the expert works.' },
  { value: 'sample', label: 'Use a sample', description: 'Stock footage of a bench task, credited where it plays.' },
]

const MAX_BYTES = 2_000_000_000

function Field({ label, help, children }: { label: string; help?: string; children: React.ReactNode }) {
  return (
    <label className="flex flex-col gap-vesper-2">
      <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
        {label}
      </Typography>
      {children}
      {help && (
        <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
          {help}
        </Typography>
      )}
    </label>
  )
}

/**
 * New skill (`/new`, design brief 9): where the video comes from, its name, the expert and their
 * consent, the command that does the same from a terminal, and Start. Start opens the skill's
 * pipeline, where step 01 runs. "Record with the webcam" uses the v1 live capture (with the coach)
 * until it is rebuilt.
 */
export default function NewSkillPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const samples = useSamples()
  const initial = params.get('source')
  const [source, setSource] = useState<Source>(initial === 'sample' ? 'sample' : initial === 'upload' ? 'upload' : initial === 'webcam' || initial === 'live' ? 'webcam' : 'upload')
  const [file, setFile] = useState<File | null>(null)
  const [sampleId, setSampleId] = useState<string | null>(null)
  const [title, setTitle] = useState(params.get('title') ?? '')
  const [expert, setExpert] = useState('')
  const [consent, setConsent] = useState(false)
  const [dragOver, setDragOver] = useState(false)
  const [busy, setBusy] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  const samplesList = useMemo(() => samples.data ?? [], [samples.data])
  // the first real clip, chosen when the samples arrive
  useEffect(() => {
    if (!sampleId && samplesList.length) setSampleId(samplesList.find((x) => x.kind === 'real')?.id ?? samplesList[0].id)
  }, [samplesList, sampleId])
  const sample = samplesList.find((s) => s.id === sampleId) ?? null
  const ready = source === 'upload' ? Boolean(file) : source === 'sample' ? Boolean(sample) : false

  // the equivalent command comes from the backend (DECISIONS 25, 32); none is shown until it gives one. A
  // sample is previewed once one is picked (an unknown sample is a 404).
  const previewable = source !== 'sample' || Boolean(sample)
  const preview = useCommandPreview(
    null,
    'ingest',
    previewable ? { source: source === 'webcam' ? 'live' : source, video: file?.name ?? null, sample_id: source === 'sample' ? sampleId : null, title, expert, consent } : null,
  )

  const pick = (f: File | null | undefined) => {
    if (!f) return
    if (!f.type.startsWith('video/')) {
      addToast({ variant: 'warning', timeout: 6000, content: `${f.name} is not a video.` })
      return
    }
    if (f.size > MAX_BYTES) {
      addToast({ variant: 'warning', timeout: 6000, content: `${f.name} is larger than ${fmtBytes(MAX_BYTES)}.` })
      return
    }
    setFile(f)
  }

  const start = async () => {
    setBusy(true)
    try {
      const people = { ...(expert.trim() ? { expert: expert.trim() } : {}), ...(consent ? { consent: true } : {}) }
      const name = title.trim() || undefined
      const r =
        source === 'upload' && file
          ? await api.uploadSkill(file, name, people)
          : source === 'sample' && sampleId
            ? await api.createSkill({ source: 'sample', sample_id: sampleId, ...(name ? { title: name } : {}), ...people })
            : null
      if (!r) return
      await api.process(r.skill_id)
      void qc.invalidateQueries({ queryKey: ['skills'] })
      navigate(`/skills/${r.skill_id}`)
    } catch (e) {
      addToast({ variant: 'danger', timeout: false, content: `Could not start: ${e instanceof ApiError ? e.message : String(e)}` })
    } finally {
      setBusy(false)
    }
  }

  const onDrop = (e: DragEvent) => {
    e.preventDefault()
    setDragOver(false)
    pick(e.dataTransfer.files?.[0])
  }

  return (
    <div data-testid="page-studio" className="flex flex-col gap-vesper-6 pb-vesper-16">
      <div className="mx-auto flex w-full max-w-tacit-column flex-col gap-vesper-6 px-vesper-6 pt-vesper-10">
        <Choicebox name="source" options={SOURCES} value={source} onChange={(v) => setSource(v as Source)} aria-label="Where the video comes from" data-testid="new-source" />

        {source === 'upload' && (
          <div
            onDragOver={(e) => {
              e.preventDefault()
              setDragOver(true)
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={onDrop}
            className={cn(
              'flex flex-col items-center justify-center gap-vesper-3 rounded-vesper-2 border border-dashed px-vesper-6 py-vesper-10 text-center',
              dragOver ? 'border-vesper-border-accent-base bg-vesper-background-accent-subtle' : 'border-vesper-border-secondary',
            )}
            data-testid="upload-drop"
          >
            <Upload className="h-6 w-6 text-vesper-icon-tertiary" aria-hidden />
            <Typography variant="copy-sm" className="text-vesper-text-primary">
              {file ? file.name : 'Drop a video or choose a file'}
            </Typography>
            <Typography variant="copy-xs" className="text-vesper-text-tertiary">
              {file ? fmtBytes(file.size) : `MP4 or MOV, up to ${fmtBytes(MAX_BYTES)}. It stays on this box.`}
            </Typography>
            <input ref={input} type="file" accept="video/*" className="hidden" onChange={(e) => pick(e.target.files?.[0])} data-testid="upload-input" />
            <Button type="button" size="sm" variant="tertiary" onClick={() => input.current?.click()}>
              {file ? 'Choose another file' : 'Choose a file'}
            </Button>
          </div>
        )}

        {source === 'sample' && samples.isSuccess && samplesList.length === 0 && (
          <div className="flex flex-col gap-vesper-3 rounded-vesper-2 border border-dashed border-vesper-border-secondary p-vesper-6" data-testid="samples-empty">
            <Typography variant="copy-sm" className="text-vesper-text-primary">
              No sample videos on this box yet.
            </Typography>
            <Typography variant="copy-xs" className="text-vesper-text-secondary">
              The first step on{' '}
              <Link to="/box" className="text-vesper-text-primary underline decoration-vesper-border-primary underline-offset-2 hover:decoration-current">
                Box
              </Link>{' '}
              fetches them, or run this on the box:
            </Typography>
            <CommandBlock command="tt tacit setup" label="Fetch models and samples" testId="samples-setup-command" />
          </div>
        )}
        {source === 'sample' && samplesList.length > 0 && (
          <fieldset className="flex flex-col gap-vesper-2" data-testid="sample-list">
            <legend className="sr-only">Sample video</legend>
            {samplesList.map((s) => (
              <div
                key={s.id}
                className={cn(
                  'flex flex-col gap-vesper-1 rounded-vesper-2 border p-vesper-3 has-[:focus-visible]:shadow-vesper-focus-ring',
                  sampleId === s.id ? 'border-vesper-border-accent-base bg-vesper-tint-neutral-200' : 'border-vesper-border-secondary hover:bg-vesper-state-neutral-hover',
                )}
                data-testid={`sample-${s.id}`}
              >
                <label className="flex cursor-pointer items-center gap-vesper-4">
                  <input type="radio" name="sample" value={s.id} checked={sampleId === s.id} onChange={() => setSampleId(s.id)} className="sr-only" />
                  <span className="aspect-video w-28 shrink-0 overflow-hidden rounded-vesper-1 bg-tacit-media">{s.thumb && <img src={s.thumb} alt="" className="h-full w-full object-cover" loading="lazy" />}</span>
                  <span className="flex min-w-0 flex-col gap-vesper-1">
                    <Typography as="span" variant="label-md" className="text-vesper-text-primary">
                      {s.title}
                      {s.kind === 'ai-generated' && <span className="text-vesper-text-tertiary"> · AI-made</span>}
                    </Typography>
                    <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary">
                      {fmtDuration(s.duration)}
                    </Typography>
                  </span>
                </label>
                {/* outside the label, so following a credit link does not pick the clip */}
                <SampleCreditLine sample={s} className="pl-[8rem] !text-xs !text-vesper-text-secondary [&_a]:!text-vesper-text-primary [&_a]:!decoration-vesper-border-primary" />
              </div>
            ))}
          </fieldset>
        )}

        <div className="grid gap-vesper-4 sm:grid-cols-2">
          <Field label="Name (optional)" help="Named from the video if left empty.">
            <TextInput value={title} onChange={(e) => setTitle(e.currentTarget.value)} data-testid="new-title" />
          </Field>
          <Field label="Expert" help="Who is doing the task in the video.">
            <TextInput value={expert} onChange={(e) => setExpert(e.currentTarget.value)} data-testid="new-expert" />
          </Field>
        </div>
        <Checkbox
          checked={consent}
          onChange={(e) => setConsent(e.currentTarget.checked)}
          text="The expert agrees that motion, gaze and text from this recording can be exported. The video never leaves this box."
          data-testid="new-consent"
        />

        {/* a live capture has no CLI equivalent: the backend says so (DECISIONS 32) */}
        {!preview.command && preview.note && (
          <Typography variant="copy-xs" className="text-vesper-text-tertiary" data-testid="new-command-note">
            No command for this: {preview.note}.
          </Typography>
        )}
        {source !== 'webcam' && (
          <>
            {preview.command && <CommandBlock command={preview.command} label="Equivalent command" note="Same as pressing Start, from a terminal on the box." testId="new-command" />}
            {!preview.command && preview.missing.includes('video') && (
              <Typography variant="copy-xs" className="text-vesper-text-tertiary" data-testid="new-command-note">
                The equivalent command shows once a video is chosen.
              </Typography>
            )}
            <Button type="button" size="lg" className="w-full" disabled={!ready || busy} onClick={() => void start()} data-testid="new-start">
              Start
            </Button>
          </>
        )}
      </div>

      {source === 'webcam' && (
        <LegacyPage>
          <StudioPage liveOnly people={{ title, expert, consent }} />
        </LegacyPage>
      )}
    </div>
  )
}
