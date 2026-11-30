"""`python -m tacit.cli ...`: the same as the `tacit` console script (used to start the app detached)."""
from . import app

app(prog_name="tacit")
