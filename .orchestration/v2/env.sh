# Sourced by every v2 team session (and handy for the user): tools on PATH and the cohost-capable
# tt-model. The `cli` card fills in the tt-model paths once it installs the Phase A build.
export PATH="$HOME/.local/opt/node-v24.22.3-linux-x64/bin:$HOME/.local/share/tacit-v2/bin:$HOME/.local/bin:$PATH"
export npm_config_cache="$HOME/.cache/npm"
# Phase A tt-model (tt-model-manager feat/cohost-runtime 4986b0f), isolated from ~/.local/bin/tt-model.
_ttm="$HOME/.local/share/tacit-v2/tt-model-4986b0f/bin/tt-model"
if [ -x "$_ttm" ]; then
  export TT_TOOL_BIN_TT_MODEL="$_ttm"
  export TACIT_TT_MODEL="$_ttm"
fi
unset _ttm
