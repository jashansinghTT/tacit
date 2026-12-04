// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Component, type ErrorInfo, type ReactNode } from 'react'
import { Button } from '@tenstorrent/vesper/button'
import { Typography } from '@tenstorrent/vesper/typography'
import { EmptyPill } from '@/components/ui/EmptyPill'

interface State {
  error: unknown
}

function message(error: unknown) {
  if (error instanceof Error) return error.message
  return String(error)
}

/**
 * A page that throws while rendering replaces only itself; the sidebar, header and footer stay.
 * The shell keys it by pathname, so moving to another page clears the error.
 */
export class PageErrorBoundary extends Component<{ children?: ReactNode }, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: unknown): State {
    return { error: error ?? new Error('Unknown error') }
  }

  componentDidCatch(error: unknown, info: ErrorInfo) {
    console.error('Page crashed:', error, info.componentStack)
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <div role="alert" data-testid="page-error" className="flex min-h-full flex-col items-center justify-center gap-vesper-4 p-vesper-10 text-center">
        <EmptyPill>Something went wrong on this page</EmptyPill>
        <Typography variant="copy-sm" className="max-w-md text-vesper-text-secondary">
          The rest of TT-Robotics still works. Try again, or reload the page.
        </Typography>
        <Typography
          as="pre"
          variant="label-xs-mono"
          className="max-h-40 max-w-2xl overflow-auto rounded-vesper-1 bg-vesper-tint-neutral-200 p-vesper-3 text-left break-words whitespace-pre-wrap text-vesper-text-secondary"
        >
          {message(this.state.error)}
        </Typography>
        <div className="flex gap-vesper-3">
          <Button type="button" size="sm" variant="tertiary" onClick={() => this.setState({ error: null })}>
            Try again
          </Button>
          <Button type="button" size="sm" onClick={() => window.location.reload()}>
            Reload page
          </Button>
        </div>
      </div>
    )
  }
}
