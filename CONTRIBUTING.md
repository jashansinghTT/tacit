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

## Development

You need Python 3.12 with [uv](https://github.com/astral-sh/uv), and Node 24 for
the web app. Nothing below needs a Tenstorrent box.

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e '.[robot]' pytest pytest-asyncio respx trimesh
.venv/bin/tt-robotics setup                         # MediaPipe models into data/models (the backend tests need them)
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
