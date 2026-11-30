# tacit setup on the box

2026-11-30T18:11:08Z, v2/app at 3a84d1c, fresh scratch TACIT_HOME=~/.cache/tacit-v2-app/setup-home.

## First run: 29 s, exit 0
```
$ tacit setup
 ✓ hand_landmarker  downloaded 7.8 MB
 ✓ pose_landmarker_full  downloaded 9.4 MB
 ✓ smp_vase  downloaded 28.1 MB, cut 44.5 s  11.7s
 ✓ smp_jars  downloaded 110.3 MB, cut 38.0 s  16.9s
 ○ smp_fake  skipped (optional): Pixabay answers scripts with a browser check: download it in a browser and save it as data/samples/raw/pixabay_371474.mp4, then run tacit setup again
Credits
   hand_landmarker: MediaPipe Hand Landmarker, Google · Apache-2.0 · https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
   pose_landmarker_full: MediaPipe Pose Landmarker (full), Google · Apache-2.0 · https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task
   smp_vase: Anastasia Shuraeva (https://www.pexels.com/@anastasia-shuraeva/) · Pexels License (https://www.pexels.com/license/) · https://www.pexels.com/video/person-placing-flowers-on-a-vase-6608029/
   smp_jars: Anna Shvets (https://www.pexels.com/@shvetsa/) · Pexels License (https://www.pexels.com/license/) · https://www.pexels.com/video/a-woman-checking-things-on-the-table-5893752/
```

## Second run: nothing fetched
```
 ✓ hand_landmarker  present
 ✓ pose_landmarker_full  present
 ✓ smp_vase  present
 ✓ smp_jars  present
 ○ smp_fake  skipped (optional): Pixabay answers scripts with a browser check: download it in a browser and save it as data/samples/raw/pixabay_371474.mp4, then run tacit setup again
```

## The cut clips
```
vase.mp4: stream|width=1280|height=720 format|duration=44.500000 
jars.mp4: stream|width=1280|height=720 format|duration=38.004633 
samples.json: ['smp_vase', 'smp_jars']
setup step: {'done': True, 'summary': 'MediaPipe models present · 2 of 3 sample videos (1 optional skipped)'}
```

Raw sources recorded in assets.lock.json (downloaded into their own directories first, then hashed): pexels_6608029.mp4 28,051,212 B sha256 17df06f6…, 2732x1440 24 fps 48.96 s; pexels_5893752.mp4 110,309,859 B sha256 d26c3608…, 3840x2160 29.97 fps 45.95 s. The vase cut (0-44.5 s, centre 2560x1440 at x=86, 1280x720) matches v1's sample and its tracks (445 frames, 0.0-44.4 s at 10 fps). The jars trim was never recorded; 0-38.0 s is assumed.

## Tests
```
backend/tests/test_setup.py 8 passed: fetch+check+cut+samples.json, second run fetches nothing, Range resume (bytes=120000-), wrong sha256 refused and deleted, optional saved by hand used, non-strict samples warn but models fail, the verb (credits, --json), the real lock pins every fetched asset, setup step after setup.
backend 121 passed; tests/contract 31 passed (incl. up runs setup only when not done).
```
