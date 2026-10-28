import type { ReactNode } from 'react'
import { CheckCircle2, XCircle } from 'lucide-react'
import { cn } from '@/lib/cn'
import type { Job } from '@/lib/api'
import { fmtMs, STAGE_LABEL } from '@/lib/format'
import { Badge, Meter, Skeleton, Stepper } from '@/components/ui'
import { Section } from './Section'

function Note({ tone, children, role }: { tone: 'warn' | 'ok' | 'fault'; children: ReactNode; role?: string }) {
  const border = { warn: 'border-warn/60', ok: 'border-ok/60', fault: 'border-fault/60' }[tone]
  return (
    <p className={cn('mt-6 border-l-2 py-1 pl-4 text-[13px] leading-relaxed text-fg-muted', border)} role={role}>
      {children}
    </p>
  )
}

/** The F2 pipeline as it runs: each stage, the model and chip that ran it, and timings. */
export function ProcessingPanel({ job, title = 'Processing on the box', className, state }: { job: Job | null; title?: string; className?: string; state?: 'running' | 'done' | 'rerunning' | 'failed' }) {
  // A job the box re-ran (for example after a restart) or finished in a re-run is not a failure.
  const rerunning = state === 'rerunning'
  const doneElsewhere = state === 'done' && job?.status === 'failed'
  const total = job?.stages.reduce((s, x) => s + (x.ms ?? 0), 0) ?? 0
  return (
    <Section
      className={className}
      title={title}
      meta={<span className="telemetry">{job ? `job ${job.id}` : 'job'}</span>}
      actions={
        job &&
        (rerunning ? (
          <Badge tone="warn" dot pulse>
            Restarted, continuing
          </Badge>
        ) : doneElsewhere ? (
          <Badge tone="ok" icon={<CheckCircle2 className="size-3" />}>
            Finished in a re-run
          </Badge>
        ) : job.status === 'done' ? (
          <Badge tone="ok" icon={<CheckCircle2 className="size-3" />}>
            Done in {fmtMs(total)}
          </Badge>
        ) : job.status === 'failed' ? (
          <Badge tone="fault" icon={<XCircle className="size-3" />}>
            Failed
          </Badge>
        ) : (
          <Badge tone="ion" dot pulse>
            {STAGE_LABEL[job.stage ?? ''] ?? job.stage ?? 'Queued'}
          </Badge>
        ))
      }
      data-testid="processing-panel"
    >
      {!job ? (
        <div className="space-y-3">
          {Array.from({ length: 6 }, (_, i) => (
            <Skeleton key={i} className="h-8" />
          ))}
        </div>
      ) : (
        <>
          <div className="mb-8">
            <div className="mb-2 flex items-baseline justify-between gap-4 text-xs">
              <span className="text-fg-subtle">{job.kind === 'process' ? 'Decode → perceive → events → steps → write → verify → twin → narrate' : job.kind}</span>
              <span className="telemetry text-[13px] text-fg">{Math.round(job.progress * 100)}%</span>
            </div>
            <Meter value={job.progress} tone={job.status === 'failed' ? 'fault' : job.status === 'done' ? 'ok' : 'ion'} label="Job progress" height={2} />
          </div>
          <Stepper stages={job.stages} />
          {rerunning ? (
            <Note tone="warn" role="status">
              {job.error ? `${job.error}. ` : ''}The box picks the job up again on its own; this view follows it.
            </Note>
          ) : doneElsewhere ? (
            <Note tone="ok" role="status">
              This run was interrupted, and the box finished the skill in a re-run. It is ready.
            </Note>
          ) : (
            job.error && <Note tone="fault">{job.error}</Note>
          )}
        </>
      )}
    </Section>
  )
}
