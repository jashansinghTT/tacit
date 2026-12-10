// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { ShieldSolid, Warning } from '@tenstorrent/vesper/icons'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { Tag, type TagVariant } from '@tenstorrent/vesper/tag'
import { HEALTH_LABEL, type Health } from '@/lib/robotics'
import { MONO_STATUS } from '@/components/step/status'

/** Verified (tt's catalog says Tenstorrent checked it) or unverified (tt asks before serving it): obvious at a glance. */
export function VerifiedTag({ verified, size = 'sm' }: { verified: boolean; size?: 'sm' | 'md' }) {
  return verified ? (
    <Tag size={size} variant="success-subtle" icon={<ShieldSolid />} data-testid="tag-verified">
      Verified
    </Tag>
  ) : (
    <Tag size={size} variant="warning-subtle" icon={<Warning />} data-testid="tag-unverified">
      Unverified
    </Tag>
  )
}

const ROLE: Record<string, TagVariant> = { policy: 'accent-subtle', perception: 'info-subtle' }

/** Policy or perception (v3 D5); a model that is neither (the reference stack's speech and language models) has none. */
export function RoleTag({ role }: { role: string | null }) {
  if (!role) return null
  return (
    <Tag size="sm" variant={ROLE[role] ?? 'default'}>
      {role}
    </Tag>
  )
}

const HEALTH: Record<Health, { state: StatusIndicatorState; animated?: boolean }> = {
  ready: { state: 'ready' },
  busy: { state: 'progress' },
  starting: { state: 'queued', animated: true },
  down: { state: 'error' },
}

/** ready | busy | starting | down (v3 D4; busy: answered in the last 120 s, now in a long request). */
export function HealthIndicator({ health }: { health: Health }) {
  return <StatusIndicator as="span" state={HEALTH[health].state} animated={HEALTH[health].animated} label={HEALTH_LABEL[health]} className={MONO_STATUS} data-health={health} />
}
