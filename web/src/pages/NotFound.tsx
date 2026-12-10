// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Link, useLocation } from 'react-router-dom'
import { Button } from '@tenstorrent/vesper/button'
import { EmptyState } from '@/components/ui/EmptyPill'

export default function NotFoundPage() {
  const { pathname } = useLocation()
  return (
    <div data-testid="page-notfound" className="px-vesper-6">
      <EmptyState
        title="Page not found"
        action={
          <Button as={Link} to="/" size="sm" variant="primary">
            Go to Models
          </Button>
        }
      >
        Nothing lives at <span className="font-vesper-mono">{pathname}</span>. Models, the reference app, Runs and Box are in the sidebar.
      </EmptyState>
    </div>
  )
}
