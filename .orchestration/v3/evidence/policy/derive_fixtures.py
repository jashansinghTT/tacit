# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.
"""Derive the policy-server fixtures of the four Hub bundles from their code and shipped demo files.

No server ran: each response is what the bundle's server code (gr00t_p150/server/app.py, tt/server/app.py at the
revision below) builds, filled from the files it ships (demo observation, frames, noise, expected output) and from
its model card (timing). Every fixture directory gets a source.json saying so. Replace a directory with a recording
(`tt-robotics check URL --record DIR`) once that bundle serves on this box.

    python3 derive_fixtures.py BUNDLES_DIR OUT_DIR      # BUNDLES_DIR: code/ + demo/ fetched with huggingface_hub
"""
import base64
import json
import sys
from pathlib import Path

REVS = {"GR00T-N1.5-3B-p150": "a6a958d29f2a00ac3d608a667bd8f1d31cb49e15",
        "GR00T-N1.6-3B-p150": "5fc9e2d5aa506083f159e8d83d31fe32bf327ccf",
        "GR00T-N1.7-3B-p150": "b721b26d417d598a69b856d3cf03d64036df0184",
        "xvla-base-p150": "65eed418eecbe6d9cd94aa467b47041255719007"}

# from gr00t_p150/server/app.py and common/configs.py (canonical layouts) at the revisions above
GR00T = {
    "n15": dict(bundle="GR00T-N1.5-3B-p150", display="NVIDIA Isaac GR00T N1.5-3B", layout="gr1", embodiment_id=24,
                noise=(1, 16, 32), l_max=102, s_pad=384, hw=(256, 256), dtype="float64", grid=None,
                # model card: served POST /predict, server timing_ms.total p50 41.5; device 31.05 (back to back)
                timing={"decode": 1.88, "encode": 2.33, "device": 35.61, "decode_actions": 0.24, "total": 40.16},
                seq_len=None, prompt_tokens=None),
    "n16": dict(bundle="GR00T-N1.6-3B-p150", display="NVIDIA Isaac GR00T N1.6-3B", layout="gr1", embodiment_id=20,
                noise=(1, 50, 128), l_max=24, s_pad=128, hw=(256, 256), dtype="float32", grid=None,
                timing={"decode": 2.0, "encode": 3.19, "device": 42.29, "decode_actions": 0.27, "total": 47.81},
                seq_len=None, prompt_tokens=None),
    "n17": dict(bundle="GR00T-N1.7-3B-p150", display="NVIDIA Isaac GR00T N1.7-3B", layout="droid", embodiment_id=24,
                noise=(1, 40, 132), l_max=51, s_pad=512, hw=(180, 320), dtype="float32", grid=(1, 16, 28),
                timing={"decode": 10.0, "encode": 28.44, "device": 66.28, "decode_actions": 3.3, "total": 108.11},
                seq_len=469, prompt_tokens=8),
}
ACTION_NOTES = {  # app.py ACTION_NOTES
    "n15": "GR1 joint positions in radians, absolute (`(y+1)/2 * (max-min) + min` with the checkpoint statistics)",
    "n16": "GR1 joint positions in radians; RELATIVE groups (arms, hands) are already composed with the request's "
           "state (`+ state[-1]`), `waist` is absolute",
    "n17": "DROID: `eef_9d` = [x, y, z (m), rot6d (6, the first two rows of the rotation matrix)] ABSOLUTE end-effector "
           "pose composed from the request's `eef_9d` state (`T_abs = T_state @ T_rel`, Gram-Schmidt rot6d) exactly as "
           "the reference processor does; `joint_position` (7, rad) = relative chunk + the request's joint state; "
           "`gripper_position` (1) absolute",
}


def _describe(v: str, obs: dict, exp: dict) -> dict:
    """ObservationSpec.describe() of the version's canonical layout (gr00t_p150/server/schemas.py)."""
    c = GR00T[v]
    cams = list(obs["cameras"])
    fpc = len(obs["cameras"][cams[0]])
    deltas = obs.get("video_delta_indices", [0])
    order = ("one frame per camera (the current observation)" if fpc == 1 else
             f"{fpc} frames per camera, oldest first: [" + ", ".join(f"t{d:+d}" if d else "t" for d in deltas)
             + f"] (video delta_indices {deltas} in dataset steps)")
    out = {
        "version": v, "embodiment": obs["embodiment"], "embodiment_id": c["embodiment_id"], "layout": c["layout"],
        "cameras": cams, "frames_per_camera": fpc, "video_delta_indices": deltas, "frame_order": order,
        "state_groups": {k: len(rows[0]) for k, rows in obs["state"].items()}, "state_steps": 1,
        "action_groups": {g: len(exp["actions"][g][0]) for g in exp["action_groups"]},
        "action_horizon": len(exp["actions"][exp["action_groups"][0]]),
        "noise_shape": list(c["noise"]), "instruction_token_budget": c["l_max"], "llm_sequence_pad": c["s_pad"],
        "canonical_image_hw": list(c["hw"]), "image_side_bounds": [64, 4096], "max_instruction_chars": 2000,
        "default_state_dtype": c["dtype"],
    }
    if c["grid"]:
        out["vit_grid_thw"] = list(c["grid"])
        out["frame_sizes"] = {  # FrameSizeRule.describe() with the N1.7 droid layout's values
            "vit_grid_thw": list(c["grid"]), "resized_hw": [256, 448],
            "eval_chain": "SmallestMaxSize(256, INTER_AREA) -> FractionalCenterCrop(0.95) -> SmallestMaxSize(256, "
                          "INTER_AREA) -> smart_resize(factor 32, min 65536 px, max 16777216 px)",
            "accepted_aspect_ratio_w_over_h": [1.686, 1.814],
            "accepted_examples": ["16:9 (1.78, the DROID cameras: 320x180, 1280x720, 1920x1080)", "7:4 (1.75)",
                                  "9:5 (1.80)"],
            "rule": "a frame is accepted when that chain lands on 256x448 (grid [1, 16, 28]): landscape frames with "
                    "width / height in [1.686, 1.814]; portrait, square and 4:3 frames are refused (400)"}
    else:
        out["frame_sizes"] = {"rule": "any resolution with both sides within [64, 4096] px; the frame goes through the "
                                      "version's own eval transform (crop / resize) on the server"}
    return out


def gr00t(src: Path, out: Path, v: str) -> None:
    c = GR00T[v]
    d = src / c["bundle"] / "code" / "gr00t_p150" / "demo" / v
    obs = json.loads((d / "observation.json").read_text())
    exp = json.loads((d / "expected.json").read_text())
    noise = json.loads((d / "noise.json").read_text())
    inputs = _describe(v, obs, exp)
    name = c["bundle"]
    health = {"status": "ok", "model": name, "device": "blackhole:0"}
    info = {
        "model": c["display"], "name": name, "version": v, "status": "ok",
        "task": "vision-language-action policy: camera frame(s) + language instruction + proprioceptive state -> a "
                f"chunk of {inputs['action_horizon']} future actions per group, physical units (flow matching, 4 Euler "
                "steps, on device)",
        "inputs": inputs,
        "outputs": {"actions": "{group: [action_horizon x D] floats} in the physical units of the training data: "
                               + ACTION_NOTES[v],
                    "action_pred_normalized": "optional (return_normalized: true): model-space [H_pad, A_pad] fp32 "
                                              "chunk",
                    "timing_ms": ["decode", "encode", "device", "decode_actions", "total"]},
        "limits": {"batch": 1, "cameras": inputs["cameras"], "frames_per_camera": inputs["frames_per_camera"],
                   "instruction_token_budget": c["l_max"], "image_side_bounds": [64, 4096],
                   "frame_sizes": inputs["frame_sizes"]["rule"]},
    }
    images = {cam: [base64.b64encode((d / f).read_bytes()).decode("ascii") for f in files]
              for cam, files in obs["cameras"].items()}
    request = {"images": images, "state": obs["state"], "instruction": obs["instruction"],
               "embodiment": obs["embodiment"], "state_dtype": obs["state_dtype"], "noise": noise["data"],
               "return_normalized": True}
    demo = {"request": request, "expected": exp}
    groups = exp["action_groups"]
    meta = {cam: {"frames": len(files), "received_hw": list(c["hw"])} for cam, files in obs["cameras"].items()}
    if c["grid"]:
        for m in meta.values():
            m["vit_grid_thw"] = list(c["grid"])
    predict = {"actions": {g: exp["actions"][g] for g in groups}, "action_horizon": inputs["action_horizon"],
               "action_keys": groups, "action_dims": inputs["action_groups"], "normalized": False,
               "embodiment": obs["embodiment"], "embodiment_id": c["embodiment_id"], "version": v, "model": name,
               "layout": c["layout"], "images": meta, "state_dtype": obs["state_dtype"], "noise_source": "client",
               "seed": None, "timing_ms": c["timing"]}
    if c["seq_len"]:
        predict["seq_len"] = c["seq_len"]
        predict["prompt_tokens"] = c["prompt_tokens"]
    write(out / name, {"health": health, "info": info, "demo": demo, "predict": predict}, {
        "bundle": f"changh95/{name}", "revision": REVS[name], "source": "derived",
        "how": "Built from the bundle's server code (code/gr00t_p150/server/app.py: health(), info(), demo(), "
               "predict(); schemas.py ObservationSpec.describe()) and the files it ships (code/gr00t_p150/demo/"
               f"{v}/: observation.json, frames, noise.json, expected.json); no server ran. predict.json is the "
               "response shape filled with the shipped expected actions (fp32 reference) and the timing_ms of the "
               "model card's example response. Runtime-only /info keys (policy, stage, weights, source, noise, "
               "device_facts, warmup_*, license) are left out.",
    })


def xvla(src: Path, out: Path) -> None:
    name = "xvla-base-p150"
    health = {"status": "ok", "model": "xvla-base", "device": "Tenstorrent Blackhole p150 (ttnn device id 0)"}
    info = {  # tt/server/app.py info() with the lifespan's values for lerobot/xvla-base
        "model": "X-VLA (lerobot/xvla-base): Florence-2 + SoftPromptedTransformer VLA, base checkpoint",
        "task": "vision-language-action: 3 camera views + instruction + proprio state -> 30x20 action chunk",
        "io": {"request": {"images": "1 or 3 base64 PNG/JPEG views (any size; resize_with_pad to 224x224 server-side)",
                           "instruction": "text, tokenized with facebook/bart-large to a fixed 32 tokens",
                           "state": "1..20 floats (default: 8 zeros)", "domain_id": "0..29 (default 0)",
                           "num_denoising_steps": "1..50 (default 1)", "seed": "optional int"},
               "response": {"actions": "[30][20] float32, raw model space (ee6d)", "normalized": False}},
        "hardware": "Tenstorrent Blackhole p150, single chip, tt-nn (bf16 activations, bfp8_b MLP weights)",
        "limits": {"image_size": [224, 224], "views": [1, 3], "max_state_dim": 20, "batch": 1, "chunk_size": 30,
                   "action_dim": 20},
        "notes": ["Base (non-fine-tuned) checkpoint: no dataset stats ship, so actions are raw model-space ee6d values "
                  "(xyz, 6-D rotation, gripper, padding) and are not directly usable on a robot.",
                  "num_denoising_steps=1 costs <0.05% open-loop PCC vs 10 steps; closed-loop use usually wants 4-10."],
        "status": "ok",
    }
    row0 = [-0.04126, -0.1099, 0.2559, 0.1465, -0.1963, 0.1445, 0.0238, -0.01636, -0.4141, 0.4062,
            -0.02722, 0.1562, -0.1406, -0.03149, -0.1406, -0.2617, 0.2793, -0.1426, 0.02185, 0.5703]
    predict = {"actions": [list(row0) for _ in range(30)], "chunk_size": 30, "n_action_steps": 30, "action_dim": 20,
               "action_space": "ee6d", "normalized": False,
               "note": "raw model-space actions from the base checkpoint (no dataset stats -> the MEAN_STD "
                       "un-normaliser is identity); layout ee6d = xyz(3), rotation6d(6), gripper(1), zero padding",
               "num_denoising_steps": 1, "seed": 42, "domain_id": 0, "instruction": "push the T",
               "language_tokens": 32, "state_dim": 8, "views_used": ["image", "image2", "image3"],
               "single_view_replicated": False, "input_size": [224, 224],
               "image_sizes": [{"width": 256, "height": 256}] * 3,
               "timing_ms": {"preprocess": 9.4, "inference": 4935.66, "total": 4945.05}}
    write(out / name, {"health": health, "info": info, "predict": predict}, {
        "bundle": f"changh95/{name}", "revision": REVS[name], "source": "derived",
        "how": "Built from the bundle's server code (code/tt/server/app.py: health(), info(), predict() with the "
               "lifespan's values for lerobot/xvla-base: 3 views, state 8 of 20, chunk 30 x 20, ee6d, 32 tokens); "
               "no server ran. X-VLA has no /demo, so there is no demo.json. predict.json: row 0 of the actions and "
               "the timing are the model card's example response; the card shortens the array, so rows 1-29 repeat "
               "row 0 (shape only).",
    })


def write(d: Path, docs: dict, source: dict) -> None:
    d.mkdir(parents=True, exist_ok=True)
    for k, doc in docs.items():
        (d / f"{k}.json").write_text(json.dumps(doc, indent=1 if k != "demo" else None) + "\n")
    (d / "source.json").write_text(json.dumps(source, indent=1) + "\n")
    print(d, sorted(p.name for p in d.iterdir()))


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    for v in GR00T:
        gr00t(src, out, v)
    xvla(src, out)
