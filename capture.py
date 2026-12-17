#!/usr/bin/env python3
"""Живые команды для настоящих снимков терминала."""
from pathlib import Path
import json
import shlex
import subprocess
import sys

base = Path(__file__).resolve().parent
stage = sys.argv[1]
outputs = json.loads((base / '.local/outputs.json').read_text())
v = {k: item['value'] for k, item in outputs.items()}
if stage == '01-storage':
    commands = [['terraform', 'validate', '-no-color'], ['python3', 'verify.py', 'storage']]
elif stage == '02-group':
    commands = [['python3', 'yc.py', 'compute', 'instance-group', 'list-instances', v['instance_group_id'], '--format', 'text'], ['python3', 'verify.py', 'lamp']]
elif stage == '03-balancer':
    commands = [['python3', 'yc.py', 'load-balancer', 'network-load-balancer', 'list', '--format', 'text'], ['python3', 'verify.py', 'status'], ['python3', 'verify.py', 'traffic']]
elif stage == '05-failover':
    commands = [['python3', 'failover.py']]
elif stage == '06-recovery':
    commands = [['python3', 'yc.py', 'compute', 'instance-group', 'list-instances', v['instance_group_id'], '--format', 'text'], ['python3', 'verify.py', 'status'], ['env', 'HTTP_INTERFACE=wlp13s0', 'python3', 'verify.py', 'traffic'], ['python3', 'tf.py', 'plan', '-detailed-exitcode', '-no-color']]
else:
    raise SystemExit('Unknown stage')
output = []
for command in commands:
    prompt = '$ ' + shlex.join(command)
    print(prompt, flush=True)
    if stage == '05-failover':
        process = subprocess.Popen(command, cwd=base, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = []
        for line in process.stdout:
            print(line, end='', flush=True)
            lines.append(line)
        code = process.wait()
        text = ''.join(lines)
    else:
        result = subprocess.run(command, cwd=base, capture_output=True, text=True, timeout=180)
        text, code = result.stdout + result.stderr, result.returncode
        print(text, flush=True)
    output.append(prompt + '\n' + text)
    (base / 'evidence' / (stage + '.txt')).write_text('\n'.join(output))
    if code:
        raise SystemExit(code)
