source ~/tacit/.orchestration/v3/env.sh
R=~/tacit-wt/v3-data/.venv/bin/tt-robotics
H=/tmp/claude-1002/hub; P=~/tacit-wt/v3-data/tests/fixtures/policy
mkdir -p /tmp/lead-data2/out && cd /tmp/lead-data2
echo "== $(date -u +%H:%M:%SZ) dataset validate droid_sample --spec $P/GR00T-N1.7-3B-p150 (expect exit 1, --map suggested)"
$R dataset validate $H/droid_sample --spec $P/GR00T-N1.7-3B-p150 > a.txt 2>&1; echo "rc=$?"; tail -22 a.txt
MAP=$(grep -o -- "--map [^ ]*" a.txt | head -1 | cut -d" " -f2); [ -n "$MAP" ] || MAP=$(tr -d "\n│ " < a.txt | grep -o -- "--map[^ ]*" | head -1 | sed "s/--map//")
echo "== the same with the suggested --map $MAP (expect exit 0)"
$R dataset validate $H/droid_sample --spec $P/GR00T-N1.7-3B-p150 --map "$MAP" > b.txt 2>&1; echo "rc=$?"; tail -10 b.txt
echo "== dataset validate svla_so101_pickplace --spec $P/xvla-base-p150 (a 6-DoF arm: expect exit 1, fields named)"
$R dataset validate $H/svla_so101_pickplace --spec $P/xvla-base-p150 > c.txt 2>&1; echo "rc=$?"; tail -16 c.txt
echo "== dataset convert pusht out/pusht-bag --to mcap (AV1 decode)"
rm -rf out/pusht-bag; /usr/bin/time -f 'wall %es' $R dataset convert $H/pusht out/pusht-bag --to mcap > d.txt 2>&1; echo "rc=$?"; tail -8 d.txt; ls out/pusht-bag | head -3; ls out/pusht-bag | wc -l
echo "== dataset validate out/pusht-bag --spec $P/GR00T-N1.6-3B-p150 --json | keys"
$R dataset validate out/pusht-bag --spec $P/GR00T-N1.6-3B-p150 --json > e.json 2>e.err; echo "rc=$?"; python3 -c "import json;d=json.load(open('e.json'));print(sorted(d)[:12]);print('fits',d.get('fits'),'problems',len(d.get('problems',[])),'notes',len(d.get('notes',[])))" 2>&1 | head -4
echo "== done $(date -u +%H:%M:%SZ)"
