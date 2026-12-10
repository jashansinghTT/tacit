# Fine-tuning: what exists today, and what does not

**No framework fine-tunes a vision-language-action policy on Tenstorrent hardware yet.** It needs the model's backward
pass and an optimizer on the chips, and a checkpoint its bundle can serve. Hyunggi Chang, who ported the robotics
bundles, plans one for Q1 2027. Until then `tt robotics finetune` does three useful things: it says per model family
what a job would need, it takes the job in the shape a real run will take, and it refuses with the reason and what to
do meanwhile (exit 7), starting nothing and claiming no chip. Back to the [guide](GUIDE.md).

Reinforcement-learning policies do train on the chips today: [train.md](train.md).

## What a job would need

```console
$ tt robotics finetune --list
GR00T N1.x  not available here yet
  changh95/GR00T-N1.5-3B-p150, changh95/GR00T-N1.6-3B-p150, changh95/GR00T-N1.7-3B-p150
  Needs: About 3B parameters: a full fine-tune with AdamW keeps about 16 bytes per parameter (weights, gradients, two moments), about 48 GB before activations, so at least 2 Blackhole chips (32 GB each) with the model split across them; tuning only the action head and its projector, as GR00T's fine-tuning script does by default (the vision-language backbone frozen), needs far less. An estimate, not a measurement.
  Meanwhile: Fine-tune with NVIDIA's Isaac GR00T code on a GPU host; serving that checkpoint here needs the bundle rebuilt from it by its author.
X-VLA  not available here yet
  changh95/xvla-base-p150
  Needs: About 0.9B parameters: a full fine-tune with AdamW keeps about 16 bytes per parameter (weights, gradients, two moments), about 14 GB before activations, within one Blackhole chip's 32 GB. An estimate, not a measurement.
  Meanwhile: Fine-tune where X-VLA's training code runs (LeRobot, on a GPU host); serving that checkpoint here needs the bundle rebuilt from it by its author.
RLDX-1  not available here yet
  changh95/RLDX-1-PT-p150, changh95/RLDX-1-PT-IMG-p150
  Needs: Not estimated: its size is not recorded here.
  Meanwhile: Ask the bundle's author how it was trained.

Why not yet: No framework fine-tunes a vision-language-action policy on Tenstorrent hardware yet: it needs the model's backward pass and an optimizer on the chips, and a checkpoint its bundle can serve. Hyunggi Chang, who ported these bundles, plans one for Q1 2027.
```

The memory figures are estimates from the parameter count (weights, gradients and two AdamW moments at 4 bytes each),
before activations; they say how many 32 GB Blackhole chips a full fine-tune would have to split the model across.

## Asking for a job

```console
$ tt robotics finetune changh95/GR00T-N1.6-3B-p150 --dataset droid-v21
╭─ ✗ Fine-tuning GR00T N1.x is not available on Tenstorrent hardware yet ──────────────────────────────────────────────╮
│                                                                                                                      │
│  No framework fine-tunes a vision-language-action policy on Tenstorrent hardware yet: it needs the model's backward  │
│  pass and an optimizer on the chips, and a checkpoint its bundle can serve. Hyunggi Chang, who ported these          │
│  bundles, plans one for Q1 2027.                                                                                     │
│  What a job would need: About 3B parameters: a full fine-tune with AdamW keeps about 16 bytes per parameter          │
│  (weights, gradients, two moments), about 48 GB before activations, so at least 2 Blackhole chips (32 GB each) with  │
│  the model split across them; tuning only the action head and its projector, as GR00T's fine-tuning script does by   │
│  default (the vision-language backbone frozen), needs far less. An estimate, not a measurement.                      │
│  Nothing was started.                                                                                                │
│  → Meanwhile: Fine-tune with NVIDIA's Isaac GR00T code on a GPU host; serving that checkpoint here needs the bundle  │
│  rebuilt from it by its author.                                                                                      │
│  → Check the dataset fits the model: tt robotics dataset validate droid-v21 --model changh95/GR00T-N1.6-3B-p150      │
│                                                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
$ echo $?
7
```

With `--json`, stdout holds `{"ok": false, "error": {…}, "job": {…}, "family": {…}}`, and the job is the shape a run
will take once a backend exists, the same shape as a training job:

```json
{"kind": "finetune", "inputs": {"model": "changh95/GR00T-N1.6-3B-p150", "dataset": "droid-v21",
 "config": {"chips": "2,3", "steps": 2000}}, "target": "local", "outputs": {"checkpoint": null}}
```

`--job FILE` runs such a file (options on the command line override it); an unknown key is a usage error (exit 2) and
a target other than `local` is exit 7. When a backend exists, a run will claim its chips the way `train` does: only
free chips, never one another process holds.

## Meanwhile

1. Check your data against the policy now: [datasets.md](datasets.md). That work carries over unchanged.
2. Fine-tune with the model's own training code on a GPU host (NVIDIA's Isaac GR00T code for GR00T, LeRobot for
   X-VLA).
3. Serving that checkpoint on a Blackhole chip needs its bundle rebuilt from it by the bundle's author.

## Reference

### `tt robotics finetune`

Fine-tune a robot policy on your dataset: dataset in, checkpoint out, on free chips.

`tt robotics finetune [OPTIONS] [MODEL]`. MODEL is the policy's Hub id or a name from `tt robotics status`. Exit 7
today, with the reason.

| Option | What it does |
|---|---|
| `--dataset PATH`, `-d` | Your dataset: LeRobot or a ROS 2 bag (check it first with `dataset validate`). |
| `--chips LIST` | Chips to use, e.g. `2,3` (default: free chips). |
| `--steps N` | Optimizer steps. |
| `--job FILE` | Run a job file (`{"kind": "finetune", "inputs": {"model", "dataset", "config"}, "target": "local"}`); options override it. |
| `--list` | What can be fine-tuned here, what a job needs, and what to do meanwhile; then exit. |
| `--json` | Print the result as JSON on stdout. |
