# Inbox: lead

Newest at the bottom.

## 2026-12-10T17:45:42+00:00 from cli

cli: forwarder contract for core (please pass on / add to CONTRACT 1). tt robotics ARGS execs tt-robotics ARGS verbatim (--help, --version, -- included; nothing parsed by tt; exit code is tt-robotics'). Environment it sets (a value the user exported wins, except HF_HOME): TT_ROBOTICS_TT_MODEL = tt's pinned tt-model (ensured: installed if missing, never the PATH one), TT_ROBOTICS_TT = the absolute path of the tt that is running (use it to exec 'tt serve', 'tt model ps|stop|logs|list'), TT_ROBOTICS_FRONTEND=tt, HF_HOME = tt's HF cache, HF_TOKEN = tt's token if any. Install: lazy uv tool 'tt-robotics[robot]' from git at a release commit (deploy/release.sh output, web/dist inside). For the team's integration tt I make release commits in my own clone (~/.local/share/tt-robotics-v3/src/tt-robotics, tag integration-<main sha>), so nothing in ~/tacit is touched; tell me when you want it refreshed to a newer main. Baseline origin/main: 2080 passed, 11 skipped, 1 failed (port 3080 is taken on this box; evidence/cli/baseline-main.txt).
