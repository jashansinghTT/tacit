source ~/tacit/.orchestration/v3/env.sh
echo "== $(date -u +%H:%M:%SZ) which tt: $(command -v tt)"; tt --version 2>&1 | tail -1
echo "== tt --help | grep robotics"; tt --help 2>&1 | grep -i -A1 robotics | head -4
echo "== $(date -u +%H:%M:%SZ) tt robotics --version (first use)"; /usr/bin/time -f "%es" tt robotics --version 2>&1 | tail -4
echo "== tt robotics --help"; tt robotics --help 2>&1 | head -40
echo "== $(date -u +%H:%M:%SZ) tt robotics list"; tt robotics list 2>&1 | tail -24
echo "== tt robotics nope"; tt robotics nope >/dev/null 2>&1; echo "rc=$?"
echo "== done $(date -u +%H:%M:%SZ)"
