// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

/**
 * The routes and the header title of each: the Robotics section (v3: Models at `/`), the reference app
 * (design brief 8.1; Skills at `/skills`), Runs and Box. Settings is a modal, not a route. Pages may
 * refine the title with `useHeaderTitle` (a skill's or a lesson's name).
 */
export const ROUTE_TITLES: [RegExp, string][] = [
  [/^\/$/, 'Models'],
  [/^\/models\/[^/]+/, 'Model'],
  [/^\/train\/?$/, 'Train'],
  [/^\/datasets\/?$/, 'Datasets'],
  [/^\/skills\/?$/, 'Skills'],
  [/^\/new\/?$/, 'New skill'],
  [/^\/skills\/[^/]+/, 'Skill'],
  [/^\/lessons\/[^/]+/, 'Lesson'],
  [/^\/lessons\/?$/, 'Lessons'],
  [/^\/runs\/?$/, 'Runs'],
  [/^\/box\/?$/, 'Box'],
  [/^\/_primitives$/, 'Primitives'],
]

/** The Robotics section (Models, a model's page, Train, Datasets): its header and footer count what `status` runs. */
export const isRoboticsPath = (pathname: string) => /^\/($|models\/|train\/?$|datasets\/?$)/.test(pathname)

export function routeTitle(pathname: string): string {
  return ROUTE_TITLES.find(([re]) => re.test(pathname))?.[1] ?? 'Page not found'
}
