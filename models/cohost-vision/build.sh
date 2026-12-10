#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Build the tt-robotics-vision cohost image and stage its package for `tt-model serve`.
#
#   models/cohost-vision/build.sh            # -> image tt-model/cohost-vision:<id12>
#                                            #    + <repo>/build/cohost-vision/tt_kernel_manifest.json
#
# `tt-robotics demo vision build` runs it with TTM, OUT and CTX set (its home's build/); the defaults below
# are for a run by hand from a checkout (<repo> = the checkout this script is in).
#
# Needs the four member images loaded in docker (`tt-model pull changh95/<member>-p150@<rev>`) and a
# tt-model whose cohost kind runs on the tt-cohost package (tenstorrent/tt-model-manager main d121c50
# or newer) at $TTM (its venv). `tt-model package --container` builds the image FROM the VGGT image
# plus tt-cohost at the commit tt-model.yaml pins; this script stages what it copies on top: the
# adapters and the other three members' code trees, taken from their own images.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
TTM="${TTM:-$ROOT/.tools/ttm}"
OUT="${OUT:-$ROOT/build/cohost-vision}"
CTX="${CTX:-$ROOT/build/cohost-vision-ctx}"
BASE_IMAGE="${BASE_IMAGE:-tt-model/vggt-1b-p150:2c77d478b134}"
HAMER_IMAGE="${HAMER_IMAGE:-tt-model/hamer-p150:3076831557f0}"
GAZE_IMAGE="${GAZE_IMAGE:-tt-model/gaze-lle-p150:94a42abd6b1a}"
RFDETR_IMAGE="${RFDETR_IMAGE:-tt-model/rf-detr-p150:02df248674e8}"

for img in "$BASE_IMAGE" "$HAMER_IMAGE" "$GAZE_IMAGE" "$RFDETR_IMAGE"; do
  docker image inspect "$img" >/dev/null 2>&1 || { echo "missing image $img (tt-model pull it first)" >&2; exit 1; }
done
"$TTM/bin/python" -I -c 'from tt_kernel.launchers import launcher_for as f; assert f("cohost").LAUNCH_MODULE == "tt_cohost.launch"' \
  2>/dev/null || { echo "$TTM: this tt-model's cohost kind does not build on tt-cohost (needs tt-model-manager main d121c50 or newer)" >&2; exit 1; }

# 1. runtime.code: the adapters, and each member's code tree from its own image (docker create; nothing runs)
rm -rf "$CTX"
mkdir -p "$CTX/code/models"
cp -r "$HERE/adapters/cohost_vision" "$CTX/code/models/cohost_vision"
for pair in "$HAMER_IMAGE:hamer" "$GAZE_IMAGE:gaze_lle" "$RFDETR_IMAGE:rf_detr"; do
  img="${pair%:*}" tree="${pair##*:}"
  cid="$(docker create "$img")"
  docker cp "$cid:/opt/tt-metal/$tree" "$CTX/code/$tree" && docker rm "$cid" >/dev/null || { docker rm "$cid" >/dev/null; exit 1; }
done
find "$CTX/code" -name __pycache__ -prune -exec rm -rf {} +

# 2. the manifest package reads: tt-model.yaml with the pinned base image and the staged code root
"$TTM/bin/python" -I - "$HERE/tt-model.yaml" "$CTX/tt-model.yaml" "$BASE_IMAGE" "$CTX/code" <<'EOF'
import sys, yaml
src, dst, base, code = sys.argv[1:]
m = yaml.safe_load(open(src))
m["runtime"]["base_image"] = base
m["runtime"]["code"][0]["root"] = code
open(dst, "w").write(yaml.safe_dump(m, sort_keys=False))
EOF

# 3. the image and the staged package (tt-model names the image tt-model/cohost-vision:<id12>). Its
# OCI export (image/) is for `tt-model push`, which this local-only group never does: dropped.
mkdir -p "$(dirname "$OUT")"
"$TTM/bin/tt-model" -v package --container "$CTX/tt-model.yaml" --out "$(dirname "$OUT")"
[ "$(basename "$OUT")" = cohost-vision ] || { rm -rf "$OUT"; mv "$(dirname "$OUT")/cohost-vision" "$OUT"; }
rm -rf "$OUT/image"
TAG="$("$TTM/bin/python" -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["container"]["image"]["tag"])' "$OUT/tt_kernel_manifest.json")"
echo "image $TAG"
echo "serve: $TTM/bin/tt-model serve $OUT/tt_kernel_manifest.json --device-id 0 --port 21000"
