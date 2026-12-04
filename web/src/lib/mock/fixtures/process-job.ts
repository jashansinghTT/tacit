// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// A real processing job, captured on the box on 2026-11-30 (job_7e097eae: a 38.2 s clip through the
// four model groups in 102 s; evidence/app/real-stack-check.md). Mock mode replays it, time-compressed,
// so the step panel and the log are built against what the backend really says.

export const PROCESS_STAGES: { name: string; label: string; ms: number; detail: string; models?: string[]; standalone?: string }[] = [
  { name: "decode", label: "Decode the video", ms: 3252, detail: "1280x720, 38.2 s" },
  { name: "perceive", label: "Hands, gaze and parts", ms: 29643, detail: "382 frames", models: ["MediaPipe@cpu", "HaMeR@0", "Gaze-LLE@0", "RF-DETR@0"] },
  { name: "steps", label: "Find the steps", ms: 45, detail: "6 steps; objects: clock" },
  { name: "write", label: "Write steps, why and SOP", ms: 16360, detail: "\"Hand Positioning on Bench\"", models: ["gpt-oss-20b@2"] },
  { name: "verify", label: "3D check", ms: 3443, detail: "score 0.92: verified", models: ["VGGT-1B@0"], standalone: "verify" },
  { name: "twin", label: "3D twin", ms: 108, detail: "382 frames, 60000 points" },
  { name: "narrate", label: "Narration", ms: 49382, detail: "3 of 7 lines now, the rest in the background", models: ["S2 Pro@1"] },
  { name: "ready", label: "Ready", ms: 6, detail: "6 steps, verification verified" },
]

/** The job's log: seconds from the start, level and text, exactly as written. */
export const PROCESS_LOG: { at: number; level: string; text: string }[] = [
  { at: 0.0, level: "info", text: "▸ Decode the video: transcode for the browser, sample at 10 fps" },
  { at: 3.252, level: "info", text: "✓ Decode the video 3.3s: 1280x720, 38.2 s" },
  { at: 3.254, level: "info", text: "▸ Hands, gaze and parts (MediaPipe@cpu, HaMeR@0, Gaze-LLE@0, RF-DETR@0)" },
  { at: 4.222, level: "info", text: "  10 / 382 frames" },
  { at: 6.573, level: "info", text: "  40 / 382 frames" },
  { at: 8.968, level: "info", text: "  70 / 382 frames" },
  { at: 11.347, level: "info", text: "  100 / 382 frames" },
  { at: 13.681, level: "info", text: "  130 / 382 frames" },
  { at: 15.839, level: "info", text: "  160 / 382 frames" },
  { at: 18.259, level: "info", text: "  190 / 382 frames" },
  { at: 20.848, level: "info", text: "  220 / 382 frames" },
  { at: 23.354, level: "info", text: "  250 / 382 frames" },
  { at: 25.522, level: "info", text: "  280 / 382 frames" },
  { at: 27.746, level: "info", text: "  310 / 382 frames" },
  { at: 29.817, level: "info", text: "  340 / 382 frames" },
  { at: 31.983, level: "info", text: "  370 / 382 frames" },
  { at: 32.898, level: "info", text: "✓ Hands, gaze and parts 29.6s: 382 frames" },
  { at: 32.901, level: "info", text: "▸ Find the steps: carried objects, hand activity and gaze" },
  { at: 32.946, level: "info", text: "✓ Find the steps 0.0s: 6 steps; objects: clock" },
  { at: 32.949, level: "info", text: "▸ Write steps, why and SOP (gpt-oss-20b@2)" },
  { at: 39.545, level: "info", text: "  steps, why notes and robot program written" },
  { at: 49.309, level: "info", text: "✓ Write steps, why and SOP 16.4s: \"Hand Positioning on Bench\"" },
  { at: 49.311, level: "info", text: "▸ 3D check (VGGT-1B@0)" },
  { at: 52.754, level: "info", text: "✓ 3D check 3.4s: score 0.92: verified" },
  { at: 52.763, level: "info", text: "▸ 3D twin: body, hands, gaze and parts in the rebuilt scene" },
  { at: 52.871, level: "info", text: "✓ 3D twin 0.1s: 382 frames, 60000 points" },
  { at: 52.875, level: "info", text: "▸ Narration (S2 Pro@1)" },
  { at: 73.67, level: "info", text: "  1 / 7 lines" },
  { at: 87.043, level: "info", text: "  2 / 7 lines" },
  { at: 102.254, level: "info", text: "  3 / 7 lines" },
  { at: 102.257, level: "info", text: "✓ Narration 49.4s: 3 of 7 lines now, the rest in the background" },
  { at: 102.259, level: "info", text: "▸ Ready" },
  { at: 102.264, level: "info", text: "✓ Ready 0.0s: 6 steps, verification verified" },
  { at: 102.288, level: "info", text: "Done" },
]
