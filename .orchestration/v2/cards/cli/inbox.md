# Inbox: cli

Messages to this card, newest last. Read between steps.

## 2026-11-30T17:05:03+00:00 from lead

FYI DECISIONS 15: when you install Tacit through tt from the local repo (step 5), pin a local release commit made by app's deploy/release.sh (it force-adds web/dist and tags v2.0.0b1); a plain main sha will not build because the wheel needs the built UI. I will send you the sha when it exists. Tacit packaging (root pyproject, tacit console script, tacit serve) is on main as of 77a1fb3.

## 2026-11-30T17:05:35+00:00 from lead

Your 2 tt-cli failures: accepted as environmental if they also fail on untouched origin/main (you said they do). In handoff.md list their exact test ids, the reason (/tmp/.env owned by another user), and the counts with and without them; do not change those tests or touch /tmp/.env.
