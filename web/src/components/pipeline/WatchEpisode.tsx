// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useRef } from 'react'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { Modal } from '@tenstorrent/vesper/modal'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Typography } from '@tenstorrent/vesper/typography'
import { useSimScene, type RunMode } from '@/lib/api/robot'
import type { Episode } from '@/lib/episodes'
import { SimViewer } from '@/features/robot/SimViewer'
import { clearRun, emptyPose, replayLocally, stopRun, useRunUi, watchEpisode, type RunStatus } from '@/features/robot/runStream'
import { MONO_STATUS } from '@/components/step/status'
import { CATEGORY, SPLIT } from './labels'

const STATE: Record<RunStatus, { state: StatusIndicatorState; label: string }> = {
  idle: { state: 'cancelled', label: 'Not started' },
  starting: { state: 'progress', label: 'Starting' },
  streaming: { state: 'progress', label: 'Playing' },
  stopped: { state: 'cancelled', label: 'Stopped' },
  done: { state: 'cancelled', label: 'Ended' },
  error: { state: 'error', label: 'Failed' },
}

const fmt = (v: unknown) => (v == null || v === '' ? 'none' : typeof v === 'boolean' ? (v ? 'yes' : 'no') : String(v))

function evaluatedText(e: Episode) {
  const why = [e.category ? (CATEGORY[e.category] ?? e.category) : null, e.reason].filter(Boolean).join(': ')
  const facts = [e.steps != null ? `${e.steps} steps` : null, e.seconds != null ? `${e.seconds.toFixed(1)} s` : null].filter(Boolean).join(', ')
  return `${e.success ? 'succeeded' : `failed${why ? ` (${why})` : ''}`}${facts ? `, ${facts}` : ''}`
}

/**
 * "Watch trial N" (design brief 8.2, DECISIONS 38): one episode of a finished evaluation, re-run as it was
 * evaluated (same split, seed, variation, noise and policy) and streamed into the arm viewer. When it
 * ends, the backend compares the replay with the evaluated row and says whether it matches; the view says
 * so, and names what differs when it does not. three.js loads only when this opens.
 */
export default function WatchEpisode({
  skillId,
  evalId,
  episode,
  who,
  mode,
  onClose,
}: {
  skillId: string
  evalId: string
  episode: Episode
  /** "the policy tr_9c700cd0" or "the scripted baseline". */
  who: string
  mode: RunMode
  onClose: () => void
}) {
  const scene = useSimScene(skillId)
  const pose = useRef(emptyPose())
  const status = useRunUi((s) => s.status)
  const phase = useRunUi((s) => s.phase)
  const done = useRunUi((s) => s.done)
  const error = useRunUi((s) => s.error)
  const duration = useRunUi((s) => s.duration)
  const running = status === 'starting' || status === 'streaming'
  const st = STATE[status]
  const trial = done?.trial

  const play = () => {
    watchEpisode(evalId, { split: episode.split, seed: episode.seed, arm: episode.arm }, mode).catch(() => undefined)
  }
  // start as it opens; closing ends the stream
  useEffect(() => {
    watchEpisode(evalId, { split: episode.split, seed: episode.seed, arm: episode.arm }, mode).catch(() => undefined)
    return () => clearRun()
  }, [evalId, episode.split, episode.seed, episode.arm, mode])

  return (
    <Modal
      open
      onOpenChange={(o) => !o && onClose()}
      title={`Watch seed ${episode.seed}`}
      description={`The evaluated episode of ${who} on ${SPLIT[episode.split] ?? episode.split}, re-run as it was evaluated: the same scene, variation, noise and policy.`}
      width={1040}
      closeOnClickOutside
      data-testid="watch-episode"
      className="max-h-[92vh]"
    >
      <div className="flex flex-col gap-vesper-4">
        <div className="flex flex-wrap items-center gap-vesper-3">
          <Typography as="span" variant="copy-sm" className="text-vesper-text-secondary" data-testid="watch-evaluated">
            Evaluated: {evaluatedText(episode)}.
          </Typography>
          <div className="ml-auto flex items-center gap-vesper-3">
            <StatusIndicator as="span" state={st.state} animated={running} label={st.label} className={MONO_STATUS} data-testid="watch-status" />
            {running ? (
              <Button type="button" size="sm" variant="tertiary" onClick={stopRun} data-testid="watch-stop">
                Stop
              </Button>
            ) : (
              <Button type="button" size="sm" onClick={play} disabled={!scene.data} data-testid="watch-play">
                Play again
              </Button>
            )}
          </div>
        </div>
        {scene.isError ? (
          <Typography variant="copy-sm" className="text-vesper-text-error">
            The simulator did not answer: {(scene.error as Error).message}
          </Typography>
        ) : scene.data ? (
          <SimViewer scene={scene.data} pose={pose} layers={{ labels: true, trail: true, ghost: false, cameras: false, spawn: true }} view="overview" className="aspect-[16/9] w-full" />
        ) : (
          <Skeleton height={420} />
        )}
        <div className="flex min-h-6 flex-wrap items-center gap-vesper-3">
          <Typography variant="copy-xs-mono" className="text-vesper-text-secondary" data-testid="watch-line">
            {status === 'error' ? error : done ? `The replay ${done.success ? 'succeeded' : `failed${done.reason ? `: ${done.reason}` : ''}`}.` : phase ? `Now: ${phase}` : ''}
          </Typography>
          {(status === 'done' || status === 'stopped') && duration > 0 && (
            <TextButton type="button" size="sm" onClick={() => replayLocally()} data-testid="watch-replay">
              Watch it again
            </TextButton>
          )}
        </div>
        {trial &&
          (trial.matches ? (
            <Admonition variant="success" data-testid="watch-verdict">
              The replay {trial.message}: this is the episode that was counted.
            </Admonition>
          ) : (
            <Admonition variant="warning" data-testid="watch-verdict">
              <div className="flex flex-col gap-vesper-2">
                <span>The replay differs from the evaluated trial: {trial.message}.</span>
                {trial.differences.length > 0 && (
                  <ul className="list-disc pl-vesper-6">
                    {trial.differences.map((d) => (
                      <li key={d.field}>
                        {d.field}: evaluated {fmt(d.evaluated)}, replayed {fmt(d.replayed)}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </Admonition>
          ))}
      </div>
    </Modal>
  )
}
