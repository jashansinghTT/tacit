// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { Button } from '@tenstorrent/vesper/button'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { Ellipses } from '@tenstorrent/vesper/icons'
import { Menu } from '@tenstorrent/vesper/menu'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { TabPanel, TabsList, TabsRoot, TabTrigger } from '@tenstorrent/vesper/tabs'
import { addToast } from '@tenstorrent/vesper/toast'
import { Typography } from '@tenstorrent/vesper/typography'
import { useSkill } from '@/lib/api/queries'
import { copyText } from '@/lib/clipboard'
import { fmtDuration } from '@/lib/format'
import { useHeaderTitle } from '@/components/layout/title'
import { EmptyState } from '@/components/ui/EmptyPill'
import { SkillPipeline } from '@/components/pipeline/SkillPipeline'
import { ConsentModal, DeleteSkillModal, RenameSkillModal } from '@/components/skill/SkillDialogs'
import { AuditTab } from '@/components/skill/AuditTab'
import { LessonTab, pendingWhys } from '@/components/skill/LessonTab'

type Tab = 'pipeline' | 'lesson' | 'audit'

/** Old `?tab=` values (design brief 8.3): overview, twin, sop and answer live in Lesson; verify in Pipeline. */
function tabOf(v: string | null): { tab: Tab; view?: 'overview' | 'twin' | 'sop' | 'answer' } {
  if (v === 'lesson' || v === 'audit') return { tab: v }
  if (v === 'overview' || v === 'twin' || v === 'sop' || v === 'answer') return { tab: 'lesson', view: v }
  return { tab: 'pipeline' }
}

const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })

/**
 * One skill (`/skills/:id`): Pipeline (default), Lesson and Audit as tabs (design brief 9). The header
 * reads `Skills › <name>`; the expert, date and length sit beside the tabs with a menu for the rest.
 */
export default function SkillPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const { tab, view } = tabOf(params.get('tab'))
  const skill = useSkill(id)
  const s = skill.data
  const [dialog, setDialog] = useState<'rename' | 'consent' | 'delete' | null>(null)
  useHeaderTitle(s?.title, { label: 'Skills', to: '/skills' })

  if (skill.isError) {
    return (
      <div data-testid="page-skill" className="px-vesper-6">
        <EmptyState
          title="Skill not found"
          action={
            <Button as={Link} to="/skills" size="sm">
              Go to Skills
            </Button>
          }
        >
          There is no skill {id} on this box. It may have been deleted.
        </EmptyState>
      </div>
    )
  }
  if (!s) {
    return (
      <div data-testid="page-skill" className="mx-auto flex w-full max-w-tt-robotics-column flex-col gap-vesper-4 px-vesper-6 py-vesper-6">
        <Skeleton height={40} />
        <Skeleton height={160} className="rounded-vesper-2" />
        <Skeleton height={160} className="rounded-vesper-2" />
      </div>
    )
  }

  const pending = pendingWhys(s)
  const consented = s.consent.motion_data ?? s.consent.motion
  const setTab = (t: string) => setParams(t === 'pipeline' ? {} : { tab: t }, { replace: true })

  return (
    <div data-testid="page-skill" className="flex min-h-full flex-col">
      <TabsRoot value={tab} onValueChange={setTab} className="flex flex-1 flex-col">
        <div className="mx-auto flex w-full max-w-tt-robotics-column flex-wrap items-center justify-between gap-vesper-3 px-vesper-6 pt-vesper-6">
          <TabsList aria-label="Skill sections">
            <TabTrigger value="pipeline" data-testid="skill-tab-pipeline">
              Pipeline
            </TabTrigger>
            <TabTrigger value="lesson" data-testid="skill-tab-lesson">
              Lesson{pending > 0 ? ` (${pending})` : ''}
            </TabTrigger>
            <TabTrigger value="audit" data-testid="skill-tab-audit">
              Audit
            </TabTrigger>
          </TabsList>
          <div className="flex items-center gap-vesper-2">
            <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary" data-testid="skill-meta">
              {s.expert?.name} · {day(s.created_at)} · {fmtDuration(s.source.duration)} · {consented ? 'consent given' : 'no consent yet'}
            </Typography>
            <Menu
              as={IconButton}
              size="xs"
              variant="ghost"
              icon={<Ellipses />}
              align="end"
              aria-label={`More for ${s.title}`}
              data-testid="skill-actions"
              items={[
                { text: 'Rename', onSelect: () => setDialog('rename') },
                { text: 'Edit consent', onSelect: () => setDialog('consent') },
                {
                  text: 'Copy skill id',
                  onSelect: () =>
                    void copyText(s.id).then((how) =>
                      addToast(how === 'clipboard' || how === 'fallback' ? { variant: 'success', timeout: 3000, content: `Copied ${s.id}.` } : { variant: 'danger', timeout: false, content: `Couldn't copy: ${s.id}` }),
                    ),
                },
                { text: 'Delete', onSelect: () => setDialog('delete'), style: 'danger' },
              ]}
            />
          </div>
        </div>
        <TabPanel value="pipeline" className="mx-auto w-full max-w-tt-robotics-column px-vesper-6 pt-vesper-6 pb-vesper-16">
          <SkillPipeline skill={s} />
        </TabPanel>
        <TabPanel value="lesson" className="mt-vesper-6 flex-1">
          {s.status === 'ready' ? (
            <LessonTab skill={s} focus={view} />
          ) : (
            <EmptyState title="No lesson yet">The lesson is written when the video has been turned into a skill (step 01 in Pipeline).</EmptyState>
          )}
        </TabPanel>
        <TabPanel value="audit" className="mt-vesper-6 flex-1">
          {s.status === 'ready' ? <AuditTab skill={s} /> : <EmptyState title="Nothing to audit against yet">Audits compare a worker's run with the finished skill.</EmptyState>}
        </TabPanel>
      </TabsRoot>
      <RenameSkillModal skill={dialog === 'rename' ? s : null} onClose={() => setDialog(null)} />
      <ConsentModal skill={dialog === 'consent' ? s : null} onClose={() => setDialog(null)} />
      <DeleteSkillModal skill={dialog === 'delete' ? s : null} onClose={() => setDialog(null)} onDeleted={() => navigate('/skills')} />
    </div>
  )
}
