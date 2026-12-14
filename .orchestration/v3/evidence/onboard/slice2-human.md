# onboard slice 2: human pass after core's one home (U4, U5; v3 D38, D40, D41, D44)

Branch `v3/onboard` **324777b** = main 15b5f50 (core round 2 merged) + one commit. Run `s2-human.sh` → `s2-human.txt`,
19:35:51-19:38:30Z, from a fresh `bash -l` with **no `TT_ROBOTICS_*` variable** (the script prints the count: 0),
through the team's tt (`tt robotics …`, the forwarder) pointed at this branch by tt's own tool override. This shell came
in over SSH. Lead told at 19:35Z before and 19:43Z after. Nothing was served, started or stopped.

From a checkout, the home is the checkout, so the app on :8710 (the release, `~/.tt-robotics`) is "another home's";
for an installed `tt robotics` it is this home's and the screen shows only its address.

| Point | Result |
|---|---|
| First screen names the app that answers, with the ssh line over SSH (lead's note, 19:25Z) | **PASS**: `http://127.0.0.1:8710`, then core's own sentence `TT-Robotics 2.1.0b1 from ~/.tt-robotics, not this home's (~/tacit-wt/v3-onboard); \`tt robotics ui --replace\` replaces it`, then `From your laptop: ssh -L 8710:127.0.0.1:8710 <user>@<box>, then open http://127.0.0.1:8710`; without SSH_CONNECTION the same minus the ssh line. 0.64 s |
| `--json` | **PASS**: `app` = `{running: true, url, version 2.1.0b1, home ~/.tt-robotics, this_home: false, command: "tt robotics ui --replace"}` (status's command kept, c8bb2d0), `ssh` set, `old_home: null`, `commands.home = "tt robotics home"` |
| D44: `tt robotics home` named only when an old home exists | **PASS** by test (`test_an_old_home_is_named_with_the_home_command_only_when_it_is_here`: line 2 of the screen `An old home, …/.tacit, is here and is not read: tt robotics home says how to move it in`, `old_home` in JSON, nothing when absent, not repeated on stderr). NOT RUN on the box: there is no old home here since core's migration (19:04Z, `~/.tacit-backup-20261214T190420Z`), and a checkout run never reads the default home. On the box: `old_home: null` and no line, as it should be |
| `ui` ends with the address line and starts no second app | **PASS**: `! app http://127.0.0.1:8710 answers: … not this home's …`, the URL on stdout, the ssh line over SSH (none without); no app on 8711-8729 afterwards |
| `demo up` ends with the address line and Next, starts nothing | **PASS** (run only after the script checked every reference member ready): `recipe default · 4 groups vision ready, speech ready, llm ready, gr00t blocked`, the other-home line, `The reference app is already running: http://127.0.0.1:8710`, about + licences, the ssh line, `Next: tt robotics demo ingest VIDEO` (a checkout's home has no sample videos; an installed home names `~/.tt-robotics/data/samples/vase.mp4`, test `test_demo_up_ends_with_the_ssh_line_and_the_first_step`) |
| `demo ingest VIDEO` on the app a person reaches, no variable | **PASS**: `tt robotics demo ingest ~/.tt-robotics/data/samples/vase.mp4 --title "QA onboard: vase r2 (demo ingest)" --expert "Onboard QA" --consent` → `Skill sk_86b46c3b is ready: http://127.0.0.1:8710/skills/sk_86b46c3b` (1 min 14 s), `Next: tt robotics demo run sk_86b46c3b --preset quick` |
| `demo run SKILL` from the Next line | **PASS**: pasted as printed → the whole pipeline, its own `Next: … export · … deploy`, the evaluation table (`test-id 50 38 (76%) 62.6-85.7`), 1 min 21 s, exit 0 |
| `demo open` | **PASS**: `http://127.0.0.1:8710`, `TT-Robotics 2.1.0b1 · home /home/…/.tt-robotics`, the ssh line |

The skill is titled `QA …`, which the app's default lists leave out; it is in `~/.tt-robotics`.

Note for publishing: `s2-human.txt` shows this box's and the SSH client's internal addresses (the ssh line's point).
