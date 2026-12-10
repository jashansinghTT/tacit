# X-VLA onto the policy-server contract: a patch for the bundle's author (not published)

For `changh95/xvla-base-p150` @ 65eed418eecbe6d9cd94aa467b47041255719007, file `code/tt/server/app.py`
(`xvla-contract.patch`, 120 lines, `patch -p1` from the bundle root). Needs Hyunggi Chang to review and publish;
nothing was uploaded.

What it adds, without changing any existing answer:

- `/info`: `name`, `inputs` (cameras `image`, `image2`, `image3`, one frame each; `state` 8 of 1..20 values;
  instruction budget 32 tokens; `actions` 20 wide, horizon 30, units "raw model space (ee6d) ... not robot units")
  and `outputs` (`timing_ms` keys) in the structured form of docs/POLICY-SERVER.md.
- `GET /demo`: the server's own warm-up input as a contract request (a grey 256x256 frame per view, zero state,
  "push the T", seed 0). No `expected` yet: once it runs on a chip, the author can add the device's answer and a gate.
- `POST /predict`: also takes cameras by name (`{"image": ..., "image2": ..., "image3": ...}`) and state as
  `{"state": [...]}`; such a request gets the contract's answer (`actions: {"actions": [30 x 20]}`,
  `action_horizon`, `timing_ms.device`). A list-shaped request gets the old answer, unchanged.
- `timing_ms.device` is the policy call (`inference`): it includes the vision encoder's convolutions on the host
  CPU, which the server cannot separate today; the /info note says so.

Checked device-free (`xvla_patch_check.py`, output in `xvla-patch-check.txt`): the patched server imported with a
fake policy in place of its lifespan; TT-Robotics' `check` sees `contract: full` (the adapter steps aside), the
check passes (actions 30 x 20, finite, timing), the old list request still answers the old shape, an unknown camera
is refused with 400 naming it. Against the real server on chip 3: see bundles-on-qb2.md (X-VLA section).
