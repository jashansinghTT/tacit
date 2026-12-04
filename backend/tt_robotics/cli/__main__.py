"""`python -m tt_robotics.cli ...`: the same as the `tt-robotics` console script (used to start the app detached)."""
from . import app

app(prog_name="tt-robotics")
