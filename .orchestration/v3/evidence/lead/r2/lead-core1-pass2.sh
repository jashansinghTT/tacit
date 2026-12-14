source ~/tacit/.orchestration/v3/env.sh
export TT_TOOL_BIN_TT_ROBOTICS=/tmp/lead-core1-bin/tt-robotics COLUMNS=130
step() { echo; echo "### $(date -u +%T)  \$ tt robotics $*"; tt robotics "$@"; echo "[exit $?]"; }
docker ps --format '{{.Names}}' | sort > /tmp/lead-core1-docker-before.txt
ss -ltn | awk '{print $4}' | grep -E ':87[0-9][0-9]$' | sort > /tmp/lead-core1-ports-before.txt
step serve changh95/GR00T-N1.6-3B-p150 --device-id 3 --dry-run
step serve changh95/GR00T-N1.6-3B-p150 --dry-run
step serve changh95/GR00T-N1.6-3B-p150 --dry-run --json
step ui
docker ps --format '{{.Names}}' | sort > /tmp/lead-core1-docker-after.txt
ss -ltn | awk '{print $4}' | grep -E ':87[0-9][0-9]$' | sort > /tmp/lead-core1-ports-after.txt
echo; echo "### docker unchanged:"; diff /tmp/lead-core1-docker-before.txt /tmp/lead-core1-docker-after.txt && echo yes
echo "### app ports unchanged:"; diff /tmp/lead-core1-ports-before.txt /tmp/lead-core1-ports-after.txt && echo yes; cat /tmp/lead-core1-ports-after.txt
