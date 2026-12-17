# Several models from one file: serve --stack, status --stack, stop --stack

A robot application rarely needs one model. A policy usually needs perception next to it (hands, gaze, objects,
depth), and sometimes a language model to plan. A **stack** serves several models, each on its own chip, from one
file, and stops exactly what it started. Back to the [guide](GUIDE.md).

## The file

A stack is a tt-model deployment file, unchanged: `tt-model deploy up|down|status` read the same file, and unknown
keys are refused. Two ship with TT-Robotics, inside the installed package; name them as `--stack reference` and
`--stack policy-perception`:

```yaml
# stacks/policy-perception.yaml: a robot policy with the perception models a robot app feeds it
deployment: policy-perception
instances:
  - {name: vision, model: tt-robotics/cohost-vision, profile: p150, chips: [0], port: 21000}
  - {name: policy, model: changh95/xvla-base-p150, profile: default, chips: [3], port: 21030}
```

```yaml
# stacks/reference.yaml: the reference app's models (tt robotics demo up serves this one)
deployment: reference
instances:
  - {name: vision, model: tt-robotics/cohost-vision, profile: p150, chips: [0], port: 21000}
  - {name: speech, model: jashansinghTT/cohost-speech-blackhole, profile: p150, chips: [1], port: 21010}
  - {name: llm, model: jashansinghTT/gpt-oss-20b-blackhole-fast, profile: p150, chips: [2], port: 21020}
```

Each instance has a name, a model (a bundle id from `tt robotics list`), the bundle's profile, its chips and its host
port. Name a stack by its path or, for the shipped ones, by its name (`reference`, `policy-perception`). To write
your own, copy one, change the instances, and give each model its own chip. `tt-robotics/cohost-vision` is the vision
co-host (HaMeR, Gaze-LLE, RF-DETR and VGGT-1B in one process on one chip); it is built on the box once with
`tt robotics demo vision build`, in the same TT-Robotics home that serves the stack ([demo.md](demo.md)). HaMeR's
hand model (MANO) and VGGT are licensed for non-commercial use only.

## Plan it first

`--dry-run` looks at every instance and says what a real run would start and what it would reuse, and starts
nothing:

```console
$ tt robotics serve --stack policy-perception --dry-run
 ○ vision     chip 0  already running (tt-model-cohost-vision-p150.vision), reused
 ○ policy     chip 3  already running (tt-model-xvla-base-p150-default), reused on port 20000, not 21030
Dry run, nothing started. tt robotics serve --stack policy-perception would start: nothing; reuse: vision, policy.
```

Here both instances already ran: the vision co-host from the reference stack, and X-VLA served on its own on port
20000. Chips, ports and profiles come from the file, so the one-model flags are refused with a stack:

```console
$ tt robotics serve --stack reference --port 1234
╭─ ✗ --port cannot be used with --stack ──────────────────────────────────╮
│                                                                         │
│  Chips, ports and profiles come from the stack file.                    │
│  Nothing was started.                                                   │
│  → See what it would do: tt robotics serve --stack reference --dry-run  │
│                                                                         │
╰─────────────────────────────────────────────────────────────────────────╯
```

## Serve it

```console
$ tt robotics serve --stack reference
 ◉ vision     chip 0  to start: tt-robotics/cohost-vision
 ◉ speech     chip 1  to start: jashansinghTT/cohost-speech-blackhole (unverified)
 ◉ llm        chip 2  to start: jashansinghTT/gpt-oss-20b-blackhole-fast
! Not verified by Tenstorrent: speech (jashansinghTT/cohost-speech-blackhole)
   Untested: Tenstorrent has not run it on hardware, so it may not work.
   Unreviewed: Tenstorrent has not checked its code for security issues.
Serve this unverified bundle? [y/N]: y
     NAME    MODEL                                                     PROFILE  CHIPS  ENDPOINT
     vision  ~/.tt-robotics/build/cohost-vision/tt_kernel_manifest.json  p150     0      http://127.0.0.1:21000
     speech  jashansinghTT/cohost-speech-blackhole                     p150     1      http://127.0.0.1:21010
     llm     jashansinghTT/gpt-oss-20b-blackhole-fast                  p150     2      http://127.0.0.1:21020
     ✓ host ready  docker 29.8.0 · tt devices · hugepages
     ✓ image tt-model/cohost-vision:636db399fab6
     ✓ container started
     …
   waiting for 3 instance(s) to be ready…
   ✓ waiting for 3 instance(s) to be ready  3m 55s
     ✓ reference: 3 of 3 instance(s) ready
NAME     MODEL                                     ROLE        CHIPS  HEALTH  ENDPOINT                   UPTIME  GROUP
hamer    HaMeR                                     perception  0      ready   http://127.0.0.1:21000     3m 57s  vision (reference)
gaze     Gaze-LLE                                  perception  0      ready   http://127.0.0.1:21001     3m 57s  vision (reference)
rfdetr   RF-DETR                                   perception  0      ready   http://127.0.0.1:21002     3m 57s  vision (reference)
vggt     VGGT-1B                                   perception  0      ready   http://127.0.0.1:21003     3m 57s  vision (reference)
whisper  Whisper large-v3                          perception  1      ready   http://127.0.0.1:21010     3m 57s  speech (reference)
s2pro    S2 Pro                                    -           1      ready   http://127.0.0.1:21011     3m 57s  speech (reference)
music3   MiniMax Music 3                           -           1      ready   http://127.0.0.1:21012     3m 57s  speech (reference)
llm      jashansinghTT/gpt-oss-20b-blackhole-fast  -           2      ready   http://127.0.0.1:21020/v1  3m 56s  (reference)
Stack reference: every instance answers (8 models; started: vision, speech, llm; reused: none)
   tt-model's output: ~/.tt-robotics/logs/stack-reference.log
→ Stop what this stack started: tt robotics stop --stack reference
```

That was a cold start of all three on a QuietBox 2 (3m 58s in all, the language model last). What happens:

1. Each instance is looked at first. One that already runs the same model on the same chips is **reused** (left as it
   is, even on another port, and said so). One whose chip something else holds is **refused** before anything starts,
   naming the holder. The rest are **to start**. A bundle to start that tt's catalog does not verify is marked
   `(unverified)`, and serve asks once for all of them, as `tt robotics serve` asks for one (`--yes` answers for you;
   without a terminal, or with `--json`, it refuses and names `--yes`). Answering no starts nothing.
2. One `tt-model deploy up` starts the instances to start, with what tt-model needs pulled first.
3. The command exits 0 only when every endpoint answers.

If an instance cannot come up, tt-model stops what this run started and one card names the instance. Here the
language model was given a flag its server does not know:

```console
$ tt robotics serve --stack fault.yaml
 ◉ vision     chip 0  to start: tt-robotics/cohost-vision
 ◉ llm        chip 2  to start: jashansinghTT/gpt-oss-20b-blackhole-fast
     …
   waiting for 2 instance(s) to be ready…
   stopping tt-model-cohost-vision-p150.vision…
   ✓ stopping tt-model-cohost-vision-p150.vision  clean shutdown  4.0s
   ✗ waiting for 2 instance(s) to be ready  llm did not come up  12.4s
     ✗ llm: the container exited before the server was ready
       log · api_server.py: error: unrecognized arguments: --tt-robotics-fault-injection
   fault: llm did not come up; stopped the deployment (pass --keep-going to keep the instances that did)
╭─ ✗ llm did not come up ─────────────────────────────────────────────────────────────────────────────────╮
│                                                                                                         │
│  fault: llm did not come up; stopped the deployment (pass --keep-going to keep the instances that did)  │
│  tt-model stopped what this run started; what ran before keeps running.                                 │
│  → Read tt-model's output: less ~/.tt-robotics/logs/stack-fault.log                                     │
│  → Try again: tt robotics serve --stack fault.yaml                                                      │
│  Log: ~/.tt-robotics/logs/stack-fault.log                                                               │
│                                                                                                         │
╰─────────────────────────────────────────────────────────────────────────────────────────────────────────╯
$ echo $?
1
```

With `--keep-going`, the instances that came up keep running and only the failed one is stopped (still exit 1). With
`--json`, stdout holds the result (`{"ok": false, "instance": "llm", "error": {…}}` on a failure).

## See it

```console
$ tt robotics status --stack policy-perception
NAME            MODEL                    ROLE        CHIPS  HEALTH  ENDPOINT                UPTIME   GROUP
xvla-base-p150  changh95/xvla-base-p150  policy      3      ready   http://127.0.0.1:20000  17m 41s  -
hamer           HaMeR                    perception  0      ready   http://127.0.0.1:21000  7m 25s   vision (reference)
gaze            Gaze-LLE                 perception  0      ready   http://127.0.0.1:21001  7m 25s   vision (reference)
rfdetr          RF-DETR                  perception  0      ready   http://127.0.0.1:21002  7m 25s   vision (reference)
vggt            VGGT-1B                  perception  0      ready   http://127.0.0.1:21003  7m 25s   vision (reference)
```

The rows are the stack's instances that run, whoever started them (here the reference stack and a single serve).
`status --stack FILE --json` adds each instance's `state` (`running`, `absent`, or `blocked` with the `container`
that holds its chip), `why`, and `started_by_stack`.

## Stop it

```console
$ tt robotics stop --stack reference
   stopping tt-model-cohost-vision-p150.vision…
   ✓ stopping tt-model-cohost-vision-p150.vision  clean shutdown  3.7s
     ✓ stopped 1 container(s)
   stopping tt-model-cohost-speech-blackhole-p150.speech…
   ✓ stopping tt-model-cohost-speech-blackhole-p150.speech  clean shutdown  2.4s
     ✓ stopped 1 container(s)
   stopping tt-model-gpt-oss-20b-blackhole-fast-p150.llm…
   ✓ stopping tt-model-gpt-oss-20b-blackhole-fast-p150.llm  clean shutdown
     ✓ stopped 1 container(s)
 ✓ vision     stopped
 ✓ speech     stopped
 ✓ llm        stopped
```

`stop --stack` runs `tt-model deploy down` on what this stack started (7 s here) and leaves everything else running:
X-VLA on chip 3, which the stack did not start, kept serving, and so does an instance the stack reused.

The options of `serve`, `status` and `stop` are in their reference sections: [first-steps.md](first-steps.md#tt-robotics-serve)
and [run.md](run.md#reference).
