# Design review: ui2 slices 1-2 on release 3bdf2bc (v2.0.0b1), real stack — QA

Written 2026-11-30 23:19Z from `date -u`. The release's built UI as served by `tt tacit` (2.0.0b1 at
`~/.local/share/tenstorrent/bin/tacit`) on QA's instance (:18714, its own home), light and dark at 1440px.
Checks: `web/e2e/v2/skilltabs.qa.ts` (new, v2/qa 2626d8a) **6/6 passed** on the release and 6/6 on the mock;
`lessons.qa.ts` 4/4 and the Settings shell checks passed in H9 on this release. Shots: `skill-lesson`,
`skill-audit`, `skill-audit-command`, `settings-{general,box,data,about}`, `lessons*`, `lesson-player*` under
the final H9 run's `shots/{light,dark}/`.

## Slice 1: Lessons and the lesson player (unchanged since `reviews/ui2-47d84b4.md`)

Passes on real data as on the mock: "Who is learning?" first, cards with "N steps · m:ss", Progress tab; the
player's rail, Watch | Practise, language, overlays with aria-pressed, the why, Ask the expert with its
sources. Axe clean.

## Slice 2: Skill → Lesson (§9)

Passes. The recording with Hands · Gaze · Parts · Body chips (all expose their state), a "Video | 3D" switch;
each step as a card with keyframe, mono index and time range, instruction, and a "Why" block with the 2px
accent rule; every inferred why carries a warning-subtle "Inferred" tag and an "Answer" button named
"Answer why for step N" (6 of 6 on a fresh skill, as expected before the expert answers); the question asked
during capture is quoted under its step. Safety in a warning-subtle box, the work instruction rendered from
markdown with "Download .md", a quiz preview marking the right answer, and the open count as the tab's badge
("Lesson (6)"), which is how the brief merges the old Answer-questions tab. Axe clean.

## Slice 2: Skill → Audit (§9, §10)

Passes. One step panel "Audit a worker's run" (status "Not run", Run), a keyboard-reachable drop zone that
says the video stays on the box, a labelled "Worker's name" field, and once a video is chosen the exact
command from the backend's renderer: `tt tacit audit run sk_245539fb sort.mp4 --worker 'Sam Okafor'` with
"Same as pressing Run." Before any audit, an empty state says what an audit returns. Axe clean. (QA chose a
file and typed a name; it did not press Run.)

## Slice 2: Settings (§9)

Passes: a 640px modal, "Changes apply at once."; General (ThemeSwitcher, lesson language); Box (backend URL
and Tacit home as copy fields, version · recipe · host, the four groups with chip, ports and state, `tt model
ps` as a copyable command); Data (data directory, where exports go, the consent text and what it covers);
About (version and what Tacit does, chip numbering against `tt device status` and `--device-id N`, the model
licences). Axe clean.

## Deviations for the lead (small; none blocks)

1. **About has no sample credits and no link to the third-party notices.** It says footage "is credited where
   it plays". `web/THIRD_PARTY_NOTICES.md` exists and is complete (Vesper, Base UI, lucide, both fonts with
   OFL, Apache texts), but it is not in `web/dist` or linked from the app (rubric L1 ✓ for the file, L4 ~).
2. **Box shows no tt-cli version** (brief lists it beside the backend URL); the footer reads "TACIT 2.0.0B1"
   without tt's version, and CSS uppercasing turns the version's "b1" into "B1".
3. **Settings is 31px taller on Box** (641 vs 610px) with four groups at 900px high, so the dialog jumps when
   switching tabs; SettingsModal means it to keep one height (min-h 30rem).
4. **SOP headings are one size down from §9's Y5** (h1 → heading-xs, h2 → label-md) and the SOP runs the full
   60rem column rather than 70ch. The demotion keeps the page outline right under the "Work instruction" h2;
   the line length is the only part worth changing.
5. "Open as a trainee" is a subtle Button, not a TextButton. Fine as is.

Fixed since earlier reviews, checked on this release: `web/dist` no longer ships `bg/*.mp4` (I2); no
`fonts.googleapis` and no `mockFetch` in `dist` (L5).
