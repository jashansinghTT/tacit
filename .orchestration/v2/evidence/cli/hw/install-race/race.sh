#!/usr/bin/env bash
# Reproduce the first-run failure of `tt tacit exec --version` after a pin bump, in an
# isolated tt data/config/cache dir (the shared install is never touched).
source ~/tacit/.orchestration/v2/env.sh
R=/tmp/tt-race; mkdir -p $R; cd $R
A=8174a3465cc331b8c42a170502685dc2a4873f5d; B=3bdf2bc5dd8816b09dbe5842cdb48832c4099bc3
for pin in $A $B; do
  sed -E "/^\[tools.tacit\]/,/^\[/ s/^golden_version = .*/golden_version = \"$pin\"/" ~/.local/share/tacit-v2/supplement-local.toml > $R/sup-${pin:0:7}.toml
done
export TT_DATA_DIR=$R/data TT_CONFIG_DIR=$R/config TT_CACHE_DIR=$R/cache
run() { TT_MANIFEST_PATH=$R/sup-$1.toml tt tacit exec --version > $R/out-$2.txt 2>&1; echo "rc=$? $(tail -1 $R/out-$2.txt | cut -c1-160)"; }
echo "== setup: install at ${A:0:7}"; run ${A:0:7} setup
for i in 1 2; do
  echo "== sequential $i: ${A:0:7} -> ${B:0:7}"; run ${B:0:7} seqB$i
  echo "== sequential $i: ${B:0:7} -> ${A:0:7}"; run ${A:0:7} seqA$i
done
for i in 1 2 3; do
  echo "== concurrent $i: two processes after the bump to ${B:0:7}"
  run ${B:0:7} c${i}a & run ${B:0:7} c${i}b & wait
  echo "   (back to ${A:0:7})"; run ${A:0:7} c${i}back
done
