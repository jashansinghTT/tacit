import { Code } from '@tenstorrent/vesper/code'
import { Modal } from '@tenstorrent/vesper/modal'
import { TabPanel, TabsList, TabsRoot, TabTrigger } from '@tenstorrent/vesper/tabs'
import { ThemeSwitcher } from '@tenstorrent/vesper/theme-switcher'
import { Typography } from '@tenstorrent/vesper/typography'
import { useHealth } from '@/lib/api/queries'

export type SettingsTab = 'general' | 'about'

/**
 * Settings, a modal as in Open WebUI. This is the shell's first cut (General and About); the
 * `ui2` card fills in the Box and Data tabs.
 */
export function SettingsModal({ open, tab, onTabChange, onOpenChange }: { open: boolean; tab: SettingsTab; onTabChange: (t: SettingsTab) => void; onOpenChange: (open: boolean) => void }) {
  const health = useHealth()
  return (
    <Modal open={open} onOpenChange={onOpenChange} title="Settings" description="Changes apply at once." width={640} closeOnClickOutside data-testid="settings-modal">
      <TabsRoot value={tab} onValueChange={(v) => onTabChange(v as SettingsTab)} className="flex flex-col gap-vesper-6">
        <TabsList>
          <TabTrigger value="general">General</TabTrigger>
          <TabTrigger value="about">About</TabTrigger>
        </TabsList>
        <TabPanel value="general" className="flex flex-col gap-vesper-4">
          <div className="flex flex-col gap-vesper-2">
            <Typography as="span" variant="label-sm" className="text-vesper-text-secondary">
              Theme
            </Typography>
            <ThemeSwitcher size="lg" />
          </div>
        </TabPanel>
        <TabPanel value="about" className="flex flex-col gap-vesper-4">
          <Typography variant="copy-sm" className="text-vesper-text-secondary">
            Tacit {health.data?.version ?? ''} watches an expert do a hands-on task and turns it into a lesson for new
            hires and a skill a robot can learn. Every model runs on the Tenstorrent chips in this box.
          </Typography>
          <Typography variant="copy-sm" className="text-vesper-text-secondary">
            Chips are numbered from 0, as in <Code className="whitespace-nowrap">tt device status</Code>: chip N is
            device #N there and <Code className="whitespace-nowrap">--device-id N</Code> in every command Tacit shows.
          </Typography>
          <Typography variant="copy-sm" className="text-vesper-text-secondary">
            Model licences: HaMeR (with MANO) and VGGT are for non-commercial use only; S2 Pro is under its research
            licence. Sample footage is credited where it plays.
          </Typography>
        </TabPanel>
      </TabsRoot>
    </Modal>
  )
}
