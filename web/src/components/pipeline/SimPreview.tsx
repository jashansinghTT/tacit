// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useMemo, useRef, useState } from 'react'
import { Button } from '@tenstorrent/vesper/button'
import { Modal } from '@tenstorrent/vesper/modal'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { TabsList, TabsRoot, TabTrigger } from '@tenstorrent/vesper/tabs'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { TextInput } from '@tenstorrent/vesper/text-input'
import { Typography } from '@tenstorrent/vesper/typography'
import { useTwin } from '@/lib/api/queries'
import { useSimScene } from '@/lib/api/robot'
import { SimViewer, type ViewerLayers } from '@/features/robot/SimViewer'
import { buildGhost } from '@/features/robot/retarget'
import { clearRun, emptyPose, replayLocally, startRun, stopRun, useRunUi, type RunStatus } from '@/features/robot/runStream'
import { MONO_STATUS } from '@/components/step/status'

type Mode = 'replay' | 'scripted'

const MODES: Record<Mode, { label: string; line: string }> = {
  replay: { label: "Follow the expert's hand", line: "The arm follows the expert's wrist from the capture, their tracked hands alongside: can the arm reach where the expert worked?" },
  scripted: { label: 'Scripted expert', line: "The scripted expert plays the skill's program on the scene one seed lays out. The dataset step records this expert; the preview records and scores nothing." },
}

const STATE: Record<RunStatus, { state: StatusIndicatorState; label: string }> = {
  idle: { state: 'cancelled', label: 'Not started' },
  starting: { state: 'progress', label: 'Starting' },
  streaming: { state: 'progress', label: 'Playing' },
  stopped: { state: 'cancelled', label: 'Stopped' },
  done: { state: 'cancelled', label: 'Ended' },
  error: { state: 'error', label: 'Failed' },
}

const LAYERS = (mode: Mode): ViewerLayers => ({ labels: true, trail: true, ghost: mode === 'replay', cameras: false, spawn: mode === 'scripted' })

/**
 * A preview of the skill's robot program in simulation, before a dataset is built (design brief 8.2: the
 * Robot Lab's replay, demoted to the task step). It is never a trial or a result (the lead's condition on
 * DECISIONS 38): nothing is scored or kept. It streams a run of the v1 sim (`POST /api/robot/{id}/run`,
 * `WS /ws/robot/{run}`) into the 3D view; three.js loads only when this opens.
 */
export default function SimPreview({ skillId, open, onOpenChange }: { skillId: string; open: boolean; onOpenChange: (open: boolean) => void }) {
  const [mode, setMode] = useState<Mode>('replay')
  const [seed, setSeed] = useState(0)
  const scene = useSimScene(open ? skillId : undefined)
  const twin = useTwin(skillId, open && mode === 'replay')
  const pose = useRef(emptyPose())
  const status = useRunUi((s) => s.status)
  const runMode = useRunUi((s) => s.mode)
  const phase = useRunUi((s) => s.phase)
  const done = useRunUi((s) => s.done)
  const error = useRunUi((s) => s.error)
  const meta = useRunUi((s) => s.meta)
  const duration = useRunUi((s) => s.duration)

  // closing (or leaving the page) ends the stream
  useEffect(() => {
    if (!open) clearRun()
    return () => clearRun()
  }, [open])

  const matrix = runMode === 'replay' ? meta?.human?.transform?.matrix : null
  const ghost = useMemo(() => (mode === 'replay' && twin.data ? buildGhost(twin.data, matrix) : null), [mode, twin.data, matrix])
  const humanPath = mode === 'replay' ? (runMode === 'replay' && meta?.human?.points?.length ? meta.human.points : (ghost?.wrist ?? null)) : null
  const noPath = mode === 'replay' && twin.isSuccess && !ghost
  const running = status === 'starting' || status === 'streaming'
  // something to watch again: a run that ended, or was stopped after its first frames
  const recorded = (status === 'done' || status === 'stopped') && duration > 0
  const st = STATE[status]

  const play = () => {
    startRun(skillId, mode, mode === 'scripted' ? seed : 0).catch(() => undefined)
  }

  return (
    <Modal
      open={open}
      onOpenChange={onOpenChange}
      title="Preview the robot program"
      description="The skill's program played in MuJoCo on the CPU and streamed to this page. A preview, not a trial: nothing is scored or saved, and there is no command for it."
      width={1040}
      closeOnClickOutside
      data-testid="sim-preview"
      className="max-h-[92vh]"
    >
      <div className="flex flex-col gap-vesper-4">
        <div className="flex flex-wrap items-end gap-vesper-4">
          <TabsRoot
            variant="secondary"
            value={mode}
            onValueChange={(v) => {
              clearRun()
              setMode(v as Mode)
            }}
          >
            <TabsList aria-label="What to preview">
              {(Object.keys(MODES) as Mode[]).map((m) => (
                <TabTrigger key={m} value={m} data-testid={`sim-mode-${m}`}>
                  {MODES[m].label}
                </TabTrigger>
              ))}
            </TabsList>
          </TabsRoot>
          {mode === 'scripted' && (
            <label className="flex flex-col gap-vesper-1">
              <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
                Seed
              </Typography>
              <TextInput
                size="sm"
                type="number"
                min={0}
                value={String(seed)}
                onChange={(e) => setSeed(Math.max(0, Math.floor(Number(e.currentTarget.value) || 0)))}
                className="w-28"
                data-testid="sim-seed"
              />
            </label>
          )}
          <div className="ml-auto flex items-center gap-vesper-3">
            <StatusIndicator as="span" state={st.state} animated={running} label={st.label} className={MONO_STATUS} data-testid="sim-status" />
            {running ? (
              <Button type="button" size="sm" variant="tertiary" onClick={stopRun} data-testid="sim-stop">
                Stop
              </Button>
            ) : (
              <Button type="button" size="sm" onClick={play} disabled={!scene.data || noPath} data-testid="sim-play">
                {status === 'idle' ? 'Play' : 'Play again'}
              </Button>
            )}
          </div>
        </div>
        <Typography variant="copy-xs" className="text-vesper-text-secondary">
          {noPath ? 'This capture has no tracked hand path to follow (too few frames with a hand).' : MODES[mode].line}
        </Typography>
        {scene.isError ? (
          <Typography variant="copy-sm" className="text-vesper-text-error" data-testid="sim-unavailable">
            The simulator did not answer: {(scene.error as Error).message}
          </Typography>
        ) : scene.data ? (
          <SimViewer scene={scene.data} pose={pose} layers={LAYERS(mode)} view="overview" ghost={ghost} humanPath={humanPath} className="aspect-[16/9] w-full" />
        ) : (
          <Skeleton height={420} />
        )}
        <div className="flex min-h-6 flex-wrap items-center gap-vesper-3">
          <Typography variant="copy-xs-mono" className="text-vesper-text-secondary" data-testid="sim-line">
            {status === 'error'
              ? error
              : done
                ? done.success
                  ? 'The preview ended.'
                  : `The preview ended before the program did${done.reason ? `: ${done.reason}` : ''}.`
                : phase
                  ? `Now: ${phase}`
                  : ''}
          </Typography>
          {recorded && (
            <TextButton type="button" size="sm" onClick={() => replayLocally()} data-testid="sim-replay">
              Watch it again
            </TextButton>
          )}
        </div>
      </div>
    </Modal>
  )
}
