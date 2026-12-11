#!/usr/bin/env bash
# docs first-steps.md step 4: the observation example as the page shows it (stdlib Python writes obs.json and
# obs-wrong.json for X-VLA's spec), checked against X-VLA's recording (no chip, no server).
set -u
cd /tmp/docs-obs2
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
ln -sfn ~/tacit-wt/v3-docs/tests tests
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# $(date -u), $(tt robotics --version)"
step "python3 - <<'PY'
import base64, json, struct, zlib
def png(w=224, h=224):  # a grey frame; send your cameras' frames instead
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    rows = (b'\x00' + b'\x80\x80\x80' * w) * h
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))
img = base64.b64encode(png()).decode()
obs = {'images': {'image': img, 'image2': img, 'image3': img},
       'state': {'state': [0.0] * 8}, 'instruction': 'push the T into the target'}
json.dump(obs, open('obs.json', 'w'))
del obs['images']['image3']; obs['state']['state'] = [0.0] * 7      # one camera missing, 7 state values
json.dump(obs, open('obs-wrong.json', 'w'))
PY"
step 'ls -l obs.json obs-wrong.json | cut -c24-'
step 'tt robotics check --recorded tests/fixtures/policy/xvla-base-p150 --observation obs.json'
step 'tt robotics check --recorded tests/fixtures/policy/xvla-base-p150 --observation obs-wrong.json'
