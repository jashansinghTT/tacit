// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

/** What the robot results call the evaluation splits. */
export const SPLIT: Record<string, string> = { train: 'train', val: 'validation', test_id: 'test (in distribution)', test_ood: 'test (held out)' }

/** The failure categories of an evaluation episode (docs/API.md "Robot v2"), in words. */
export const CATEGORY: Record<string, string> = {
  timeout_pick: 'ran out of time picking',
  timeout_place: 'ran out of time placing',
  dropped: 'dropped the part',
  wrong_place: 'put it in the wrong place',
  incomplete: 'did not finish',
  tracking: 'lost tracking',
  unreachable: 'could not reach',
  sim_error: 'simulator error',
  stopped: 'stopped',
  other: 'other',
}
