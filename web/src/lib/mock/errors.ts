// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode: an error the fake backend answers with its status and the envelope's code.
export class MockHttpError extends Error {
  status: number
  code: string
  detail: Record<string, unknown>
  constructor(status: number, code: string, message: string, detail: Record<string, unknown> = {}) {
    super(message)
    this.status = status
    this.code = code
    this.detail = detail
  }
}

/** What this build of the robot part answers for a feature it does not have yet (docs/API.md "Robot v2"). */
export const unsupported = (message: string, next_step: string) => new MockHttpError(501, 'unsupported', message, { next_step })
