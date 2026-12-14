# Status: ui

State: done
Updated: 2026-12-14 20:10 UTC

## Works

- 20:09 UTC: U6 merged (lead: exactly `6f928a1` as `cb005eb7`, after typecheck, lint, vitest 108, build, mock smoke
  172/172 and a real-browser pass light and dark). U6: PASS. handoff.md "Round 2" has what a person gets, the
  evidence (`evidence/ui/r2/`) and the follow-ups.
- Round 1 done (v2.1.0b1): every `*.UI` row PASS.

## Next

Nothing on this card. Follow-ups (in STATUS, lead): Models' load shift (predates round 2) and the Serve dialog's shift
on a bundle's first preflight when clicked within about a second.

## Blockers

None.

## For the lead

- Nothing open. One note for qa: `web/e2e/v2/new-skill.qa.ts:26` expects `tt robotics demo skill ingest` from the
  preview, which writes `tt robotics demo ingest` since D45.

## Needs the user

Nothing.
