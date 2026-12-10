# Read-only look used between steps: containers and chip holders (sysfs/driver, never opens a chip: D17).
docker ps --format '{{.Names}}\t{{.Status}}' | grep -E 'tt-model|tacit' ; echo '-- chips (train'"'"'s chips.board(), read-only):'
python3 -c "
from tt_robotics.robotics import chips
b = chips.board(); b = b['chips'] if isinstance(b, dict) else b
for c in b:
    h = c.get('holder') or {}
    print(f\"chip {c['id']}: {'free' if c['free'] else 'held'}  {h.get('kind','')} {h.get('name','')} {h.get('detail','') or ''}\".rstrip())
"
