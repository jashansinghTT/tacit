// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useId, useRef, useState, type ReactNode } from 'react'
import { Button } from '@tenstorrent/vesper/button'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { CaretDown, Ellipses } from '@tenstorrent/vesper/icons'
import { Menu, type MenuItemProps } from '@tenstorrent/vesper/menu'
import { ProgressBar } from '@tenstorrent/vesper/progress-bar'
import { Select } from '@tenstorrent/vesper/select'
import { Switch } from '@tenstorrent/vesper/switch'
import { Tag } from '@tenstorrent/vesper/tag'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import type { JobFailure, LogLine } from '@/lib/api/types'
import { cn } from '@/lib/cn'
import { isErrorLevel } from '@/lib/log'
import { ChipTag } from '@/components/ui/ChipTag'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { Checklist, type ChecklistRow } from './Checklist'
import { FailureCard } from './FailureCard'
import { LogTail, LogViewer } from './LogViewer'
import { LogToolbar } from './LogToolbar'
import { StepStatusIndicator, statusLabel, stepBorder, type StepStatus } from './status'

export interface StepParam {
  name: string
  label: string
  type: 'int' | 'float' | 'text' | 'enum' | 'bool'
  value: string | number | boolean
  options?: { value: string; label: string }[]
  min?: number
  max?: number
}

export interface StepProgress {
  done: number
  total: number
  unit: string
}

export interface StepPanelProps {
  stepKey: string
  /** 1-based, shown as 01, 02, …; 0 for a panel outside the numbered steps. */
  index: number
  title: string
  /** One sentence: what the step does and where it runs. */
  summary?: ReactNode
  runsOn?: string | null
  status: StepStatus
  /** A different word for the state, e.g. Serving or Down for a model group. */
  statusLabel?: string
  /** Why a done step is out of date ("The dataset changed after this policy was trained."). */
  stale?: string | null
  /** The next step in order: its Run is the primary button. */
  next?: boolean
  /** What a waiting step needs first: "03 Build a dataset". */
  needs?: string | null
  /** Stage, counter and elapsed time, next to the status. */
  detail?: string | null
  /** The exact command (the backend's, or its preview with edited params); null while the step needs
   *  something that does not exist yet. */
  command: string | null
  commandNote?: ReactNode
  /** Inputs a step needs that are not run params (a video to upload), shown above the params when open. */
  inputs?: ReactNode
  params?: StepParam[]
  onParamChange?: (name: string, value: string | number | boolean) => void
  checklist?: ChecklistRow[]
  progress?: StepProgress | null
  log?: LogLine[]
  logTotal?: number
  error?: JobFailure | null
  /** The failure happened while the page was open: announce it. */
  errorLive?: boolean
  /** The one-line result shown when the panel is collapsed. */
  resultLine?: ReactNode
  /** Everything else the step produced, shown when expanded. */
  result?: ReactNode
  /** What the step works on, shown whenever it is expanded and not waiting (the task step's program). */
  input?: ReactNode
  /** Shown folded or open, under the header: why the last Run did not start. */
  notice?: ReactNode
  /** The job the panel shows (a `data-job` attribute for tests and support). */
  jobId?: string | null
  /** The command the last run ran, when the step ran: its results come from it, not from the command above. */
  lastRunCommand?: string | null
  /** "3m 34s", for the done announcement. */
  duration?: string | null
  onRun?: () => void
  onCancel?: () => void
  onRetry?: () => void
  onFullLog?: () => void
  onCopyLog?: () => void
  menu?: MenuItemProps[]
  /** Run is in flight (the POST has not answered yet). */
  starting?: boolean
}

const pad2 = (n: number) => String(n).padStart(2, '0')

function ParamField({ p, disabled, onChange }: { p: StepParam; disabled: boolean; onChange?: (v: string | number | boolean) => void }) {
  if (p.type === 'bool') {
    return <Switch size="sm" label={p.label} checked={Boolean(p.value)} disabled={disabled} onChange={(e) => onChange?.(e.currentTarget.checked)} />
  }
  return (
    <label className="flex min-w-32 flex-col gap-vesper-1">
      <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
        {p.label}
      </Typography>
      {p.type === 'enum' ? (
        <Select size="sm" options={p.options ?? []} value={String(p.value)} disabled={disabled} onValueChange={(v) => v != null && onChange?.(v)} aria-label={p.label} />
      ) : (
        <TextInput
          size="sm"
          type={p.type === 'text' ? 'text' : 'number'}
          value={String(p.value)}
          min={p.min}
          max={p.max}
          step={p.type === 'float' ? 'any' : 1}
          disabled={disabled}
          className="w-32 [&_input]:font-vesper-mono [&_input]:tabular-nums"
          // Enter in a field never runs the step; only the button does (brief 10.6).
          onKeyDown={(e) => e.key === 'Enter' && e.preventDefault()}
          onChange={(e) => {
            const raw = e.currentTarget.value
            onChange?.(p.type === 'text' ? raw : raw === '' ? '' : Number(raw))
          }}
        />
      )}
    </label>
  )
}

/**
 * One pipeline step as a CLI step panel (design brief 10): the exact command with copy, Run and
 * Cancel, the params, a tt-cli checklist, progress only when the total is known, the live log and
 * a failure card. Running, failed and next steps open; done steps fold to their header, command
 * and one-line result, and any step can be opened.
 */
export function StepPanel(props: StepPanelProps) {
  const { stepKey, index, title, summary, runsOn, status, statusLabel: statusWord, stale, next, needs, detail, command, commandNote, params, onParamChange, input, notice, jobId, lastRunCommand } = props
  const { checklist, progress, logTotal, error, errorLive, resultLine, result, duration } = props
  // a step with no job (a model group booting) has no log to show
  const hasLog = props.log !== undefined
  const log = props.log ?? []
  const { onRun, onCancel, onRetry, onFullLog, onCopyLog, menu, starting } = props
  const bodyId = useId()
  const headingId = `${stepKey}-title`
  const open = status === 'running' || status === 'queued' || status === 'failed'
  // a link to `#step-<key>` (the old Robot Lab's redirect lands on `#step-train`) opens this step
  const [targeted] = useState(() => typeof window !== 'undefined' && window.location.hash === `#step-${stepKey}`)
  const [expanded, setExpanded] = useState(open || targeted || (Boolean(next) && status !== 'done'))
  const root = useRef<HTMLElement>(null)
  useEffect(() => {
    if (targeted) root.current?.scrollIntoView({ block: 'start' })
  }, [targeted])
  // and so does a later hash change on the same page (a link to another step)
  useEffect(() => {
    const onHash = () => {
      if (window.location.hash !== `#step-${stepKey}`) return
      setExpanded(true)
      root.current?.scrollIntoView({ block: 'start' })
    }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [stepKey])
  const [showLog, setShowLog] = useState(false)
  const [announce, setAnnounce] = useState('')
  const prevStatus = useRef(status)

  // Open when work starts or fails; announce every state change politely.
  useEffect(() => {
    if (prevStatus.current === status) return
    prevStatus.current = status
    if (status === 'running' || status === 'queued' || status === 'failed') setExpanded(true)
    setAnnounce(`${title}: ${statusLabel(status).toLowerCase()}${status === 'done' && duration ? ` in ${duration}` : ''}`)
  }, [status, title, duration])

  const locked = status === 'running' || status === 'queued'
  const firstError = log.find((l) => isErrorLevel(l.level))?.n ?? error?.log_line ?? null

  let action: ReactNode = null
  if (status === 'waiting') {
    action = (
      <Button type="button" size="sm" variant="tertiary" disabled title={needs ? `Needs: ${needs}` : 'Waiting on an earlier step'} data-testid={`step-${stepKey}-run`}>
        Run
      </Button>
    )
  } else if (status === 'queued' || status === 'running') {
    action = onCancel && (
      <TextButton type="button" size="sm" variant="subtle" onClick={onCancel} data-testid={`step-${stepKey}-cancel`} aria-label={`Cancel ${title}`}>
        Cancel
      </TextButton>
    )
  } else if (status === 'failed') {
    action = (onRetry ?? onRun) && (
      <Button type="button" size="sm" variant="contrast" onClick={onRetry ?? onRun} disabled={starting} data-testid={`step-${stepKey}-run`} aria-label={`Retry ${title}`}>
        Retry
      </Button>
    )
  } else if (onRun) {
    const rerun = status === 'done' || status === 'cancelled' || status === 'skipped'
    action = (
      <Button
        type="button"
        size="sm"
        variant={next && (!rerun || stale) ? 'primary' : 'tertiary'}
        onClick={onRun}
        disabled={starting}
        data-testid={`step-${stepKey}-run`}
        aria-label={`${rerun ? 'Re-run' : 'Run'} ${title}`}
      >
        {rerun ? 'Re-run' : 'Run'}
      </Button>
    )
  }

  return (
    <section
      ref={root}
      id={`step-${stepKey}`}
      aria-labelledby={headingId}
      data-testid={`step-${stepKey}`}
      data-status={status}
      data-job={jobId ?? undefined}
      className={cn(
        'flex scroll-mt-vesper-6 flex-col gap-vesper-4 rounded-vesper-2 border p-vesper-4',
        status === 'waiting' ? 'bg-vesper-background-secondary' : 'bg-vesper-background-primary',
        stepBorder(status),
      )}
    >
      <div className="flex flex-wrap items-center gap-x-vesper-3 gap-y-vesper-2">
        {index > 0 && (
          <Typography as="span" variant="label-sm-mono" className="text-vesper-text-tertiary tabular-nums" aria-hidden>
            {pad2(index)}
          </Typography>
        )}
        <h3 id={headingId} className="m-0 min-w-0">
          <button
            type="button"
            aria-expanded={expanded}
            aria-controls={bodyId}
            onClick={() => setExpanded((v) => !v)}
            data-testid={`step-${stepKey}-toggle`}
            className="group flex items-center gap-vesper-1 rounded-vesper-1 text-left outline-none focus-visible:shadow-vesper-focus-ring"
          >
            <Typography as="span" variant="heading-xs" className="text-vesper-text-primary">
              {index > 0 && <span className="sr-only">{pad2(index)} </span>}
              {title}
            </Typography>
            <CaretDown aria-hidden className={cn('h-4 w-4 text-vesper-icon-tertiary transition-transform duration-vesper-fast', !expanded && '-rotate-90')} />
          </button>
        </h3>
        <StepStatusIndicator status={status} label={statusWord} />
        {stale && (
          <Tag size="sm" variant="warning-subtle">
            Out of date
          </Tag>
        )}
        {detail && (
          <Typography as="span" variant="label-xs-mono" className="text-vesper-text-secondary tabular-nums" data-testid={`step-${stepKey}-detail`}>
            {detail}
          </Typography>
        )}
        <span className="ml-auto flex items-center gap-vesper-2">
          {runsOn && <ChipTag runsOn={runsOn} />}
          {action}
          {menu && menu.length > 0 && (
            <Menu items={menu} align="end" aria-label={`More for ${title}`} className="rounded-vesper-1 outline-none focus-visible:shadow-vesper-focus-ring">
              <IconButton as="span" size="xs" variant="ghost" icon={<Ellipses />} aria-hidden />
            </Menu>
          )}
        </span>
      </div>
      <span role="status" className="sr-only">
        {announce}
      </span>

      <div id={bodyId} className="flex flex-col gap-vesper-4">
        {summary && (
          <Typography variant="copy-xs" className="-mt-vesper-2 text-vesper-text-secondary">
            {summary}
          </Typography>
        )}
        {status === 'waiting' && needs && (
          <Typography variant="copy-xs" className="text-vesper-text-tertiary" data-testid={`step-${stepKey}-needs`}>
            Needs: {needs}
          </Typography>
        )}
        {stale && (
          <Typography variant="copy-xs" className="text-vesper-text-warning">
            {stale}
          </Typography>
        )}
        {command && <CommandBlock command={command} label={`${title} command`} note={commandNote} testId={`step-${stepKey}-command`} />}

        {notice}
        {!expanded && resultLine && (
          <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid={`step-${stepKey}-result-line`}>
            {resultLine}
          </Typography>
        )}

        {expanded && (
          <>
            {props.inputs && status !== 'waiting' && props.inputs}
            {params && params.length > 0 && status !== 'waiting' && (
              <fieldset className="flex flex-wrap items-end gap-vesper-4" disabled={locked} data-testid={`step-${stepKey}-params`}>
                <legend className="sr-only">{title} settings</legend>
                {params.map((p) => (
                  <ParamField key={p.name} p={p} disabled={locked} onChange={(v) => onParamChange?.(p.name, v)} />
                ))}
                {locked && (
                  <Typography as="span" variant="copy-xs" className="pb-vesper-2 text-vesper-text-tertiary">
                    Locked while {status}.
                  </Typography>
                )}
              </fieldset>
            )}
            {input && status !== 'waiting' && input}
            {lastRunCommand &&
              (status === 'done' || status === 'failed' || status === 'cancelled') &&
              (lastRunCommand === command ? (
                <Typography variant="copy-xs" className="text-vesper-text-tertiary" data-testid={`step-${stepKey}-last-run`}>
                  The last run used this command.
                </Typography>
              ) : (
                <div className="flex flex-col gap-vesper-1" data-testid={`step-${stepKey}-last-run`}>
                  <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
                    Last run
                  </Typography>
                  <CommandBlock command={lastRunCommand} label={`${title}: the last run's command`} note="What the results below came from." testId={`step-${stepKey}-last-run-command`} />
                </div>
              ))}
            {checklist && checklist.length > 0 && <Checklist rows={checklist} />}
            {progress && progress.total > 0 && (
              <div className="flex items-center gap-vesper-3" data-testid={`step-${stepKey}-progress`}>
                <ProgressBar
                  size="sm"
                  animated
                  value={Math.min(100, (progress.done / progress.total) * 100)}
                  className="flex-1"
                  aria-label={`${title} progress`}
                  aria-valuetext={`${progress.done} of ${progress.total} ${progress.unit}`}
                />
                <Typography as="span" variant="label-xs-mono" className="text-vesper-text-secondary tabular-nums">
                  {progress.done}/{progress.total} {progress.unit}
                </Typography>
              </div>
            )}
            {(status === 'running' || status === 'queued') && hasLog && (
              <div className="flex flex-col gap-vesper-2">
                <LogToolbar lines={log} total={logTotal} live={status === 'running'} onCopy={onCopyLog} onFullLog={onFullLog} />
                <LogTail lines={log} label={`${title} log`} />
              </div>
            )}
            {status === 'failed' && (
              <>
                {error && <FailureCard failure={error} live={errorLive} onRetry={onRetry ?? onRun} onViewLog={onFullLog} />}
                {log.length > 0 && (
                  <div className="flex flex-col gap-vesper-2">
                    <LogToolbar lines={log} total={logTotal} onCopy={onCopyLog} onFullLog={onFullLog} />
                    <LogViewer lines={log} total={logTotal} label={`${title} log`} focusLine={firstError} />
                  </div>
                )}
              </>
            )}
            {(status === 'done' || status === 'cancelled') && (
              <>
                {resultLine && (
                  <Typography variant="copy-sm" className="text-vesper-text-secondary" data-testid={`step-${stepKey}-result-line`}>
                    {resultLine}
                  </Typography>
                )}
                {result}
                {log.length > 0 && (
                  <div className="flex flex-col gap-vesper-2">
                    <TextButton type="button" size="sm" variant="subtle" className="self-start" aria-expanded={showLog} onClick={() => setShowLog((v) => !v)} data-testid={`step-${stepKey}-show-log`}>
                      {showLog ? 'Hide log' : `Show log (${(logTotal ?? log.length).toLocaleString()} lines)`}
                    </TextButton>
                    {showLog && (
                      <>
                        <LogToolbar lines={log} total={logTotal} onCopy={onCopyLog} onFullLog={onFullLog} />
                        <LogViewer lines={log} total={logTotal} label={`${title} log`} />
                      </>
                    )}
                  </div>
                )}
              </>
            )}
            {status !== 'done' && status !== 'cancelled' && result}
          </>
        )}
      </div>
    </section>
  )
}

export { type ChecklistRow } from './Checklist'
export { type StepStatus } from './status'
