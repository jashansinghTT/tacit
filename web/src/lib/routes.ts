// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

/**
 * The seven routes (design brief 8.1) and the header title of each. Settings is a modal, not a
 * route. Pages may refine the title with `useHeaderTitle` (a skill's or a lesson's name).
 */
export const ROUTE_TITLES: [RegExp, string][] = [
  [/^\/$/, 'Skills'],
  [/^\/new\/?$/, 'New skill'],
  [/^\/skills\/[^/]+/, 'Skill'],
  [/^\/lessons\/[^/]+/, 'Lesson'],
  [/^\/lessons\/?$/, 'Lessons'],
  [/^\/runs\/?$/, 'Runs'],
  [/^\/box\/?$/, 'Box'],
  [/^\/_primitives$/, 'Primitives'],
]

export function routeTitle(pathname: string): string {
  return ROUTE_TITLES.find(([re]) => re.test(pathname))?.[1] ?? 'Page not found'
}
