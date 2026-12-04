// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { create } from 'zustand'

/** The lesson language (text, narration and the tutor), set in Settings or the player; remembered here. */
function readLang(): string {
  try {
    return localStorage.getItem('tt-robotics.lang') || 'en'
  } catch {
    return 'en'
  }
}

interface AppState {
  lang: string
  setLang: (l: string) => void
}

/**
 * App-wide settings that are not server state. There are no personas (design brief 8.2): a plant terminal is
 * shared by real people, so a trainee picks their name on Lessons and an expert's name is a field on the skill.
 */
export const useApp = create<AppState>((set) => ({
  lang: readLang(),
  setLang: (lang) => {
    try {
      localStorage.setItem('tt-robotics.lang', lang)
    } catch {
      /* storage unavailable: the choice lasts for this tab */
    }
    set({ lang })
  },
}))
