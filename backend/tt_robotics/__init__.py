# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""TT-Robotics: teach a robot by showing it."""

from . import _legacy

_legacy.adopt_env()   # first: modules read their TT_ROBOTICS_* settings at import (old TACIT_* names still work)

__version__ = "2.0.0b2"
