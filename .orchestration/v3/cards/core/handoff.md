# Handoff: core, slice 8 (qa F6, and train's restore of the image that ran)

Branch `v3/core` at **d499c51** = main 1e6f6e3 (slice 7 merged as ccf9e4a; train slice 2) +

| commit | what |
|---|---|
| `8a8fd31` | every command's help has its paragraphs joined, so `--help` at 80 columns no longer breaks mid-sentence (Typer 0.29.3 keeps a docstring's hard line breaks after the first paragraph); a list or an indented example is kept as written; all 54 commands render |
| `f09f3a4` | the old-state-directory notice (`~/.tacit`) is said at most once a day (a mark in ~/.cache/tt-robotics, not in the old home), names the command as typed (`tt robotics:` under tt) and says how to silence it |
| `c0d91c4` | train 22:30Z: `stacks.up/preview(..., images={instance: image})` serve the co-host only from a build of the image that ran (else a StackError naming it); every build served or built is noted by image in ~/.cache/tt-robotics/cohost-vision.json and searched, so the demo home's build is found from any home |
| `d499c51` | the note names the home that built a co-host (from the manifest's path), not the caller's |
| `f867498` | `demo status` has an "about" line (the reference app, not a product), says "optional not served: gr00t" instead of "degraded: an optional group is not ready", and shows a blocked optional group in yellow; `--json` keeps `degraded` |

## How to check it

```bash
cd ~/tacit-wt/v3-core
.venv/bin/python -m pytest backend/tests -q     # 559 passed, 1 skipped (c0d91c4)
.venv/bin/python -m pytest tests/contract -q    # 96 passed
COLUMNS=80 .venv/bin/tt-robotics serve --help   # paragraphs wrap at the width, not at the docstring's breaks
TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home .venv/bin/tt-robotics demo status
```

Evidence: `f6-human.txt` (before on the team's tt 97113de, after on f867498; `demo status` on the demo home),
`suites-f867498.txt`, `vision-build-note.txt` (the running build noted at 22:35Z). Also from this round: `finding-gptoss-healthcheck.md` (your 22:14Z note).

## What is left on core's card (DEVSTACK-674/676/677/679, 706 code)

- 674.1-674.6, 675.1-675.UI, 676.1-676.UI, 677.1-677.UI, 679.1-679.3, 679.5, 679.6: PASS.
- 679.4 (a new person starts and stops it from the docs alone): qa's to run on docs' pages; I fix what it finds in
  core's commands.
- 706.2 (a tagged release `demo up` can fetch): the local tag and the forwarder install are cli's and yours; the push
  needs the user. 706.3 (README and `demo up` say HaMeR/MANO and VGGT are non-commercial): `demo up`/`demo status`
  say it (679.5); the README is docs'. 706.4 PASS. 706.1 needs the user.
- Not mine but open, written up: tt-cli's tt-smi probe without a timeout (`tickets/tt-cli-smi-timeout.md`), a co-host
  wedging under concurrent bursts (`vision-cohost-hang.md`), gpt-oss's docker healthcheck on :8000
  (`finding-gptoss-healthcheck.md`).
- The latest-vision-build note (`cc01326`) is written by the demo home's next `demo vision build` or `demo up`.

## Re-open (lead 23:14Z): qa F16, `v3/core` 5ec6f45 (on main e60a79d)

A sample saved by hand now names its full path in the home and the setup command as typed: `skipped (optional):
Pixabay answers scripts with a browser check: download it in a browser; save it as <home>/data/samples/raw/
pixabay_371474.mp4, then run tt robotics demo setup again` (`tt-robotics demo setup` outside tt). The setup failure
cards name the same command. The lock keeps only the reason. A test parses the printed command under both names.
Full suites: backend 591 passed / 1 skipped, contract 96. Human check: `evidence/core/f16-human.txt`.
