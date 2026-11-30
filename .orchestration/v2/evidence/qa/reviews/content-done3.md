# Done 3 content review: real samples on the real models (QA, 2026-11-30 18:45Z)

How: `tt tacit skill ingest <sample> --title … --json` (tt forwarding to main @2f14349's tacit via
`TT_TOOL_BIN_TACIT`), app on :18714 calling the live models read-only. Samples from `tacit setup`
(Pexels): vase (person placing flowers in a vase, 44.5 s), jars (woman checking candle jars, 38 s).
Raw output: `evidence/qa/content/` (`ingest-*.json`, `skill-*.json`, stderr transcripts).

| Clip, title | Time | Steps | Verification | Verdict |
|---|---|---|---|---|
| mock sort.mp4, "QA v2 ingest" | ~2 min | 6 × "Move left/right hand", one why for all | verified 0.92 | unusable (weak clip: only a "clock" detected) |
| vase, "QA v2 sample vase" | 74 s | 5 × "Insert First…Fifth Item", one why for all | verified 0.90 | weak |
| vase, "QA Place flowers in a vase" | 63 s | 5 × "Insert First…Fifth Flower", one why for all | verified 0.90 | weak: repeated why |
| jars, "QA v2 sample jars" | 78 s | 6 varied cup/bottle steps | verified 0.95 | wrong task: "arrange cups around a bottle" |
| jars, "QA Check candle jars" | 149 s | same 6 cup steps | verified 0.95 | wrong task: the check is lost |

What works: every stage on the chips (HaMeR, Gaze-LLE, RF-DETR, VGGT on 0; S2 Pro on 1; gpt-oss on 2),
one to two and a half minutes per clip, sensible time ranges, a 3D verdict, plausible safety notes,
narration Whisper reads back word for word.

Findings for `app` (content, not shape):

1. **Repeated actions become N identical steps with one copied why.** Vase: "Insert First Flower" …
   "Insert Fifth Flower", each "Ensures the flower is placed inside the vase." A trainee learns nothing
   from steps 2-5. Merge consecutive same actions into one step with a count ("Insert each flower, 5×"),
   or have the writer say what differs; never copy one why onto several steps.
2. **The title does not steer the writer.** "Check candle jars" came out as "Learn to move and align
   cups safely"; the inspection, the clip's purpose, appears nowhere, and the SOP has no check criteria.
   Give the writer the title as the task goal and ask for the checks when the title says check/inspect.
3. **Object names stay at the detector's vocabulary.** Flowers are "item"/"part", candle jars are
   "cup"; the robot program says `pick part`. Let the writer name objects from the title and context
   (jar, flower) for steps, SOP and program, keeping the detector label in the data.

Done 3's acceptance check now also requires distinct step titles and distinct whys (≥60%), so the
vase and sort outputs fail it on purpose. All whys are "inferred" (no expert answered), which is
expected without an expert; the UI must show them as Inferred (brief §9 Lesson tab).

## Re-review with app's new writer (main 9f9532e/6930f5c, 20:15-20:30Z)

Same clips, real titles and an expert, through `tt tacit skill ingest … --title … --expert "Dana Ruiz" --consent`
(raw: `content/*-v2writer.*`). The acceptance run also ingested the candle jars by the sample's own title
(`runs/20261130T202353Z-api/`): every Done 3 check passed, including expert and consent kept, distinct steps and
whys, steps covering the clip, an inspection SOP with checks, and narration Whisper reads back.

| Clip, title | Time | Steps | Verdict |
|---|---|---|---|
| vase, "Place flowers in a vase" | 166 s | 1: "Insert each stem into vase" (6.8-44.4 s), SOP "Gather all five flower stems… Check your work: all five stems fully inserted" | **usable**: finding 1 (repeats) and 3 (names: stem, vase; program `pick stem → place vase`) fixed |
| jars, "Check candle jars" | 301 s | 6 jar steps; summary "Verify each candle jar is properly positioned and stable…"; SOP ends "Check your work: seated firmly, not tilted, aligned, nothing loose" | **better**: finding 2 (the title steers) and 3 (jar, candle jar) fixed; still motion-led: "Insert Jar into Jar", "Place Jar on Jar" read as stacking because the detector sees cups and bottles |

Remaining for `app` (small): when perception is unsure, the writer should prefer a neutral verb ("Handle the jar",
"Check the jar") over a physically odd one ("insert jar into jar"); the robot program for the jars reads
`pick candle jar → place candle jar`, which a robot cannot act on.

## On main 548828f (robot M2, app's writer with a second ask for checks), 21:22-21:28Z

`content/*-main548.*`. Every Done 3 acceptance check passes (`runs/20261130T212020Z-api/`).

| Clip, title | Time | Result |
|---|---|---|
| vase, "Place flowers in a vase" | 76 s | 1 step "Insert stems into vase"; checks "all five stems fully inserted"; program `pick stem → place vase` |
| jars, "Check candle jars" | 203 s | step 1 is now "Insert item into jar" (no longer "Insert Jar into Jar"); whys point at the check ("Lift the jar to inspect its contents and orientation"); "Check your work" lists jar integrity (no cracks), item fully inserted, jar upright and stable. Still: "Place jar on bottle" / "Place jar on jar" read as stacking, and the program is `pick candle jar → place candle jar` |

Verdict: usable for a lesson on both clips; the jars steps still follow what the detector saw (cups on bottles)
more than what the worker did. QA files no new finding beyond the two notes already with `app`.
