// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useState } from 'react'
import { Button } from '@tenstorrent/vesper/button'
import { Typography } from '@tenstorrent/vesper/typography'
import type { JobFailure, LogLine } from '@/lib/api/types'
import { copyText } from '@/lib/clipboard'
import { useCommandPreview } from '@/lib/jobs'
import { formatLogLine } from '@/lib/log'
import { ChipTag } from '@/components/ui/ChipTag'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { CopyField } from '@/components/ui/CopyField'
import { EmptyState } from '@/components/ui/EmptyPill'
import { MatrixLoader } from '@/components/ui/MatrixLoader'
import { PipelineDots } from '@/components/ui/PipelineDots'
import { JobLogModal } from '@/components/step/JobLogModal'
import { StepPanel, type ChecklistRow } from '@/components/step/StepPanel'

/**
 * Mock builds only: every primitive in every state, for the e2e and accessibility tests and for
 * design review. The real build never routes here (App.tsx registers it behind MOCK).
 */

const T0 = Date.UTC(2026, 10, 30, 14, 0, 0) / 1000

const line = (n: number, text: string, level: LogLine['level'] = 'info'): LogLine => ({ n, t: T0 + n * 3, level, text })

const TRAIN_LOG: LogLine[] = Array.from({ length: 214 }, (_, i) =>
  i % 50 === 49 ? line(i + 1, `sim validation at step ${(i + 1) * 100}: 18/20 (90%)`, 'info') : line(i + 1, `step ${(i + 1) * 100} loss=${(0.4 / (i + 2)).toFixed(4)} val=${(0.45 / (i + 2)).toFixed(4)} lr=3e-4`),
)

const EVAL_LOG: LogLine[] = [
  line(1, '✓ start sim  6 workers · MuJoCo on CPU  1.4s'),
  line(2, 'loading policy tr_8k2m (seed 1, step 18000)'),
  line(3, 'connecting to GR00T N1.7 at 127.0.0.1:21030', 'info'),
  line(4, 'retrying in 2s (1/3)', 'warn'),
  line(5, 'retrying in 4s (2/3)', 'warn'),
  line(6, 'httpx.ConnectError: 127.0.0.1:21030 connection refused', 'error'),
  line(7, '✗ run trials  0/100 episodes', 'error'),
]

const FAILURE: JobFailure = {
  cause: 'GR00T N1.7 on chip 3 is not answering',
  evidence: 'httpx.ConnectError: 127.0.0.1:21030 connection refused',
  log_line: 6,
  consequence: 'Evaluate stopped after 0 of 100 episodes. Nothing was written. Train is unaffected.',
  actions: ['See why it stopped with `tt model logs changh95/GR00T-N1.7-3B-p150 --tail 50`', 'Serve it again from Box, then retry.'],
}

const PROCESS_ROWS: ChecklistRow[] = [
  { key: 'decode', label: 'decode', state: 'done', detail: '1,320 frames · 0:44', ms: 2100 },
  { key: 'perceive', label: 'perceive', state: 'done', detail: 'HaMeR · Gaze-LLE · RF-DETR on chip 0 · MediaPipe on CPU', ms: 12_400 },
  { key: 'steps', label: 'steps', state: 'active', detail: 'gpt-oss-20b on chip 2' },
  { key: 'verify', label: 'verify', state: 'pending', detail: 'VGGT-1B on chip 0' },
  { key: 'narrate', label: 'narrate', state: 'skipped', skipReason: 'no narration language chosen' },
]

const TRAIN_COMMAND = 'tt robotics demo train ds_8k2m --steps 20000 --seeds 3'
const TRAIN_DEFAULTS = { preset: 'realistic', steps: 20000, seeds: 3, policy: 'bc-mlp', device: 'cpu' }

export default function PrimitivesPage() {
  const [streamed, setStreamed] = useState<LogLine[]>(TRAIN_LOG.slice(0, 40))
  const [logOpen, setLogOpen] = useState(false)
  const [steps, setSteps] = useState(20000)
  const [seeds, setSeeds] = useState(3)
  const [dagger, setDagger] = useState(false)
  const [runState, setRunState] = useState<'idle' | 'queued'>('idle')

  // A running step's log streams in.
  useEffect(() => {
    const t = setInterval(() => setStreamed((prev) => (prev.length >= TRAIN_LOG.length ? prev : TRAIN_LOG.slice(0, prev.length + 2))), 250)
    return () => clearInterval(t)
  }, [])

  // Edited params are previewed by the backend (DECISIONS 25); here the mock's sk_sort train step.
  const edited = steps !== TRAIN_DEFAULTS.steps || seeds !== TRAIN_DEFAULTS.seeds || dagger
  const preview = useCommandPreview('sk_sort', 'train', edited ? { ...TRAIN_DEFAULTS, steps, seeds, dagger } : null)

  return (
    <div data-testid="page-primitives" className="mx-auto flex max-w-tt-robotics-column flex-col gap-vesper-6 px-vesper-6 py-vesper-10">
      <Typography as="h2" variant="heading-xs">
        Command block
      </Typography>
      <CommandBlock command="tt robotics demo skill ingest ~/videos/checking-candle-jars.mp4 --title 'Check candle jars' --expert 'Maria Chen' --consent" note="Same as pressing Start." testId="demo-command" />

      <Typography as="h2" variant="heading-xs">
        Small pieces
      </Typography>
      <div className="flex flex-wrap items-center gap-vesper-4">
        <ChipTag runsOn="cpu" />
        <ChipTag runsOn="chip:0" />
        <ChipTag runsOn="chips:0-3" />
        <ChipTag runsOn="gpu-host" />
        <MatrixLoader />
        <Typography as="span" variant="label-xs-mono" className="text-vesper-text-secondary">
          generating episodes
        </Typography>
        <PipelineDots
          steps={[
            { title: 'Process', state: 'done' },
            { title: 'Task', state: 'done' },
            { title: 'Dataset', state: 'done' },
            { title: 'Train', state: 'done' },
            { title: 'Evaluate', state: 'failed' },
            { title: 'Export', state: 'idle' },
          ]}
        />
      </div>
      <CopyField label="Dataset path" value="~/.tt-robotics/data/skills/sk_sort/robot/datasets/ds_8k2m" testId="demo-copyfield" />

      <Typography as="h2" variant="heading-xs">
        Step panels
      </Typography>
      <div className="flex flex-col gap-vesper-4">
        <StepPanel
          stepKey="skill"
          index={1}
          title="Process video"
          summary="Hands, gaze and parts on chip 0, steps and the why on chip 2."
          runsOn="chips:0-3"
          status="running"
          detail="steps · 1m 12s"
          command="tt robotics demo skill ingest ./kit-bracket.mp4 --title 'Kit bracket set'"
          checklist={PROCESS_ROWS}
          log={streamed.slice(0, 12)}
          onCancel={() => undefined}
          onFullLog={() => setLogOpen(true)}
        />
        <StepPanel
          stepKey="dataset"
          index={3}
          title="Build a dataset"
          summary="1,000 scripted episodes with noisy observations. CPU, about 9 minutes."
          runsOn="cpu"
          status="running"
          detail="generating · 120/200 episodes · 2m 41s"
          command="tt robotics demo dataset build sk_sort --preset realistic --episodes 200"
          checklist={[
            { key: 'program', label: 'read program', state: 'done', detail: '6 picks', ms: 900 },
            { key: 'gen', label: 'generate episodes', state: 'active', detail: '120/200' },
            { key: 'write', label: 'write dataset', state: 'pending' },
          ]}
          progress={{ done: 120, total: 200, unit: 'episodes' }}
          log={streamed}
          onCancel={() => undefined}
          onFullLog={() => setLogOpen(true)}
          onCopyLog={() => void copyText(streamed.map(formatLogLine).join('\n'))}
        />
        <StepPanel
          stepKey="train"
          index={4}
          title="Train a policy"
          summary="Behaviour cloning on the dataset, three seeds. CPU, about 20 minutes."
          runsOn="cpu"
          status={runState}
          next
          command={preview.command ?? TRAIN_COMMAND}
          commandNote={edited ? (preview.pending ? 'Updating the command for your settings…' : 'With your settings. The job records the exact command it runs.') : undefined}
          params={[
            { name: 'steps', label: 'Steps', type: 'int', value: steps, min: 100 },
            { name: 'seeds', label: 'Seeds', type: 'int', value: seeds, min: 1, max: 10 },
            { name: 'dagger', label: 'DAgger', type: 'bool', value: dagger },
          ]}
          onParamChange={(name, v) => {
            if (name === 'steps') setSteps(Number(v))
            if (name === 'seeds') setSeeds(Number(v))
            if (name === 'dagger') setDagger(Boolean(v))
          }}
          onRun={() => setRunState('queued')}
          onCancel={() => setRunState('idle')}
        />
        <StepPanel
          stepKey="eval"
          index={5}
          title="Evaluate"
          summary="100 episodes per split in simulation, against the scripted expert."
          runsOn="cpu"
          status="failed"
          command="tt robotics demo eval gr00t --skill sk_sort --split test-id,test-ood --episodes 100"
          error={FAILURE}
          log={EVAL_LOG}
          onRetry={() => undefined}
          onFullLog={() => setLogOpen(true)}
        />
        <StepPanel
          stepKey="export"
          index={6}
          title="Export"
          summary="LeRobot v3, validated, with the consent record."
          runsOn="cpu"
          status="waiting"
          needs="05 Evaluate"
          command="tt robotics demo export ds_8k2m --format lerobot"
        />
        <StepPanel
          stepKey="task"
          index={2}
          title="Check the task"
          summary="The scripted expert on 20 episodes per split."
          runsOn="cpu"
          status="done"
          duration="1m 12s"
          command="tt robotics demo task check sk_sort"
          resultLine="Expert feasible: train 20/20, test-id 20/20, test-ood 18/20 · 1m 12s"
          log={EVAL_LOG.slice(0, 2)}
          onRun={() => undefined}
          menu={[{ text: 'Open in Runs', onSelect: () => undefined }]}
        />
        <StepPanel stepKey="deploy" index={7} title="Deploy" summary="A policy server on CPU, port 21031." runsOn="cpu" status="cancelled" command="tt robotics demo deploy tr_8k2m --soak 30m" resultLine="Cancelled at 12 of 30 minutes. Nothing was saved." onRun={() => undefined} />
        <StepPanel
          stepKey="stale"
          index={8}
          title="Train (old dataset)"
          status="done"
          stale="The dataset changed after this policy was trained."
          next
          command="tt robotics demo train ds_7a1b --steps 20000 --seeds 3"
          resultLine="loss 0.028 · 20k steps × 3 seeds · CPU 18m 02s"
          onRun={() => undefined}
        />
      </div>

      <EmptyState title="No skills yet" action={<Button size="sm">New skill</Button>} command={<CommandBlock command="tt robotics demo skill ingest ./bench.mp4" />}>
        Record or upload a video of an expert doing the task.
      </EmptyState>

      <JobLogModal
        open={logOpen}
        onOpenChange={setLogOpen}
        title="Build a dataset"
        description="tt robotics demo dataset build sk_sort --preset realistic --episodes 200"
        lines={streamed}
        total={streamed.length}
        live
        logsCommand="tt robotics logs jb_4f2a --follow"
      />
    </div>
  )
}
