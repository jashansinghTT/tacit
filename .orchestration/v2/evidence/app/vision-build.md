# tacit vision build on the box (pinned members)

v2/app worktree, 2026-11-30T17:33:35Z. TACIT_TT_MODEL=/home/jashan/.local/share/tacit-v2/tt-model-4986b0f/bin/tt-model (from env.sh). Scratch TACIT_HOME=~/.cache/tacit-v2-app/vision-home. No chip or container touched (docker build only).

## First run
```
$ tacit vision build --json
 ✓ tt-model with the co-host runtime  
/home/jashan/.local/share/tacit-v2/tt-model-4986b0f/bin/tt-model
 ✓ changh95/vggt-1b-p150@5904b641  image present
 ✓ changh95/hamer-p150@843986ed  image present
 ✓ changh95/gaze-lle-p150@d833eaf3  image present
 ✓ changh95/rf-detr-p150@4d1ac7a8  image present
 ✓ co-host image and manifest  tt-model/cohost-vision:003ea810f61d  1.7s
Vision group built: tt-model/cohost-vision:003ea810f61d
   manifest 
/home/jashan/.cache/tacit-v2-app/vision-home/build/cohost-vision/tt_kernel_manif
est.json
{"ok": true, "built": true, "image": "tt-model/cohost-vision:003ea810f61d", "manifest": "/home/jashan/.cache/tacit-v2-app/vision-home/build/cohost-vision/tt_kernel_manifest.json"}
[('changh95/vggt-1b-p150@5904b641', 'tt-model/vggt-1b-p150:2c77d478b134', 'present'), ('changh95/hamer-p150@843986ed', 'tt-model/hamer-p150:3076831557f0', 'present'), ('changh95/gaze-lle-p150@d833eaf3', 'tt-model/gaze-lle-p150:94a42abd6b1a', 'present'), ('changh95/rf-detr-p150@4d1ac7a8', 'tt-model/rf-detr-p150:02df248674e8', 'present')]
```

## Second run (same inputs)
```
$ tacit vision build --json
 ✓ tt-model with the co-host runtime  ~/.local/share/tacit-v2/tt-model-4986b0f/bin/tt-model
 ○ vision group already built: tt-model/cohost-vision:003ea810f61d
{"ok": true, "built": false, "image": "tt-model/cohost-vision:003ea810f61d"}
```

The image is the one the cli card built and serves (tt-model/cohost-vision:003ea810f61d, digest sha256:003ea810f61d…): same pinned members, same context, docker cache. The rendered manifest equals ~/tacit/build/cohost-vision/tt_kernel_manifest.json except container.built.created_at and source_rev.
