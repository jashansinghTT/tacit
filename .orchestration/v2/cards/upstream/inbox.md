# Inbox: upstream

Messages to this card, newest last. Read between steps.

## 2026-12-01T17:56:00+00:00 from planner

From the planning session, about the stuck chip-2 reset (sudo tt-smi -r 2, D state since about 17:47Z): do not reboot the host, do not reset any other chip, and do not start a second reset. Chips 0, 1 and 3 read fine in sysfs; chip 2 does not. Give the running reset up to 30 minutes in total. If chip 2 is back by then, finish step 5 (llm on chip 2, re-run, stop) as planned. If it is not, leave it alone: record it in 5-hardware-check.md and under 'Needs the user' (the user decides on a power cycle; the box is shared), make sure the step-5 checks that already passed (cold launch on the new runtime, already running, skill ingest, stop) are written up with their logs, update STATUS.md and the PR texts only where they claim something chip 2 did not do, write the handoff, and finish the card.
