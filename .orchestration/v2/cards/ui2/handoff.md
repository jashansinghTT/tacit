# Handoff: ui2 polish from qa's review (ui2-3bdf2bc.md)

Merge **9d692c3** on branch `v2/ui2` (`~/tacit-wt/v2-ui2`; the worktree is clean and equals that commit). It is one
commit on main ba46631, so `git merge --no-ff v2/ui2` is clean. Web only.

| qa item | Fix in 9d692c3 |
|---|---|
| 1. About: no sample credits, no link to the notices | About lists the backend's sample clips (`/api/samples`) with their credits, worded as New skill shows them (`SampleCreditLine`), and links "Third-party notices" to `/notices.txt`. A small Vite plugin emits `notices.txt` from `web/THIRD_PARTY_NOTICES.md` into `dist` at build and serves it in dev; the backend's SPA route already serves root files of `web/dist`. |
| 2. Version uppercased (2.0.0B1); no tt-cli version | The footer shows the version as the backend reports it (`TACIT 2.0.0b1`: the button's uppercase no longer reaches the version). tt-cli's version is not shown: the backend does not report it, and none is made up. |
| 3. Settings 31px taller on Box | One height on every tab (`min-h-[33rem]`; measured 658px on General, Box, Data and About, light and dark, at 1440×900). |
| 4. SOP full column width | The work instruction keeps its heading levels and the card's width; its text is capped at 70ch. |
| 5. "Open as a trainee" | Left as is, as you said. |

## Gates at 9d692c3

typecheck and lint exit 0; vitest 57/57; build green with `dist/notices.txt` (169 KB); dist: 0 mock strings, 0 Google
Fonts, 0 mp4, 0 X-Tacit-User. Mock smoke on the shared config with `TACIT_E2E_PORT=5739`: **119/119** (log
`evidence/ui2/polish/e2e.txt`), including new tests: About's credits and the notices file served, the version's
case, one dialog height across tabs, and SOP lines at most 70 characters wide. One earlier full run had ui's
`primitives.spec` "a command is always whole on screen, also on a phone" fail at load 15.96 (commands measured as
overflowing); that spec passed 12/12 alone and the whole suite passed 119/119 on the next run; this commit does not
touch CommandBlock or the primitives gallery.

Evidence: `evidence/ui2/polish/` (Settings tabs light/dark, SOP at 70ch light/dark, e2e.txt).
