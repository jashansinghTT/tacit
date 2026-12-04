# Tacit live demo: run sheet and script

About 12 minutes of demo, then Q&A. Checked against the live app on 2026-11-03 (monochrome UI).
**DO** = what you click. **SAY** = what you tell them. **Under the hood** = how it works, for the
people who want to know (say it, or keep it for questions).

---

## Part A. Before they arrive

### A1. Get all nine models up (do this at least 20 minutes before)

GR00T on chip 3 hung while loading after the box rebooted on Nov 2. Restart it:

```bash
~/tacit/.tools/ttm/bin/tt-model stop changh95/GR00T-N1.7-3B-p150   # stops only chip 3
~/tacit/deploy/stack.sh up                                         # starts whatever is not answering
watch -n 10 ~/tacit/deploy/stack.sh status                         # wait for every row to read "up"
```

A cold GR00T boot takes 4 to 10 minutes. If it is not up after 15 minutes, look at
`~/tacit/.tools/ttm/bin/tt-model logs changh95/GR00T-N1.7-3B-p150` and present without the GR00T
step (the fallback lines are in section 5).

### A2. Set up the screen (5 minutes before)

1. Chrome → **http://127.0.0.1:8710** (from a laptop: `ssh -L 8710:localhost:8710 <box>`).
2. Top bar pill must read **9/9 models · 4 chips**.
3. Persona switcher (top right) → **Maria Chen, Expert**.
4. **Studio → Webcam → Preview camera** once, and allow the camera and microphone, so the browser
   prompt does not appear in front of the audience.
5. Open a second tab on **/box**. Close everything else.
6. Have a small bench task ready for the live capture: two or three objects and a container
   (a pen into a cup, a phone onto a stand). Both hands, your face and the objects in view.

### A3. Rules during the demo

- Do not run tests, builds or other models on the box. Latency doubles under load (today, with the
  QA suite running, HaMeR went from about 15 ms to 49 ms).
- Ask the tutor the two pre-voiced questions (section 4). A new question's voice takes 15 s or more.
- If anything breaks, the **Show me** button (top bar) runs a guided tour of all six steps.

---

## Part B. The demo

### 0. Open (45 s) · Landing page

**DO:** Landing page, top of the screen.

**SAY:**
> "Factories are losing their best people. Of 3.8 million US manufacturing jobs to fill by 2033,
> 2.8 million open up because people retire. What they know is in their hands and their eyes, not
> in the manuals.
>
> At the same time, robot companies are spending billions on exactly this kind of data: real
> people doing real work. Figure alone is spending a billion dollars on data and compute.
>
> Tacit sits in the plant, watches an expert work once, and turns that one recording into two
> things: a lesson for the next hire, and a skill a robot can learn. And it pays the expert every
> time that skill is licensed.
>
> Everything you'll see runs on one Tenstorrent box: nine models on four Blackhole chips, no cloud."

**DO:** Scroll to **How it works** and click the five points (Watch, Check, Teach, Do, Earn). Scroll
to **The box** strip: point at **Video sent out: 0 B**.

> "That counter is live. The video never leaves the box. Only motion, gaze and text do."

---

### 1. Watch (2 min) · Studio, live

**DO:** **Capture a skill** (or **Studio**) → **Webcam** → type a name or leave it blank →
**Start capture**. Do your bench task slowly, one clear step at a time.

**SAY while you work:**
> "Every frame goes to the box ten times a second. Four models look at it.
> MediaPipe on the CPU finds my hands, body and face. HaMeR, on chip 0, puts each hand in 3D.
> Gaze-LLE, also chip 0, works out where I'm looking. RF-DETR, chip 0, finds the parts.
> Three models, one chip. That's co-hosting: several models in one process on one chip.
>
> Look at the latency panel on the right: that's per frame, live, measured on the chip."

**DO:** Point at the right-hand **Latency** panel (MediaPipe, HaMeR, Gaze-LLE, RF-DETR, fps, round trip).
Finish a step and pause.

> "When I finish a step, the coach asks me why, out loud. The question is written by gpt-oss-20b
> on chip 2 in about a second, and spoken by S2 Pro on chip 1."

**DO:** Answer the coach out loud in one sentence ("So the cup doesn't tip").

> "My answer goes to Whisper, also on chip 1, and lands on that step as the expert's reason.
> That 'why' is the part a manual never has."

**DO:** **Stop**. The pipeline stepper appears.

> "Now it becomes a skill. Decode, perceive, find the steps, write, verify, build the 3D twin,
> narrate. Each stage shows which model and which chip ran it. This takes a minute or two,
> so let's look at one Maria made earlier."

**Under the hood:**
- Frames are JPEG over a WebSocket (`/ws/capture`) at about 10 fps. A live frame comes back
  analysed in about 0.2 s (p50).
- An event detector marks grasps, releases, moves and gaze shifts; a step boundary triggers the coach.
- The browser uses voice-activity detection to cut your answer and sends the audio for transcription.
- Uploads and samples get the same analysis offline. There's no coach then, so the LLM drafts the
  "why" and marks it *inferred* until the expert confirms it.

---

### 2. The skill (1 min) · Skills → Arrange Stems in Vase

**DO:** **Skills** → **Arrange Stems in Vase**. Press play on the video. Toggle **Hands / Gaze / Parts / Body**.

**SAY:**
> "This is one 44-second recording. Tacit found five steps, wrote an instruction and a reason for
> each, safety notes, an SOP and a quiz, and a robot program. The overlays are what the models
> saw: the hands in 3D, the gaze ray, the parts with confidence.
>
> Notice 'Inferred from the video, waiting for Maria to confirm'. This was a sample video, so the
> model guessed the why. Maria can answer it herself under **Answer questions**. Nothing is
> passed off as the expert's words unless she said it."

**DO:** Scroll right column to **Models used**: model, where it ran, calls, p50.

---

### 3. Check (45 s) · Verify tab

**DO:** **Verify** tab.

**SAY:**
> "If you're going to sell this data to a robot company, they have to trust it's real, not
> AI-generated video. So every skill gets a 3D rebuild. VGGT on chip 0 reconstructs the scene from
> several frames. A real camera gives one rigid, consistent scene. A generated video drifts.
>
> This recording scores 0.90: verified. An AI-made clip scores about 0.2: suspect. It takes one
> to three seconds on the chip."

**Under the hood:** VGGT-1B gives camera poses, depth and world points per frame. The score
measures how consistent the static background stays across views. The output is a score in
[0, 1], a verdict, the per-view numbers and a point cloud you can orbit.

---

### 4. Teach (2 min) · Learn, as Sam

**DO:** Persona → **Sam Okafor, Trainee** → **Learn** → **Arrange Stems in Vase**.

**SAY:**
> "Now I'm Sam, a new hire in week one. Each step has the instruction, the expert's reason in her
> own words, and her tips from the floor. Every step plays with narration."

**DO:** Switch **Video → 3D** to show the twin (body, hands, gaze, parts, rebuilt scene). Orbit it.

> "This is a 3D twin of Maria doing the step. I can slow it down, loop it, look from any angle."

**DO:** **Practise** tab (Sam's camera turns on). Move your hand as in the step.

> "Practise: my camera, my hands tracked live, aligned against hers with dynamic time warping.
> I get a match score and one concrete hint at a time, like 'move your hand to your right'."

**DO:** **Ask the expert** → ask out loud: **"Why does the first step matter?"**
(or **"What should I check before I start?"**).

> "The tutor answers from Maria's own recording and explanations, not from the internet.
> Whisper hears me, gpt-oss-20b writes the answer, S2 Pro says it."

**DO:** **Lesson language → Español**.

> "Nine languages. The lesson is translated in about eight seconds and narrated again."

**DO (optional, 20 s):** **Guide my hand** tab.

> "This connects to the Reflex glove, a Hack the North project, so you feel the expert's grip.
> With no glove plugged in, the virtual glove plays the same finger motion."

**Under the hood:**
- Practice streams over `/ws/learn`; hints come from comparing joint positions per step.
- The tutor is grounded in the skill record plus the expert's answers (retrieval, not fine-tuning)
  and streams text, then sentence-by-sentence voice.
- Text shows in about 1 s. Voice is the slow part: S2 Pro runs at 2 to 4 times real time. The two
  questions above are pre-voiced, so they answer in about a second. A new question's voice
  follows 15 s or more later. Say so if someone asks a fresh question.
- Then the quiz and a certificate. Plant managers see progress under **Team**.

---

### 5. Do (2 min) · Robot Lab

**DO:** Persona → **Maria** (or Priya) → **Robot Lab** → **Arrange Stems in Vase**.

**SAY:**
> "The same recording becomes a robot program. Tacit wrote it from the capture: pick the stem,
> place it in the vase. This is a Franka Panda arm in a MuJoCo simulation."

**DO:** **Replay the human** → run.

> "First, the arm follows Maria's wrist path, tracked in 3D from the camera and scaled into the
> robot's reach. Her hands play alongside as a ghost."

**DO:** **Train** → run (about a minute; a live loss curve). Talk while it trains:

> "Copying one recording isn't enough for a robot, so we generate 200 randomised variations of the
> task in simulation and train a policy on them by behaviour cloning. That runs on the CPU."

**DO:** **Evaluate** → run (about 6 s, 20 trials fill the grid).

> "Twenty randomised scenes it has never seen. This program scores 19 or 20 out of 20."

**DO:** **GR00T** → run.

> "And here's NVIDIA's GR00T N1.7 robot foundation model, running on chip 3. It sees two rendered
> cameras and the instruction, and plans 40 steps at a time in about 70 milliseconds, around 60
> of that on the chip.
>
> To be straight with you: GR00T is the baseline. Out of the box it doesn't finish this task.
> The policy trained from the expert's skill is what does the job. The point is that the
> foundation model and the trained policy run side by side on the same box."

**If GR00T is down:** skip the run and say:
> "GR00T normally runs here on chip 3 at about 70 ms per decision. It's restarting today, so
> I'll show you the box instead."

**Under the hood:** the sim streams state to the browser over `/ws/robot` at 30 Hz. GR00T gets
16:9 frames (exterior and wrist) plus the arm state and returns 40-step action chunks. It is
1.22x faster than an RTX 5090 running NVIDIA's own eager PyTorch policy, per its model card.

---

### 6. Earn (1.5 min) · Skill Exchange

**DO:** As **Maria**: open the skill you captured in step 1 (now ready) → **List on Exchange**.
Walk the wizard: consent → prices → royalty split 70/30 → publish. (If it isn't ready yet, skip
listing and go straight to Atlas below.)

**SAY:**
> "Maria decides what is shared: motion, gaze and text. Raw video and her face never are. Those
> rows are locked. She earns 70% of every licence; the plant keeps 30%."

**DO:** Persona → **Atlas Robotics, Buyer** → **Exchange** → open **Arrange Stems in Vase** →
**License (robot deploy)** → demo checkout → **Download pack**.

> "Atlas is a robot maker. They see a motion-only preview, the verification certificate and the
> consent record. They license it, and get a pack with the motion tracks, the 3D twin, the SOP,
> the robot program, the simulated demonstrations as a dataset, the trained policy, and the
> certificates. No video. Checkout here is a demo; no payment is taken."

**DO:** Persona → **Maria** → **Earnings**.

> "And there's Maria's royalty, $349.30, booked the moment the licence was issued."

---

### 7. The box (45 s) · /box tab

**DO:** Switch to the **/box** tab.

**SAY:**
> "Everything you just saw ran here. Chip 0: four vision models in one process. Chip 1: three
> speech models. Chip 2: gpt-oss-20b. Chip 3: GR00T. Live health, median latency, calls and device
> memory for each, refreshed every three seconds.
>
> Each model is a tt-model package, pulled from Hugging Face with one command, pinned, and
> running offline once it's on the box. This was our dogfooding project: we built a real product
> on our own stack to find where it breaks."

---

### 8. Close (30 s)

> "One recording: a lesson for the next hire, a verified dataset for a robot maker, a policy for a
> robot, and a royalty for the person who knew how. All on one box in the plant.
> Happy to go deeper on any part."

---

## Part C. How it works (for Q&A, or a technical audience)

### The box

| Chip | What runs | How | Ports |
|---|---|---|---|
| 0 | HaMeR (3D hands), Gaze-LLE (gaze), RF-DETR (parts), VGGT-1B (3D rebuild) | one co-hosted process | 21000-21003 (status 21004) |
| 1 | Whisper large-v3 (speech to text), S2 Pro (text to speech), MiniMax Music 3 (lesson music) | one co-hosted process | 21010-21012 (status 21013) |
| 2 | gpt-oss-20b, `p150` profile: coach, writer, tutor, translation | OpenAI-compatible API | 21020 |
| 3 | GR00T N1.7 3B (DROID layout) | HTTP server | 21030 |
| CPU | FastAPI backend (also serves the web app), MediaPipe, event detection, DTW alignment, MuJoCo sim, policy training | | 8710 |

The four chips are two P300c cards (chips 0-1 on one, 2-3 on the other).

### The data path

1. **Browser** (React, Vite, three.js) talks to the **backend** on :8710 over HTTP, WebSockets
   (capture at 10 fps, practice, robot state at 30 Hz) and server-sent events (tutor stream).
2. The **backend** calls each model over localhost HTTP. Every client has a timeout, one retry,
   timing and a health check. If a result ever comes from a fallback (CPU or cache), the UI
   shows a badge. No silent fallbacks.
3. **Processing pipeline**: decode → perceive → events → steps → write → verify → twin →
   narrate → ready. Each stage records its model, chip and time.
4. **Storage**: SQLite plus files under `~/tacit/data`, all on the box.

### Choices that made it fast enough

- **Co-hosting**: four vision models share chip 0, and three speech models share chip 1, so nine
  models fit on four chips and the robot never waits behind the LLM. This is tt-model's
  `kind: cohost` (branch `feat/cohost-kind`, not merged to main).
- **Greedy decoding** on gpt-oss-20b: about 85 tokens/s on the fused path, against 15-19 with
  sampling, so every call is greedy.
- **Speech gate**: one TTS at a time with priority. Interactive speech goes before batch
  narration, and narration pauses while someone talks.
- **TTS cache**: answers spoken once replay in about a second.
- **Live vision**: pipelining took live capture from 5.8 to 10 fps with identical outputs.

### How it is packaged and run

- Every model is a tt-model **v5.1 container package** on Hugging Face (`changh95/*-p150` for
  vision and GR00T, `jashansinghTT/cohost-speech-blackhole`, `jashansinghTT/gpt-oss-20b-blackhole-fast`).
  `tt-model serve <id> --device-id N --detach` pins each to its chip.
- `deploy/stack.sh up|down|status` brings the stack up. There's no multi-model "stack" command
  in tt-model yet; this script loops over the packages.
- systemd user units keep it running: `tacit-backend`, `tacit-models`, and a watchdog timer every
  5 minutes that restarts anything that is down and rewrites `STATUS.md`.
- **Lesson from today:** the watchdog only restarts a model whose container is gone. A model that
  hangs while booting still holds its chip, so it reads as "booting" forever. GR00T sat like that
  for 26 hours after the Nov 2 reboot.

### Measured on this box (quiet, warm)

| What | Number |
|---|---|
| HaMeR / Gaze-LLE / RF-DETR per frame | about 15 / 10 / 13 ms |
| Live capture | 10 fps; a frame comes back analysed in 0.12-0.2 s (p50) |
| VGGT verification | 1-3 s; real clips 0.90 and 0.97, AI-made clip 0.23 |
| Sample (44 s clip) to ready skill | about 80 s (perceive 32 s, write 17 s, verify 3 s, narrate 25 s); a live capture 1-3 min |
| gpt-oss-20b | about 85 tokens/s (greedy); a coach question in about 1 s |
| Translation | about 8 s the first time, cached after |
| Tutor | text in about 1 s; a new answer's voice 16-19 s later; a spoken question takes about 6 s to transcribe |
| Train / evaluate | 200 demos, 30 epochs in 45-55 s; 20 trials in 4-6 s, 100% on the vase program |
| GR00T N1.7 | about 70 ms per decision, about 60 ms on the chip |
| Skill pack | about 24 MB, 208 files, no video |

### How it was built

A team of headless Claude Code sessions, one per feature card (vision, sim, web, learn, exchange,
robot, QA), each in its own git worktree, with a lead session merging them. QA ran the seven
end-to-end flows against the real hardware, through the API and in a real browser, and needed
three green rounds in a row before release.

---

## Part D. Honest limits (say them before someone else does)

- **The robot is simulated.** Moving a person's hand motion onto a robot is still research; this
  shows the path from skill to policy, not a deployment.
- **GR00T is a baseline** and doesn't finish this task zero-shot. The trained policy does.
- **Voice is slow**: S2 Pro runs at 2-4 times real time; new answers' voice lags the text.
- **Licences**: HaMeR's hand model (MANO) and VGGT are non-commercial; S2 Pro is under the Fish
  Audio Research License; MiniMax Music 3 requires the credit "MiniMax-Music3". A paid product
  needs commercial alternatives.
- **GPU comparisons** are against eager PyTorch, not TensorRT.
- **Demo data**: sample videos are Pexels/Pixabay stock footage (credited on screen); personas are
  fictional; checkout takes no payment.
- Sim views render in software (no GPU on the box).

---

## Part E. Likely questions

| Question | Answer |
|---|---|
| Why not just use the cloud? | The video shows a plant's process and its people; hand geometry and voiceprints are biometric data (e.g. Illinois' BIPA). Many plant networks are offline by design, and a robot can't wait on the internet. |
| Isn't local hosting easy to copy? | Running locally gets us in the door; it isn't the moat. The moat is consented supply from inside plants, royalties that make experts say yes, verification that makes data licensable, and a library that grows with each plant. |
| Why Tenstorrent? | Nine models on four chips in one box. Each group has its chip to itself, so nothing queues behind the LLM. Every model is an open, pinned package that runs offline. |
| How do you know the expert's "why" is real? | Live captures record the expert's spoken answer (Whisper transcript). Anything the model guessed is labelled "inferred" until the expert confirms it. |
| Can I break the verification? | It catches generated video that drifts in 3D. It isn't a full forensic system; a staged real recording would pass, which is why consent and the plant's identity are part of the record. |
| What does a buyer actually get? | `skill.json`, motion tracks, a LeRobot-style episode dataset from the sim demos, the trained policy, the SOP, verification and consent certificates, licence terms. No video, no faces. |
| What's the market? | Framed as manufacturing / edge computer vision; AI video analytics is an $8.6B TAM. |

## Part F. If something goes wrong

| Symptom | Do this |
|---|---|
| Pill shows fewer than 9/9 | `~/tacit/deploy/stack.sh status`, then `stack.sh up`. A model stuck in "booting" for over 15 min needs `tt-model stop <id>` first (A1). |
| Coach or tutor is slow to speak | The text appears first. Keep talking; the voice follows. |
| Webcam fails | **Studio → Use a sample → Arranging dried stems in a vase**. Every flow works from samples. |
| Your new skill isn't ready by step 6 | License one of the two listed skills instead. |
| Backend down | `systemctl --user restart tacit-backend` (5 s). |
| Lost mid-demo | **Show me** in the top bar walks all six steps. |
