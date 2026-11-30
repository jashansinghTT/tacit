"""The environment bridge: a task's simulated episodes over ZeroMQ, for a trainer or evaluator on another host
(the `tt_rsl_rl` pattern: simulation where it runs well, learning and inference on Tenstorrent).

Needs `pyzmq` (the `serve` extra). See protocol.py for the wire format.
"""
