# Optional groups, board-based serve steps and preview on the real box

2026-11-30T18:18:18Z, v2/app at d6eec80, scratch TACIT_HOME, app on :18711. Reuse only; nothing served or stopped.

```
$ tacit status
 tacit      2.0.0b1 (d6eec80)
 home       ~/.cache/tacit-v2-app/up-home
 app        not running
 recipe     default · 8 of 9 models answering · degraded: an optional group is not ready
 chip 0     vision   HaMeR, Gaze-LLE, RF-DETR, VGGT-1B          ready  (not started by tacit)
 chip 1     speech   Whisper large-v3, S2 Pro, MiniMax Music 3  ready  (not started by tacit)
 chip 2     llm      gpt-oss-20b                                ready  (not started by tacit)
 chip 3     gr00t    GR00T N1.7                                 booting  (optional)  (not started by tacit)
 licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence

$ tacit up --port 18711   # default recipe: gr00t is optional
 ✓ recipe default · 4 groups  vision ready, speech ready, llm ready, gr00t booting
 ○ vision  chip 0  already running, reused
 ○ speech  chip 1  already running, reused
 ○ llm     chip 2  already running, reused
 ○ gr00t   chip 3  already running, reused  (still booting)
 ○ gr00t   chip 3  booting (optional; the app does not wait for it)
 ✓ hand_landmarker  present
 ✓ pose_landmarker_full  present
 ✓ smp_vase  downloaded 28.1 MB, cut 44.5 s  6.6s
 ✓ smp_jars  downloaded 110.3 MB, cut 38.0 s  10.7s
 ○ smp_fake  skipped (optional): Pixabay answers scripts with a browser check: download it in a browser and save it as data/samples/raw/pixabay_371474.mp4, then run tacit setup again
 ✓ app  http://127.0.0.1:18711  1.3s
Tacit is running: http://127.0.0.1:18711
(exit 0)

$ tacit status --json  (ready, degraded, groups)
{"ready": true, "degraded": true, "groups": [["vision", "ready", false], ["speech", "ready", false], ["llm", "ready", false], ["gr00t", "booting", true]]}

$ curl /api/pipeline  (serve steps)
  setup  done | MediaPipe models present · 2 of 3 sample videos (1 optional skipped)
  serve vision done | 4 of 4 answering
  serve speech done | 3 of 3 answering
  serve llm done | 1 of 1 answering
  serve gr00t running | Booting · 0 of 1 answering · optional

$ curl -X POST /api/pipeline/preview {skill_id: sk_1d78eb83, key: dataset, params: {preset: quick, episodes: 200}}
{"command":"tt tacit dataset build sk_1d78eb83 --preset quick --episodes 200","argv":["tt","tacit","dataset","build","sk_1d78eb83","--preset","quick","--episodes","200"],"unrendered":[],"missing":[]}

$ tacit down
 ✓ app  stopped
 ○ gr00t   left running (it was running before tacit up)
 ○ llm     left running (it was running before tacit up)
 ○ speech  left running (it was running before tacit up)
 ○ vision  left running (it was running before tacit up)
```
Same containers before and after.
