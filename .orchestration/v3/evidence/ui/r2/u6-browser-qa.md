## QA Report: U6 pages (Models, the Serve dialog's preflight) on the real API, 2026-12-14 19:38 UTC

Where: main's backend (`fc2ced4`: core's preflight `15b5f50` and onboard's `/first` `cc010f6`) from main's venv on
:8740, scratch home `/tmp/ui-main-home.Pf2S`, serving my build of `v3/ui` (`76d16d6`'s pages). Headless Chromium,
read-only (`u6-browser-qa.mjs`, log `u6-browser-qa.txt`, screenshots in `qa/`). The box as it was: every chip held
(vision 0, speech 1, llm 2, xvla-base-p150 3), so the Serve dialog's real preflight is a refusal.

### Smoke
- Console errors: 0. Network: no 4xx/5xx.
- One non-GET request: `POST /api/pipeline/preview` from the New skill page while visiting every nav link. It renders a
  command from the form (`steps.preview`: `{command, argv}`), changes nothing; it is round 1's page, not U6.
- Models ready (catalog, running, held-chips line) in 885 ms. Core Web Vitals: LCP 380 ms ✓, INP 24 ms ✓,
  CLS 0.26 ✗, of which:
  - 0.147 on load: the catalog section moves down when the Running table replaces its 240 px skeleton. The same on
    main's round-1 build (`qa/cls-main.txt`, measured with main's `index-CFVwZ_4v.js`): it predates round 2. Follow-up.
  - 0.118 in the Serve dialog: new. It opened with "Checking…" and grew when core's preflight arrived about a second
    later (core's first read of a bundle asks tt for its plan); the centred dialog moved up, and Vesper's full-screen
    scrim (`.vesper-modal:before`) moves with it, so its area inflates the score. Fixed in `a5082d5`: hovering or
    focusing a Serve for 150 ms reads the preflight ahead. On the real API (`qa/cls-v3-ui-hover.txt`): 0 after 1.5 s of
    hover; still 0.118 with a click under ~1 s of hover on a bundle's first read per backend process (tt's plan), 0
    once read.

### Interactions (read-only)
- [✓] Nav links: 8/8 load their page (Models, Train, Datasets, Skills, New skill, Lessons, Runs, Box). (The script's
  "not found|404" check matched "04" in the Box page's chip list: a false positive.)
- [✓] Keyboard: Enter on a Serve opens the dialog; 14 Tabs stay inside it (each holder's command, copy, Stop); Escape
  closes it and focus returns to the Serve pressed.
- [✓] Stop from the preflight opens the Stop dialog over the Serve dialog ("Stop the vision co-host? … they stop too");
  Cancel; nothing stopped (`u6-ui-real.txt`).

### Visual
- Screenshots at 375, 768, 1440 px, light and dark: Models (the held-chips line) and the refused Serve dialog
  (`qa/models-*.png`, `qa/serve-refused-*.png`). No horizontal overflow at any width; the line wraps inside the page;
  the dialog stays inside the viewport and scrolls.
- Baseline: none committed, so regression comparison is INCONCLUSIVE; compared by eye with the mock's screenshots.

### Accessibility
- axe (WCAG 2.2 AA tags): 0 violations on Models and on the refused Serve dialog, at all three widths, light and dark.
- Landmarks: nav, header, main, footer; one h1 (Models), h2 per section.
- Stop buttons say "Stop" with the holder in their accessible name ("Stop vision"); a manual screen-reader pass was not
  done (axe covers part of WCAG only).

### Verdict: SHIP WITH FIXES: 0 blockers. The dialog's shift is fixed for a person who hovers before clicking; the
load shift predates round 2 (follow-up); visual regression INCONCLUSIVE (no baseline).
