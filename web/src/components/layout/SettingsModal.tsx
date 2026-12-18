// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Code } from '@tenstorrent/vesper/code'
import { Modal } from '@tenstorrent/vesper/modal'
import { Select } from '@tenstorrent/vesper/select'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { TabPanel, TabsList, TabsRoot, TabTrigger } from '@tenstorrent/vesper/tabs'
import { ThemeSwitcher } from '@tenstorrent/vesper/theme-switcher'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Typography } from '@tenstorrent/vesper/typography'
import type { ReactNode } from 'react'
import { useHealth, useSamples } from '@/lib/api/queries'
import { creditOf } from '@/lib/credits'
import { SampleCreditLine } from '@/components/media/Credit'
import { groupName, groupState, GROUP_STATE_LABEL, serveFor, useBoxStatus, type GroupState } from '@/lib/box'
import { CONSENT_TEXT } from '@/lib/consent'
import { TUTOR_LANGS } from '@/lib/langs'
import { usePipeline } from '@/lib/jobs'
import { useApp } from '@/lib/store'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { CopyField } from '@/components/ui/CopyField'
import { MONO_STATUS } from '@/components/step/status'

export type SettingsTab = 'general' | 'box' | 'data' | 'about'

const DOT: Record<GroupState, StatusIndicatorState> = { serving: 'ready', booting: 'progress', starting: 'progress', blocked: 'error', down: 'error', off: 'cancelled', idle: 'cancelled', not_started: 'cancelled' }

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-vesper-3">
      <Typography as="h3" variant="label-sm" className="text-vesper-text-secondary">
        {title}
      </Typography>
      {children}
    </section>
  )
}

function Copy({ children }: { children: ReactNode }) {
  return (
    <Typography variant="copy-sm" className="text-vesper-text-secondary">
      {children}
    </Typography>
  )
}

/** Theme and the default lesson language; both apply at once and are remembered in this browser. */
function GeneralTab() {
  const lang = useApp((s) => s.lang)
  const setLang = useApp((s) => s.setLang)
  return (
    <div className="flex flex-col gap-vesper-6">
      <Section title="Theme">
        <ThemeSwitcher size="lg" />
      </Section>
      <Section title="Lesson language">
        <Select
          size="sm"
          aria-label="Lesson language"
          options={TUTOR_LANGS.map((l) => ({ value: l.code, label: l.label }))}
          value={lang}
          onValueChange={(v) => v && setLang(v)}
          className="w-56"
          data-testid="settings-lang"
        />
        <Typography variant="copy-xs" className="text-vesper-text-tertiary">
          Lessons open in this language: their text, narration and the tutor's answers. A trainee can switch in the player.
        </Typography>
      </Section>
    </div>
  )
}

/** Where the app answers and what it talks to: read-only, with the backend's own commands. */
function BoxTab() {
  const health = useHealth()
  const box = useBoxStatus()
  const pipeline = usePipeline()
  const serves = pipeline.data?.filter((s) => s.key === 'serve')
  const chips = [...(box.data?.chips ?? [])].sort((a, b) => a.id - b.id)
  return (
    <div className="flex flex-col gap-vesper-6">
      <div className="grid gap-vesper-4 sm:grid-cols-2">
        <CopyField label="Backend URL" value={window.location.origin} testId="settings-url" />
        <CopyField label="TT-Robotics home" value={health.data?.home ?? '---'} testId="settings-home" />
      </div>
      <Typography as="p" variant="copy-xs-mono" className="text-vesper-text-tertiary" data-testid="settings-version">
        TT-Robotics {health.data?.version ?? '---'} · recipe {health.data?.recipe ?? '---'} · {box.data?.host ?? '---'}
      </Typography>
      <Section title="Model endpoints">
        <div className="overflow-x-auto rounded-vesper-2 bg-vesper-background-secondary p-vesper-4">
          <table className="w-full border-separate border-spacing-0" aria-label="Model endpoints" data-testid="settings-endpoints">
            <thead>
              <tr>
                {['Group', 'Chip', 'Ports', 'State'].map((h) => (
                  <th key={h} scope="col" className="border-b border-vesper-border-secondary px-vesper-3 pb-vesper-2 text-left font-normal">
                    <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
                      {h}
                    </Typography>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="[&>tr:first-child>td]:pt-vesper-3">
              {chips.map((c) => {
                const st = groupState(c, serveFor(c, serves))
                return (
                  <tr key={c.id} data-testid={`settings-endpoint-${c.id}`}>
                    <td className="px-vesper-3 py-vesper-2">
                      <Typography as="span" variant="copy-sm">
                        {groupName(c)}
                      </Typography>
                    </td>
                    <td className="px-vesper-3 py-vesper-2">
                      <Typography as="span" variant="copy-sm-mono">
                        chip {c.id}
                      </Typography>
                    </td>
                    <td className="px-vesper-3 py-vesper-2">
                      <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                        {c.models.map((m) => m.port).join(', ') || '---'}
                      </Typography>
                    </td>
                    <td className="px-vesper-3 py-vesper-2">
                      <StatusIndicator as="span" state={DOT[st]} label={GROUP_STATE_LABEL[st]} className={MONO_STATUS} />
                    </td>
                  </tr>
                )
              })}
              {!chips.length && (
                <tr>
                  <td colSpan={4} className="px-vesper-3 py-vesper-3">
                    <Typography as="span" variant="copy-sm" className="text-vesper-text-tertiary">
                      {box.isError ? 'The box did not answer.' : 'Loading…'}
                    </Typography>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Section>
      {box.data?.ps_command && <CommandBlock command={box.data.ps_command} label="List the running models" note="Every model served on this box, TT-Robotics' and anyone else's." testId="settings-ps" />}
    </div>
  )
}

/** Where the data lives, where exports go, and what an expert's consent covers. */
function DataTab() {
  const health = useHealth()
  const data = health.data?.data
  return (
    <div className="flex flex-col gap-vesper-6">
      {data ? (
        <CopyField label="Data directory" value={data} testId="settings-data" />
      ) : (
        <Section title="Data directory">
          <Copy>
            Inside the TT-Robotics home (<Code className="whitespace-nowrap">{health.data?.home ?? '…'}</Code>), unless <Code>TT_ROBOTICS_DATA</Code> moves it.
          </Copy>
        </Section>
      )}
      <Section title="Exports">
        <Copy>
          Each export is written inside the data directory, next to its skill in{' '}
          <Code className="whitespace-nowrap">skills/&lt;skill&gt;/robot/exports/</Code>, with a manifest that lists every file and its checksum.
        </Copy>
      </Section>
      <Section title="Consent">
        <blockquote className="border-l-2 border-vesper-border-accent-base pl-vesper-4">
          <Typography variant="copy-sm" className="text-vesper-text-primary" data-testid="settings-consent">
            {CONSENT_TEXT}
          </Typography>
        </blockquote>
        <Copy>
          Exporting a skill, any dataset made from it or any policy trained on it needs this consent; anything with video also needs consent for the video. Training, evaluation and deploying on this box need none. Consent is given on New skill and edited from a skill's menu.
        </Copy>
      </Section>
    </div>
  )
}

function AboutTab() {
  const health = useHealth()
  return (
    <div className="flex flex-col gap-vesper-4">
      <Copy>
        TT-Robotics {health.data?.version ?? ''} watches an expert do a hands-on task and turns it into a lesson for new hires and a skill a robot can learn.
        Every model runs on the Tenstorrent chips in this box.
      </Copy>
      <Copy>
        Chips are numbered from 0, as in <Code className="whitespace-nowrap">tt device status</Code>: chip N is device #N there and{' '}
        <Code className="whitespace-nowrap">--device-id N</Code> in every command TT-Robotics shows.
      </Copy>
      <Copy>Model licences: HaMeR (with MANO) and VGGT are for non-commercial use only; S2 Pro is under its research licence.</Copy>
      <SampleCredits />
      <TextButton as="a" href="/notices.txt" target="_blank" rel="noopener noreferrer" size="sm" variant="accent" className="self-start" data-testid="settings-notices">
        Third-party notices<span className="sr-only"> (opens in a new tab)</span>
      </TextButton>
    </div>
  )
}

/** The sample clips on this box and their credits, from the backend, worded as New skill shows them. */
function SampleCredits() {
  const samples = useSamples()
  const list = (samples.data ?? []).filter((s) => creditOf(s))
  if (!list.length) return null
  return (
    <Section title="Sample footage">
      <ul className="flex flex-col gap-vesper-2" data-testid="settings-sample-credits">
        {list.map((s) => (
          <li key={s.id} className="flex flex-col">
            <Typography as="span" variant="copy-sm" className="text-vesper-text-secondary">
              {s.title}
            </Typography>
            <SampleCreditLine sample={s} />
          </li>
        ))}
      </ul>
    </Section>
  )
}

/** Settings, a modal as in Open WebUI (design brief 9): General, Box, Data and About. Changes apply at once. */
export function SettingsModal({ open, tab, onTabChange, onOpenChange }: { open: boolean; tab: SettingsTab; onTabChange: (t: SettingsTab) => void; onOpenChange: (open: boolean) => void }) {
  return (
    <Modal open={open} onOpenChange={onOpenChange} title="Settings" description="Changes apply at once." width={640} closeOnClickOutside data-testid="settings-modal">
      {/* One height for every tab, so the dialog does not jump when the tab changes. */}
      <TabsRoot value={tab} onValueChange={(v) => onTabChange(v as SettingsTab)} className="flex min-h-[33rem] flex-col gap-vesper-6">
        <TabsList aria-label="Settings sections">
          <TabTrigger value="general" data-testid="settings-tab-general">
            General
          </TabTrigger>
          <TabTrigger value="box" data-testid="settings-tab-box">
            Box
          </TabTrigger>
          <TabTrigger value="data" data-testid="settings-tab-data">
            Data
          </TabTrigger>
          <TabTrigger value="about" data-testid="settings-tab-about">
            About
          </TabTrigger>
        </TabsList>
        <TabPanel value="general">{open && tab === 'general' && <GeneralTab />}</TabPanel>
        <TabPanel value="box">{open && tab === 'box' && <BoxTab />}</TabPanel>
        <TabPanel value="data">{open && tab === 'data' && <DataTab />}</TabPanel>
        <TabPanel value="about">{open && tab === 'about' && <AboutTab />}</TabPanel>
      </TabsRoot>
    </Modal>
  )
}
