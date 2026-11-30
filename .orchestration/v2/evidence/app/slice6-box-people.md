# Slice 6 on the real box: /api/box telemetry and people

2026-11-30T18:30:09Z, v2/app at da8c2a6, `tacit serve --port 18711` (scratch home), models read-only.

```
$ curl /api/box  (host, host_load, devices, per chip served_by + serve_command)
host: <box>
host_load: {'cpu_pct': 72.0, 'ram_pct': 44.3, 'ram_gb': 249.3, 'cpus': 16}
device {'index': 0, 'board_type': 'p300c', 'temperature_c': 44.253, 'power_w': None, 'aiclk_mhz': 1350, 'voltage_v': None, 'source': 'sysfs'}
device {'index': 1, 'board_type': 'p300c', 'temperature_c': 47.714, 'power_w': None, 'aiclk_mhz': 1350, 'voltage_v': None, 'source': 'sysfs'}
device {'index': 2, 'board_type': 'p300c', 'temperature_c': 43.356, 'power_w': None, 'aiclk_mhz': 1350, 'voltage_v': None, 'source': 'sysfs'}
device {'index': 3, 'board_type': 'p300c', 'temperature_c': 45.663, 'power_w': 31.0, 'aiclk_mhz': 1350, 'voltage_v': 0.819, 'source': 'sysfs'}
chip 0 ok | {'bundle': 'tacit/cohost-vision', 'container': 'tt-model-cohost-vision-p150', 'started_by_tacit': False} | tt serve /home/jashan/.cache/tacit-v2-app/up-home/build/cohost-vision/tt_kernel_manifest.json --device-id 0 --port 21000 --profile p150 --detach 
chip 1 ok | {'bundle': 'jashansinghTT/cohost-speech-blackhole', 'container': 'tt-model-cohost-speech-blackhole-p150', 'started_by_tacit': False} | tt serve jashansinghTT/cohost-speech-blackhole --device-id 1 --port 21010 --profile p150 --detach 
chip 2 ok | {'bundle': 'jashansinghTT/gpt-oss-20b-blackhole-fast', 'container': 'tt-model-gpt-oss-20b-blackhole-fast-p150', 'started_by_tacit': False} | tt serve jashansinghTT/gpt-oss-20b-blackhole-fast --device-id 2 --port 21020 --profile p150 --detach 
chip 3 down | {'bundle': 'changh95/GR00T-N1.7-3B-p150', 'container': 'tt-model-gr00t-n1.7-3b-p150-default', 'started_by_tacit': False} | tt serve changh95/GR00T-N1.7-3B-p150 --device-id 3 --port 21030 --detach | optional

$ POST /api/skills {source: live, expert: Ana Silva} -> sk_29f8aa7a
expert: {'id': 'x_anasilva', 'name': 'Ana Silva', 'title': ''} | consent: {'motion_data': False, 'video': False, 'by': None, 'at': None}
$ tacit skill consent sk_29f8aa7a
sk_29f8aa7a: motion data consent given by Ana Silva at 2026-11-30T18:30:10Z
```
