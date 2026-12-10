// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Link, useLocation } from 'react-router-dom'
import { Badge } from '@tenstorrent/vesper/badge'
import { Warning } from '@tenstorrent/vesper/icons'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Tooltip } from '@tenstorrent/vesper/tooltip'
import { Typography } from '@tenstorrent/vesper/typography'
import { useHealth } from '@/lib/api/queries'
import { summarizeBox, useBoxStatus } from '@/lib/box'
import { usePipeline } from '@/lib/jobs'
import { notInThisBuild, summarizeRunning, useRunning } from '@/lib/robotics'
import { isRoboticsPath } from '@/lib/routes'

function Pair({ label, value }: { label: string; value: string }) {
  return (
    <Typography as="span" variant="label-sm-mono" className="flex gap-vesper-2 uppercase tabular-nums">
      <span className="text-vesper-text-tertiary">{label}</span>
      <span className="text-vesper-text-primary">{value}</span>
    </Typography>
  )
}

const pct = (v: number | null | undefined) => (typeof v === 'number' ? `${v.toFixed(1)}%` : '---')

/** TT Studio's 48px hardware footer: version, the board badge, and the box's figures in mono. */
/** On the Robotics pages: what `tt robotics status` runs, answering of running. */
function RunningPair() {
  const status = useRunning()
  const s = summarizeRunning(status.data?.models, status.isError)
  return <Pair label="Running" value={notInThisBuild(status.error) || !s.total ? '---' : `${s.answering}/${s.total}`} />
}

export function Footer({ onOpenAbout }: { onOpenAbout: () => void }) {
  const { pathname } = useLocation()
  const health = useHealth()
  const box = useBoxStatus()
  const pipeline = usePipeline()
  const s = summarizeBox(box.data, box.isError, pipeline.data)
  const host = box.data?.host_load
  // The version as the backend reports it: the button's uppercase would turn 2.0.0b1 into 2.0.0B1.
  const version = health.data?.version ? (
    <>
      TT-Robotics <span className="normal-case">{health.data.version}</span>
    </>
  ) : (
    'TT-Robotics'
  )
  return (
    <footer className="flex h-12 shrink-0 items-center justify-between gap-vesper-6 border-t border-t-vesper-border-tertiary bg-vesper-background-primary px-vesper-6 py-vesper-3">
      <div className="flex min-w-0 items-center gap-vesper-10">
        <TextButton type="button" variant="accent" size="sm" onClick={onOpenAbout} data-testid="footer-version" className="whitespace-nowrap">
          {version}
        </TextButton>
        <div className="flex items-center gap-vesper-2">
          <Typography as="span" variant="label-md-mono" className="text-vesper-text-tertiary uppercase">
            Hardware:
          </Typography>
          <Badge as={Link} to="/box" size="sm" variant={s.hardwareTone} subtle data-testid="footer-hardware">
            {s.hardware}
          </Badge>
        </div>
      </div>
      <div className="hidden items-center gap-vesper-3 lg:flex" data-testid="footer-stats">
        {box.isError && (
          <Tooltip content="The box did not answer. Figures are from the last good poll." wrapWithButton>
            <Warning className="h-5 w-5 text-vesper-icon-warning" aria-label="Box poll failed" />
          </Tooltip>
        )}
        {isRoboticsPath(pathname) ? <RunningPair /> : <Pair label="Models" value={s.total ? `${s.healthy}/${s.total}` : '---'} />}
        <Pair label="CPU" value={pct(host?.cpu_pct)} />
        <Pair label="RAM" value={pct(host?.ram_pct)} />
        <Pair label="Temp" value={s.avgTempC != null ? `${s.avgTempC.toFixed(1)}°C` : '---'} />
      </div>
    </footer>
  )
}
