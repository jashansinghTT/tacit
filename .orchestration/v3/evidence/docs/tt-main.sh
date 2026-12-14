# Sourced by docs runs only while the team's tt lacks main's newest commands: `tt robotics ARGS` runs main's build from
# ~/tacit-wt/v3-docs with exactly the forwarder's environment (v3 CONTRACT 1, D16); other `tt` commands are the team's.
tt() {
  if [ "${1:-}" = robotics ]; then
    shift
    TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT="$(command -v tt)" \
      TT_ROBOTICS_TT_MODEL="${TT_ROBOTICS_TT_MODEL:-$HOME/.local/share/tenstorrent/bin/tt-model}" \
      "$HOME/tacit-wt/v3-docs/.venv/bin/tt-robotics" "$@"
  else
    command tt "$@"
  fi
}
