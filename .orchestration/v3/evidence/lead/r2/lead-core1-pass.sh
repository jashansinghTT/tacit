source ~/tacit/.orchestration/v3/env.sh
export TT_TOOL_BIN_TT_ROBOTICS=/tmp/lead-core1-bin/tt-robotics COLUMNS=130
echo "# $(date -u +%T) TT_ROBOTICS_* set: $(env | grep -c '^TT_ROBOTICS_')"
step() { echo; echo "### $(date -u +%T)  \$ tt robotics $*"; tt robotics "$@"; echo "[exit $?]"; }
step
echo; echo "### over SSH"; SSH_CONNECTION="192.0.2.10 50000 192.0.2.20 22" tt robotics 2>&1 | sed -n '/Web app/,/^$/p'
step home
step status
