import { useEffect, useState } from 'react'
import { BoxIcon, FileText, LayoutList, MessageCircleQuestion } from 'lucide-react'
import type { Skill } from '@/lib/api/types'
import { useTracks, useTwin } from '@/lib/api/queries'
import { usePlayback } from '@/lib/playback'
import { Tabs } from '@/components/ui'
import { LegacyPage } from '@/components/layout/LegacyPage'
import { OverviewTab } from './OverviewTab'
import { TwinTab } from './TwinTab'
import { SopTab } from './SopTab'
import { AnswerTab } from './AnswerTab'
import { AuditTab } from './AuditTab'

type View = 'overview' | 'twin' | 'sop' | 'answer'

/**
 * The skill's lesson content from v1 (video with overlays, 3D twin, SOP, pending whys), kept working
 * in a legacy island until the `ui2` card rebuilds the Lesson tab (checklist 11).
 */
export function LegacyLessonTab({ skill, initial = 'overview' }: { skill: Skill; initial?: View }) {
  const [view, setView] = useState<View>(initial)
  const tracks = useTracks(skill.id, view === 'overview' || view === 'twin')
  const twin = useTwin(skill.id, view === 'twin')
  const pb = usePlayback(skill.source.duration || 1)
  useEffect(() => {
    pb.setLoop(null)
    // reset the loop when switching skills
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [skill.id])
  const pending = skill.qa.filter((q) => !q.answer).length
  return (
    <LegacyPage>
      <div className="mx-auto w-full max-w-[1680px] px-4 pt-6 pb-24 lg:px-6">
        <Tabs<View>
          label="Lesson sections"
          value={view}
          onChange={setView}
          className="mb-5"
          items={[
            { key: 'overview', label: 'Overview', icon: <LayoutList className="size-4" /> },
            { key: 'twin', label: 'Twin', icon: <BoxIcon className="size-4" /> },
            { key: 'sop', label: 'SOP', icon: <FileText className="size-4" /> },
            { key: 'answer', label: 'Answer questions', icon: <MessageCircleQuestion className="size-4" />, count: pending },
          ]}
        />
        <div role="tabpanel" aria-label={view}>
          {view === 'overview' && <OverviewTab skill={skill} tracks={tracks.data} pb={pb} />}
          {view === 'twin' && <TwinTab skill={skill} twin={twin.data} tracks={tracks.data} pb={pb} loading={twin.isLoading} />}
          {view === 'sop' && <SopTab skill={skill} />}
          {view === 'answer' && <AnswerTab skill={skill} />}
        </div>
      </div>
    </LegacyPage>
  )
}

/** v1's "audit a worker's run", kept in a legacy island until `ui2` rebuilds it. */
export function LegacyAuditTab({ skill }: { skill: Skill }) {
  return (
    <LegacyPage>
      <div className="mx-auto w-full max-w-[1680px] px-4 pt-6 pb-24 lg:px-6">
        <AuditTab skill={skill} />
      </div>
    </LegacyPage>
  )
}
