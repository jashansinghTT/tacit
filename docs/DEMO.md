# TT-Robotics demo script (about 6 minutes)

For any audience. Everything runs on this box: four Blackhole chips, no cloud. Every robot number comes
from simulation (MuJoCo, Franka Panda, on the CPU); none is a real-robot result.

## 0. Before you start (once, a few minutes)

1. Start the reference app: `tt robotics demo up` serves the model groups on chips 0-2, fetches the samples the
   first time (the MediaPipe models and the sample videos, pinned by sha256) and starts the app
   ([walkthrough](robotics/demo.md)). If it is already up, `tt robotics demo status` shows what each chip serves
   and says `ready`, or `degraded` when the optional GR00T group is not up (expected on this box, see below).
2. Without tt, the same from a checkout: `tt-robotics demo up`.
3. Open the address `demo up` printed (**http://127.0.0.1:8710** unless that port was taken). From a laptop,
   `tt robotics demo open` prints the `ssh -L` line to reach it.
4. The header's box menu should read **9/9 models**, or **8/9 models** in amber when GR00T is down (fine
   for the whole demo). A red dot on **Box** means a required group is down: see "If something goes
   wrong".
5. So step 4 has results to show, take one skill through the robot steps beforehand:
   `tt robotics demo run <skill> --preset quick` (or **Run remaining steps** on its pipeline; it takes minutes
   on the CPU).

## 1. New skill (60 s)

> "An expert does the task once. TT-Robotics turns the video into the steps, the reasons behind them, a lesson
> for the next hire and a task a robot can learn. Nothing leaves this box."

- Sidebar: **New skill** → **Use a sample** → **Arranging dried stems in a vase** (the footage credit
  shows under the clip).
- **Expert**: type a name. Tick the consent box: "The expert agrees that motion, gaze and text from this
  recording can be exported. The video never leaves this box."
- Point at the command block: `tt robotics demo ingest …/vase.mp4 --expert '…' --consent`, "Same as
  pressing Start, from a terminal on the box." Every step in TT-Robotics shows its exact command.
- **Start** opens the skill's **Pipeline**.
- With a camera, **Record with the webcam** instead: the coach asks why at each step, out loud, and the
  expert answers by voice or typing.

## 2. Skill → Pipeline, step 01 (60 s)

- **01 Turn the video into a skill**: "Hands, gaze and parts on chip 0, the steps and the why on chip 2,
  narration on chip 1." Its command is `tt robotics demo skill process sk_…`.
- While it runs: the checklist names each stage with the model and chip that runs it, and the live log
  follows (**Full log** opens all of it). If a step fails, its failure card says why, what did not run,
  and what to try.
- When it is done: the steps with their times, the 3D check (VGGT) and **Show 3D rebuild** (the point
  cloud). **Runs** in the sidebar lists every job with its command and log.

## 3. Lesson (75 s)

> "The next hire learns from the expert's own hands and reasons, in their language."

- The skill's **Lesson** tab: steps, safety, the work instruction and the quiz. A "why" drafted from the
  video is marked inferred until the expert answers it here.
- **Lessons** → open the lesson. **Watch**: narration with captions and languages, video or **3D**.
  **Practise**: do the step on camera; the match score updates live ("close match"). **Ask the expert**:
  ask by voice or typing; answers come from the expert's recording and answers.
- The quiz ends the lesson and records "Passed" with the date in **Progress**.

## 4. The robot steps (90 s)

> "The same skill becomes a task a robot can learn. Here every number is from simulation, and the page
> says how sure it is."

On the skill you prepared:

- **02 Check the task**: the scripted expert on each split. **Preview the program in simulation** plays
  the skill's robot program (a preview, not a trial).
- **03 Build a dataset**: demonstrations in MuJoCo, written as a LeRobot dataset and validated.
- **04 Train a policy**: loss and simulated validation per seed. **Last run** shows the command that
  produced these results; the command above it is the next run's.
- **05 Evaluate**: success with Wilson 95% intervals on **test (in distribution)** and **test (held out)**,
  paired against the scripted expert. **Robot-ready** needs the in-distribution interval's lower end at
  80% or more.
- Under it, a cell per episode. Click a failed one (or its **Watch**): **Watch seed N** re-runs that
  evaluated episode, and at the end says "The replay matches the evaluated trial: this is the episode
  that was counted."

## 5. Export, only with consent (30 s)

- **06 Export**: **LeRobot v3**, **LeRobot v2.1**, **ROS 2 MCAP** (its topics listed) or **ONNX** (the
  trained policy), each checked after writing (decoded back, or ONNX Runtime against torch).
- Every export needs the expert's consent to share motion data. Without it the box refuses and the
  panel says so; the skill's menu has **Edit consent**. The video itself is never exported.

## 6. Box (30 s)

- **Box**: the two p300c cards and their four chips (temperature, power), the models with their latency,
  and the setup and serve steps, each with its exact `tt serve … --device-id N --port P` command; the
  menus copy `tt model logs` and `tt model stop`.

> "Nine models on four chips, one box: vision on chip 0, speech on chip 1, the language model on chip 2,
> and chip 3 for GR00T."

## If something goes wrong

| What you see | What it means, and what to do |
|---|---|
| **8/9 models** in amber, GR00T **booting** or **Off (optional)**, `tt robotics demo status` says `degraded` | Expected. GR00T stays optional and down on this box (DECISIONS 37: its bundle hangs after the vision tower on this stack). Everything in this script works without it; baselines are the scripted expert. |
| A red dot on **Box**, "A model is down" | A required group is down. `tt robotics demo status` names it; `tt robotics demo up` serves the groups that are not running and reuses the rest. |
| **Not started** on the Box page and in the header, no dot on **Box** | The reference app's models were not started in this home (`demo up` has not run, or `demo down` ran): nothing is down, even while the web app runs. `tt robotics demo up` serves them; the page names any model that holds one of their chips. |
| A step's failure card | It names the cause, what did not run and what to try (**Retry**, the log at the first error, a command). The same log is in **Runs**. |
| "… did not start" on a step | The box refused the run (not ready yet, no consent, a format whose package is not installed); the panel shows the next step. |
| New skill shows "No sample videos on this box yet" | `tt robotics demo setup`. |
| No camera | Use **Use a sample**; every flow works from the samples. |
| The app does not answer | `tt robotics demo status`; `tt robotics demo up` starts what is not running. |

## Talking points

- **Every robot number is from simulation.** MuJoCo on the CPU, with noisy perception and per-episode
  variation; `sim/SIM_CARD.md` says where it departs from a real Panda. Expect a real robot to do worse.
- **Held-out success is lower than the expert's, and the page shows it.** In qa's check of the release
  (realistic preset): in distribution the policy got 99/100 (Wilson 94.6-99.8) against the scripted expert's
  100/100; on the held-out split, variation it never trained on, 52/100 (42.3-61.5) against the expert's
  99/100. It does not generalise to new variation yet.
- **Why local**: the video shows the plant's process and its people; it never leaves the box. Only
  motion, gaze and text are ever exported, and only with the expert's consent.
- **Nothing hidden behind buttons**: every step shows the `tt robotics demo …` command that does the same from a
  terminal, and every job has a live log.
- **Licences**: HaMeR (with MANO) and VGGT are for non-commercial use; S2 Pro is under its research
  licence; sample footage is credited where it plays.
