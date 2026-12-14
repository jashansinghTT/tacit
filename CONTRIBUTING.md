# Contributing to TT-Robotics

Thanks for your interest in improving TT-Robotics. This document explains how to
report problems and submit changes.

## Reporting bugs

Report bugs via [GitHub Issues](../../issues). A good report includes:

- The version (`tt-robotics --version`) and how it was installed
- Your OS and, where relevant, the Tenstorrent hardware present
- The exact command run and its output, or the page and the steps in the web app
- What you expected to happen

Please do not report security vulnerabilities through public issues; see
[SECURITY.md](SECURITY.md).

## Submitting changes

Bug fixes and new functionality are submitted via Pull Requests:

1. Fork the repository and create a branch from `main`.
2. Make your change, including tests for new behaviour.
3. Ensure the checks below pass.
4. Open a Pull Request describing the change and the motivation for it.

Larger changes land more smoothly when discussed in an issue first. Keep a pull
request to one thing, with commits that are small, have an imperative subject
and a body that says why.

## Where to send a change

`tt robotics` spans three repositories. Send a pull request to the one that owns what you change:

| What | Repository |
|---|---|
| The `tt robotics` commands, the policy-server contract, the web UI, the reference app, the stack files | this repository |
| The `tt robotics` forwarder itself (it installs TT-Robotics and passes every argument on unchanged) | [tenstorrent/tt-cli](https://github.com/tenstorrent/tt-cli) |
| How a bundle is packaged, pulled, served and stopped (`tt-model`, deployment files, co-hosts) | [tenstorrent/tt-model-manager](https://github.com/tenstorrent/tt-model-manager) |
| A robot policy's own server (its `/info`, `/predict`, timing) | the bundle's repository, through its author |

## Where the code for each command lives

Each command is a thin command-line layer over a library function; the web UI's `/api/robotics/*` endpoints call
the same functions, or run the exact command the page shows as a job.

| Command | Command line | Library and API |
|---|---|---|
| `list`, `serve`, `status`, `stop`, `logs` | `backend/tt_robotics/cli/run.py` | `robotics/catalog.py`, `serving.py`, `running.py`, `stacks.py`, `api.py` |
| `spec`, `check`, `bench` | `cli/policy.py` | `robotics/policy/` (`contract.py` is the contract, `adapter.py` the one adapter) |
| `train` | `cli/train.py` | `robotics/train/` (`tool.py` installs tt_rsl_rl, `driver.py` runs it), `robotics/chips.py` |
| `sim` | `cli/simulate.py` | `robotics/sim/`, and `sim/tt_robotics_sim/` for the MuJoCo scenes |
| `dataset`, `finetune` | `cli/adapt.py` | `robotics/data/` |
| `demo`, `ui` | `cli/demo.py` and the modules it registers | `backend/tt_robotics/stack.py`, `recipes/`, the app in `app.py` |

Paths under `robotics/` and `cli/` are in `backend/tt_robotics/`. The web pages are in `web/src/pages/` (`Models`,
`Model`, `Train`, `Datasets` for the robotics section). Stack files are in `stacks/`.

A new command goes in its stage's module with `register(app)` and that stage's `rich_help_panel`; `cli/__init__.py`
holds the order of the panels and verbs. Every command ships with its documentation: a walkthrough in
`docs/robotics/` with a reference section that quotes the command's help and lists every option.
`backend/tests/test_docs_help.py` fails until the help and the walkthrough agree.

## Adding a robot policy

TT-Robotics has no code per model: `spec`, `check`, `bench`, `sim` and `dataset validate` read everything from the
[policy-server contract](docs/POLICY-SERVER.md). To make a new policy work with every command:

1. **Serve the contract.** `GET /health`, `GET /info` with structured `inputs` (cameras, frames per camera, state
   groups and widths, action groups and the horizon), `POST /predict` with `timing_ms` (`total`, and `device` for the
   time on the chip), and a `GET /demo` request with its expected output so `check` can compare. The JSON Schemas in
   `schemas/policy-server/` are the machine-checkable form.
2. **Check it.** Serve it (`tt robotics serve`, or any server on a URL) and run `tt robotics spec URL`, then
   `tt robotics check URL`: it names any field that does not follow the contract. `tt robotics bench URL` times it.
3. **Make it findable.** Package it as a tt-model bundle (tt-model-manager's `docs/container_packages.md` and
   `docs/publishing.md`) and tag its Hugging Face repository `pipeline_tag: robotics`: `tt robotics list` shows
   exactly the bundles tt's catalog has with that tag.
4. **Record it.** `tt robotics check URL --record tests/fixtures/policy/<bundle>` saves its `/health`, `/info`,
   `/demo` and `/predict` answers; add a `source.json` that says what was recorded, where and when. The backend
   suite then checks the bundle without a chip, and `test_the_library_has_no_per_model_code` keeps the library free
   of per-model code.

A server that predates the contract can be read through an adapter, as X-VLA is (`robotics/policy/adapter.py`,
recognised by the shape of its `/info`, never by name). That is the exception: the better fix is a patch to the
bundle's server, sent to its author.

## Development

You need Python 3.12 with [uv](https://github.com/astral-sh/uv), and Node 24 for
the web app. Nothing below needs a Tenstorrent box.

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e '.[robot]' pytest pytest-asyncio respx trimesh
.venv/bin/tt-robotics demo setup                    # MediaPipe models into data/models (the backend tests need them)
.venv/bin/python -m pytest backend/tests            # backend, models mocked
.venv/bin/python -m pytest tests/contract           # the tt-cli contract, against a fake box
(cd sim && ../.venv/bin/python -m pytest tests)     # simulation
cd web && npm ci && npm run typecheck && npm run lint && npm test && npm run build
npx playwright install chromium && npx playwright test --project=smoke   # browser suite against the mock backend
```

Run the backend and contract suites as separate `pytest` calls: their two
`conftest.py` modules collide in one run. The repository tracks no root `uv.lock`;
use `.venv/bin/python -m pytest` rather than `uv run`, which would write one.
[docs/OVERVIEW.md](docs/OVERVIEW.md#develop) has the layout, and
[docs/TESTING.md](docs/TESTING.md) the step-by-step plan for a box with chips.

Known issue (December 2026): an unlocked install can resolve fastapi 0.165.1
with opentelemetry-api 1.46.0, and every API test then fails with
`get_logger() takes 1 positional argument`. `uv pip install fastapi==0.162.0
opentelemetry-api==1.45.1` is the pair the project is developed against.

The suites under `tests/e2e/` drive a real stack on a four-chip box with tt-cli
and are not part of the default run.

## Coding standards

- New and modified code files must carry an SPDX header. For Python and shell:

  ```python
  # SPDX-License-Identifier: Apache-2.0
  # SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.
  ```

  TypeScript and JavaScript use `//` instead of `#`, CSS a `/* ... */` comment.
  `backend/tests/test_spdx_headers.py` fails when a first-party file lacks one.
- Add tests alongside code changes and keep the suites green.
- Match the style of the surrounding code, and touch only the files a change needs.
- The command, package and variables are `tt-robotics`, `tt_robotics` and
  `TT_ROBOTICS_*`. The project was called Tacit until December 2026; the old names
  are read in one place, `backend/tt_robotics/_legacy.py`. Do not add new uses.

## Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md).
By participating, you are expected to uphold this code.

## License

By contributing, you agree that your contributions will be licensed under the
[Apache License 2.0](LICENSE), consistent with the rest of the project.
