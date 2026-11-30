import { EmptyState } from '@/components/ui/EmptyPill'

/** Every job, newest first, with its command and log (checklist 10). A placeholder until then. */
export default function RunsPage() {
  return (
    <div data-testid="page-runs" className="px-vesper-6">
      <EmptyState title="No runs to show yet">
        Every job Tacit runs (processing a video, building a dataset, training, evaluating, exporting) will be listed here
        with its command and its log.
      </EmptyState>
    </div>
  )
}
