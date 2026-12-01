# Sourced by every v2 team session (and handy for the user): tools on PATH.
export PATH="$HOME/.local/opt/node-v24.22.3-linux-x64/bin:$HOME/.local/share/tacit-v2/bin:$HOME/.local/bin:$PATH"
export npm_config_cache="$HOME/.cache/npm"
# 2026-12-01 (upstream card): no tt-model or supplement override any more. `tt` (~/.local/share/tacit-v2/bin, built
# from tt-cli jashan/tacit-integration) pins tt-model to tt-model-manager main d121c50 (cohost on tt-cohost) and
# Tacit to v2.0.0b2 on GitHub, and installs both itself. The Phase A tt-model (4986b0f) cannot serve speech r4 and
# Tacit 2.0.0b2 refuses it. To drive tt-model main by hand: ~/.local/share/tacit-v2/tt-model-main/bin/tt-model.
unset TT_TOOL_BIN_TT_MODEL TACIT_TT_MODEL TT_MANIFEST_PATH
