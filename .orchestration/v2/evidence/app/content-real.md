# qa's Done-3 content findings on the real models, after the fixes

2026-11-30 20:15-20:27Z. Scratch app :18711 (TACIT_HOME=/tmp/tacit-app-content) calling the live stack read-only
(vision chip 0, speech chip 1, gpt-oss-20b chip 2), after the lead's all-clear. `tacit skill ingest <sample> --title …
--json` on the `tacit setup` samples (Pexels). Code: v2/app 9a01359 (= main c9f4985) for vase and jars run 1; jars
run 2 adds e146d34 (the checks backstop). Raw: `content-real/skill-<id>.json`, `sop-<id>.md`, `ingest-*.stderr`.

| Clip, title | Time | Steps | Distinct titles / whys | Checks | Names | 3D |
|---|---|---|---|---|---|---|
| vase, "Place flowers in a vase" (sk_a640b0b0) | 96 s | 1 | 100% / 100% | - (not a check) | stems, vase; program `pick stem` | verified 0.90 |
| jars, "Check candle jars" run 1 (sk_ec8b4008) | 219 s | 6 | 100% / 100% | **0** | candle jar, bottle; program `pick candle jar` | verified 0.95 |
| jars, "Check candle jars" run 2, e146d34 (sk_d63cfbcd) | 68 s | 6 | 100% / 100% | **6, with pass criteria, in the SOP** | same | verified 0.95 |

Before (qa, 18:45Z): vase 5 × "Insert First…Fifth Flower" with one why; jars "move and align cups", no checks; objects
"item"/"cup", program `pick part`.

## Against qa's three findings
1. **Repeated actions / copied why: fixed.** Vase is one step, "Insert stems into vase" (6.8-44.4 s): "Insert each of
   the five stems into the vase on your right." The writer did it itself (no "(5×)" backstop title). No two steps share a
   why in either skill. Weak spot: the instruction says how many but not what changes between stems, and a one-step
   lesson is thin (the clip only shows five inserts).
2. **The title steers the writer: fixed, with the backstop.** Titles are the user's ("Place flowers in a vase", "Check
   candle jars"); the jars summary is "Verify each candle jar is properly positioned and stable…". Run 1 had no checks
   (gpt-oss-20b ignored the prompt's ask), so e146d34 asks once more when a check goal has none; run 2: six checks, e.g.
   "Check the jar for cracks or chips before handling. Passes if no visible damage.", and the SOP's "Check your work" is
   those checks. Weak spots: the steps themselves stay handling steps ("Pick up the candle jar … and hold it up"), not
   "look for X"; some checks go beyond what the clip shows ("lid is secure").
3. **Object names: fixed.** "candle jar", "bottle", "stem", "vase" in steps, SOP and robot program; `object_names` keeps
   the mapping (`{"cup in front of you": "candle jar", …}`). Weak spot: its keys carry the position words the timeline
   uses, not the bare detector label.

## Still wrong (perception, not the writer's wording)
- Jars step 1 "Insert Jar into Jar": "Insert the candle jar in front of you into the same jar in front of you." The
  timeline had an insert of a cup into a cup; with both named "candle jar" the nonsense is plainer. A fix: treat an insert
  whose object and target have the same label as a set-down beside it (step segmentation, app's pipeline), or let the
  writer drop it. Not done; asking the lead.
- All whys are `inferred` (no expert answered), as expected; the UI shows them as Inferred.

qa's acceptance (distinct titles and whys ≥ 60%): 100% on all three.
