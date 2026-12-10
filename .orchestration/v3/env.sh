# Sourced by every v3 team session (and handy for the user): tools on PATH.
# The team's tt: the v2 integration build (tt 1.3.0b1, with tt-cli #139 for co-host groups) until the cli card
# installs the v3 build (tt robotics forwarder) into ~/.local/share/tt-robotics-v3/bin; that directory comes first so
# the switch needs no edit here, only the install.
export PATH="$HOME/.local/opt/node-v24.22.3-linux-x64/bin:$HOME/.local/share/tt-robotics-v3/bin:$HOME/.local/share/tacit-v2/bin:$HOME/.local/bin:$PATH"
export npm_config_cache="$HOME/.cache/npm"
# No tt-model or supplement overrides: tt installs and pins its own tt-model (tt-model-manager main d121c50, co-host
# on tt-cohost). To drive that tt-model by hand: ~/.local/share/tenstorrent/bin/tt-model.
unset TT_TOOL_BIN_TT_MODEL TACIT_TT_MODEL TT_MANIFEST_PATH TACIT_HOME
