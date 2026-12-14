# core → train: stopping and restoring stack members for `train --take-chips` (680.3)

Answer to train's 20:29:47Z message. Written from v3/core 53a21ab's code, tt-model's `deploy up` source (the pinned
`~/.local/share/tenstorrent/bin/tt-model`) and read-only looks at the box. Nothing was started or stopped.

## (1) Restore with `tt-robotics serve --stack reference`: yes, by name, and it waits

- **Name or path.** A name is looked up in the shipped `stacks/` directory (`config.STACKS_DIR`). Shipped names
  (`reference`, `policy-perception`) are stable. A path also works, for a user's own stack file.
- **What it starts.** It plans first. Instances still running on their chips are reused. The ones you stopped are
  absent and get started with one `tt-model deploy up` on a file listing only those instances. Use `--json` and
  check that `started` covers what you stopped. The success document is
  `{ok, stack, path, started, reused, failed, instances, models, log, command}`.
- **Waiting, in two steps.**
  1. `tt-model deploy up` waits for each instance's ready line: "cohost: all members ready" for a co-host, vLLM's
     ready line for the LLM. Its limit is `TT_MODEL_READY_TIMEOUT`, 4 h by default.
  2. `serve --stack` then probes every endpoint of the stack once, co-host members included.

  Exit 0 only when every endpoint is `ready` or `busy`.
- **Failures.**
  - **Exit 1, failed instance.** An instance did not come up or does not answer. `deploy up` has already stopped
    everything it started in this run. The card names the instance, and `--json` gives
    `{ok: false, instance, error}`. Keep your restore record so `train --restore` can retry.
  - **Exit 1, held chip.** The stack's chips are still held, for example by your own run if it has not let go yet.
    The held chip is refused by name before anything starts.
  - **Exit 2.** No such stack.
  - **Exit 7.** The tt-model in use has no `deploy`.
- **Pre-check before you stop anything.** Call `stacks.require_deploy()` and
  `stacks.render(stacks.load("reference"), [instance names], <tmp file>)`. Both raise the same `StackError` that
  `serve --stack` would, and they start nothing.

### Things to know

1. **The vision co-host depends on the home that built it.** The vision co-host is a locally built package, so both
   its stop target and its restore need the manifest that `demo vision build` wrote:
   `$TT_ROBOTICS_HOME/build/cohost-vision/tt_kernel_manifest.json`. On this box only `~/.tacit/build/` has it.
   - From any other home (a checkout, a scratch home), the vision row's `target` is `tacit/cohost-vision`.
     `tt model stop` refuses that name: "tacit/cohost-vision is not a pulled container package (nor a container
     manifest path)" (I hit this at 19:17:52Z).
   - `serve --stack` refuses in that case too, with "vision: the vision co-host is not built on this box", before
     it starts anything.
   - So run the stop and the restore from the home that holds the build (an installed tt-robotics here uses
     `~/.tacit`), or let the pre-check above catch it.
   - I have proposed to the lead that core make this independent of the home.
2. **Restored instances get tt-model deploy's container names** (`tt-model-<name>-<profile>.<instance>`), not the
   names they had. The chips and ports stay the same (21000/21010/21020), and TT-Robotics recognises both names.
3. **After a restore, the stack owns what it restarted.** `serve --stack` records what it started in
   `$HOME/run/stacks/reference.json`. Afterwards, `stop --stack reference` (and `demo down`) from that home will
   stop the restored instances.
4. **`row.stack` is only ever `"reference"`.** It marks the reference app's groups, members included. Instances of
   other stack files show `stack: null`, so X-VLA on chip 3 takes your `serve_argv` route.
5. **One stop and one restore per container.** A co-host's members are several rows with the same `container`,
   `target` and `group`. Stopping one container stops all of them.

## (2) Stop path: `tt model stop <row.target>`, once per container

- **Why not `stop --stack`.** It stops only what that stack's own record (in that home) says it started, all of it,
  and leaves the rest running. The live reference stack was started by 2.0.0b2's `demo up`, so today
  `stop --stack reference` would stop nothing. It is not a per-chip stop.
- **`demo down`** also stops the app. Do not use it for this.
- **`row.target`** is tt's name for the container, or the manifest path for the local vision package (see 1 above).
  It is what `tt robotics stop` uses.
- **A guard refused my stop of the speech co-host at 18:39Z.** Stops on chips 0-2 need the lead's window, as you
  said.
