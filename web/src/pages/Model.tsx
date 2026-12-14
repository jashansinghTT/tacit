// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useMemo, useState, type ReactNode } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { Button } from '@tenstorrent/vesper/button'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { TabPanel, TabsList, TabsRoot, TabTrigger } from '@tenstorrent/vesper/tabs'
import { Typography } from '@tenstorrent/vesper/typography'
import { formatDuration } from '@/lib/duration'
import { chipsLabel, notInThisBuild, toLogLines, useModelLogs, useRunning, useSpec, type RunningModel } from '@/lib/robotics'
import { useHeaderTitle } from '@/components/layout/title'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { EmptyState } from '@/components/ui/EmptyPill'
import { LogViewer } from '@/components/step/LogViewer'
import { BenchTab } from '@/components/robotics/BenchTab'
import { CheckTab } from '@/components/robotics/CheckTab'
import { NotInThisBuild } from '@/components/robotics/NotInThisBuild'
import { SimTab } from '@/components/robotics/SimTab'
import { SpecTab } from '@/components/robotics/SpecTab'
import { StopDialog } from '@/components/robotics/StopDialog'
import { HealthIndicator, RoleTag } from '@/components/robotics/tags'

const TABS = ['overview', 'spec', 'check', 'bench', 'sim'] as const
type Tab = (typeof TABS)[number]
const LABEL: Record<Tab, string> = { overview: 'Overview', spec: 'Spec', check: 'Check', bench: 'Bench', sim: 'Sim' }

function Fact({ label, children, wide }: { label: string; children: ReactNode; wide?: boolean }) {
  return (
    <div className={wide ? 'col-span-2 flex flex-col gap-vesper-1' : 'flex flex-col gap-vesper-1'}>
      <Typography as="dt" variant="label-xs" className="text-vesper-text-secondary">
        {label}
      </Typography>
      <dd className="flex flex-wrap items-center gap-vesper-2">{children}</dd>
    </div>
  )
}

const mono = (v: string) => (
  <Typography as="span" variant="copy-sm-mono" className="break-all">
    {v}
  </Typography>
)

const STARTED_BY: Record<string, string> = { 'tt-robotics': 'TT-Robotics', tt: 'tt serve', other: 'someone else' }

/** Overview: where it runs, how to reach it, its live log, and Stop. */
function Overview({ m, all }: { m: RunningModel; all: RunningModel[] }) {
  const logs = useModelLogs(m.name)
  const lines = useMemo(() => toLogLines(logs.data?.lines ?? []), [logs.data])
  const [stopping, setStopping] = useState(false)
  return (
    <div className="flex flex-col gap-vesper-8">
      <dl className="grid grid-cols-2 gap-vesper-5 rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary p-vesper-5 md:grid-cols-4" data-testid="model-facts">
        <Fact label="Health">
          <HealthIndicator health={m.health} />
        </Fact>
        <Fact label="Where">{mono(m.chips.length ? chipsLabel(m.chips) : 'the host CPU')}</Fact>
        <Fact label="Up">{mono(m.uptime_s != null ? formatDuration(m.uptime_s * 1000, { min: 0 }) ?? '---' : '---')}</Fact>
        <Fact label="Started by">{mono(STARTED_BY[m.started_by] ?? m.started_by)}</Fact>
        <Fact label="Endpoint" wide>
          {m.endpoint ? <CommandBlock command={m.endpoint} label="Endpoint" prompt={false} className="w-full" testId="model-endpoint" /> : mono('---')}
        </Fact>
        <Fact label="Bundle" wide>
          {mono(m.model)}
        </Fact>
        <Fact label="Container">{mono(m.container ?? '--- (a process)')}</Fact>
        <Fact label="Co-host">{mono(m.group ?? '---')}</Fact>
        <Fact label="Stack">{mono(m.stack ?? '---')}</Fact>
        <Fact label="Role">{m.role ? <RoleTag role={m.role} /> : mono('---')}</Fact>
      </dl>

      <section className="flex flex-col gap-vesper-3" aria-labelledby="model-log">
        <Typography as="h2" id="model-log" variant="heading-xs">
          Log
        </Typography>
        {notInThisBuild(logs.error) ? (
          <NotInThisBuild command={m.commands.logs ?? `tt robotics logs ${m.name}`} testId="logs-missing">
            follows it in a terminal on the box.
          </NotInThisBuild>
        ) : (
          <>
            <LogViewer lines={lines} label={`${m.name} log`} heightClass="h-80" emptyState={logs.isLoading ? 'Reading the log…' : 'Nothing in the log yet.'} />
            {(logs.data?.command ?? m.commands.logs) && <CommandBlock command={(logs.data?.command ?? m.commands.logs)!} label="Logs command" note="Follows the same log in a terminal on the box." />}
          </>
        )}
      </section>

      {m.commands.stop && (
        <section className="flex flex-col gap-vesper-3" aria-labelledby="model-stop">
          <Typography as="h2" id="model-stop" variant="heading-xs">
            Stop
          </Typography>
          <div className="flex flex-wrap items-center gap-vesper-4">
            <Button type="button" size="sm" variant="danger" onClick={() => setStopping(true)} data-testid="model-stop">
              Stop {m.name}
            </Button>
            <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary">
              Asks first, and says what else stops with it.
            </Typography>
          </div>
        </section>
      )}
      <StopDialog target={stopping ? { kind: 'model', model: m, all } : null} onClose={() => setStopping(false)} />
    </div>
  )
}

const URL_TABS = ['spec', 'check', 'bench', 'sim'] as const
type UrlTab = (typeof URL_TABS)[number]

/**
 * A policy server addressed by its URL (`/models/<url>`), one tt did not start: the CPU reference server, one on
 * another machine. Status does not list it, so there is no Overview or Stop; Spec, Check, Bench and Sim speak the
 * contract to the URL itself, as `tt robotics spec|check|bench|sim URL` do.
 */
function UrlPolicyPage({ url }: { url: string }) {
  const [params, setParams] = useSearchParams()
  const spec = useSpec(url)
  useHeaderTitle(url, { label: 'Models', to: '/' })
  const asked = params.get('tab') as UrlTab | null
  const tab: UrlTab = asked && URL_TABS.includes(asked) ? asked : 'spec'
  return (
    <div data-testid="page-model" data-role="policy" data-url={url} className="flex min-h-full flex-col">
      <TabsRoot value={tab} onValueChange={(t) => setParams({ tab: t }, { replace: true })} className="flex flex-1 flex-col">
        <div className="mx-auto flex w-full max-w-tt-robotics-column-wide flex-wrap items-center justify-between gap-vesper-3 px-vesper-6 pt-vesper-6 lg:px-vesper-10">
          <TabsList aria-label={`${url} sections`}>
            {URL_TABS.map((t) => (
              <TabTrigger key={t} value={t} data-testid={`model-tab-${t}`}>
                {LABEL[t]}
              </TabTrigger>
            ))}
          </TabsList>
          <Typography as="span" variant="copy-xs" className="text-vesper-text-secondary" data-testid="model-url-note">
            A policy server tt did not start: status does not list it.
          </Typography>
        </div>
        {URL_TABS.map((t) => (
          <TabPanel key={t} value={t} className="mx-auto w-full max-w-tt-robotics-column-wide px-vesper-6 pt-vesper-6 pb-vesper-16 lg:px-vesper-10">
            {t === 'spec' && <SpecTab name={url} />}
            {t === 'check' && <CheckTab name={url} />}
            {t === 'bench' && <BenchTab name={url} fps={spec.data?.fps ?? null} />}
            {t === 'sim' && <SimTab name={url} />}
          </TabPanel>
        ))}
      </TabsRoot>
    </div>
  )
}

/** `/models/:name`: a running model by its name, or a policy server by its URL. */
export default function ModelPage() {
  const { name = '' } = useParams()
  return /^https?:\/\//.test(name) ? <UrlPolicyPage url={name} /> : <RunningModelPage name={name} />
}

/**
 * A running model: Overview for every model; Spec, Check, Bench and Sim for a policy (they speak the policy-server
 * contract). The header reads `Models › name`; the tab is in `?tab=`.
 */
function RunningModelPage({ name }: { name: string }) {
  const [params, setParams] = useSearchParams()
  const status = useRunning()
  const all = useMemo(() => status.data?.models ?? [], [status.data])
  const m = all.find((x) => x.name === name)
  const policy = m?.role === 'policy'
  // the spec's fps sets the bench's default control rate; the Spec tab reads the same query
  const spec = useSpec(policy && m?.health !== 'starting' ? name : null)
  useHeaderTitle(name, { label: 'Models', to: '/' })

  const asked = params.get('tab') as Tab | null
  const tabs: Tab[] = policy ? [...TABS] : ['overview']
  const tab: Tab = asked && tabs.includes(asked) ? asked : 'overview'
  const setTab = (t: string) => setParams(t === 'overview' ? {} : { tab: t }, { replace: true })

  if (notInThisBuild(status.error)) {
    return (
      <div data-testid="page-model" className="mx-auto w-full max-w-tt-robotics-column px-vesper-6 py-vesper-8">
        <NotInThisBuild command="tt robotics status" testId="model-status-missing">
          shows {name} and what else runs, from a terminal on the box.
        </NotInThisBuild>
      </div>
    )
  }
  if (status.isLoading) {
    return (
      <div data-testid="page-model" className="mx-auto flex w-full max-w-tt-robotics-column-wide flex-col gap-vesper-4 px-vesper-6 py-vesper-8">
        <Skeleton height={40} />
        <Skeleton height={200} className="rounded-vesper-2" />
      </div>
    )
  }
  if (!m) {
    return (
      <div data-testid="page-model" className="px-vesper-6">
        <EmptyState
          title={`${name} is not running`}
          testId="model-not-running"
          action={
            <Button as={Link} to="/" size="sm">
              Go to Models
            </Button>
          }
        >
          Nothing called {name} runs on this box now. It may have been stopped; Models lists what runs and what can.
        </EmptyState>
      </div>
    )
  }

  return (
    <div data-testid="page-model" data-role={m.role} className="flex min-h-full flex-col">
      <TabsRoot value={tab} onValueChange={setTab} className="flex flex-1 flex-col">
        <div className="mx-auto flex w-full max-w-tt-robotics-column-wide flex-wrap items-center justify-between gap-vesper-3 px-vesper-6 pt-vesper-6 lg:px-vesper-10">
          <TabsList aria-label={`${name} sections`}>
            {tabs.map((t) => (
              <TabTrigger key={t} value={t} data-testid={`model-tab-${t}`}>
                {LABEL[t]}
              </TabTrigger>
            ))}
          </TabsList>
          <div className="flex items-center gap-vesper-3">
            <HealthIndicator health={m.health} />
            <Typography as="span" variant="copy-xs-mono" className="text-vesper-text-secondary">
              {m.chips.length ? chipsLabel(m.chips) : 'CPU'} · {m.model}
            </Typography>
          </div>
        </div>
        {tabs.map((t) => (
          <TabPanel key={t} value={t} className="mx-auto w-full max-w-tt-robotics-column-wide px-vesper-6 pt-vesper-6 pb-vesper-16 lg:px-vesper-10">
            {t === 'overview' && <Overview m={m} all={all} />}
            {t === 'spec' && <SpecTab name={name} />}
            {t === 'check' && <CheckTab name={name} />}
            {t === 'bench' && <BenchTab name={name} fps={spec.data?.fps ?? null} />}
            {t === 'sim' && <SimTab name={name} />}
          </TabPanel>
        ))}
      </TabsRoot>
    </div>
  )
}
