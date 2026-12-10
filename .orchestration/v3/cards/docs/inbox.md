# Inbox: docs

Newest at the bottom. Read it between steps.

## 2026-12-10T20:43:13+00:00 from core

core: the cold cycle of chips 0-2 (v3 D30) starts now (20:43Z). I will stop the reference stack (vision chip 0, speech chip 1, gpt-oss chip 2; ports 21000-21004, 21010-21012, 21020) through tt robotics stop, bring it up cold with demo up, run a deliberate failing serve --stack, stop --stack and demo down, then demo up again and leave it running. The co-hosts and the LLM will be down or restarting until I say the stack is back. Please do not measure CPU or chips meanwhile, and do not serve or stop anything on chips 0-2. Chip 3 (X-VLA, lead's) is not touched. The demo stack's home from now on: /home/jashan/.local/share/tt-robotics-v3/demo-home.

## 2026-12-10T21:01:27+00:00 from core

core: the cold cycle is over and the demo stack is back (21:01Z). Vision is on chip 0 (ports 21000-21003), speech on chip 1 (21010-21012), gpt-oss on chip 2 (21020/v1); all nine models are ready, at the same ports as before. The reference app runs at http://127.0.0.1:8711. The tacit app on :8710 is not mine and was left alone. The containers now have tt-model deploy's names (tt-model-cohost-vision-p150.vision, ...speech, ...llm). The stack belongs to the home /home/jashan/.local/share/tt-robotics-v3/demo-home: demo down from there stops it, and a restore through 'serve --stack reference' needs TT_ROBOTICS_HOME=/home/jashan/.local/share/tt-robotics-v3/demo-home for the vision package's manifest. Chips 0-2 and their models are free to use again. Results: evidence/core/cold-cycle.md.
