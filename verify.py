#!/usr/bin/env python3
"""Проверки реального бакета, LAMP-группы и сетевого балансировщика."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

BASE = Path(__file__).resolve().parent


def outputs():
    path = BASE / '.local/outputs.json'
    if not path.exists():
        p = subprocess.run(['python3', 'tf.py', 'output', '-json'], cwd=BASE,
                           text=True, capture_output=True, check=True)
        path.write_text(p.stdout)
    return {k: v['value'] for k, v in json.loads(path.read_text()).items()}


def yc(*args):
    p = subprocess.run(['python3', 'yc.py', *args, '--format', 'json'], cwd=BASE,
                       text=True, capture_output=True, timeout=60)
    if p.returncode:
        raise RuntimeError(p.stderr)
    return json.loads(p.stdout)


def group_instances(out):
    return yc('compute', 'instance-group', 'list-instances', out['instance_group_id'])


def target_states(out):
    return yc('load-balancer', 'network-load-balancer', 'target-states',
              out['load_balancer_id'], '--target-group-id', out['target_group_id'])


def request(url, timeout=5):
    with tempfile.TemporaryDirectory(dir=BASE / '.local') as d:
        header, body = Path(d) / 'headers', Path(d) / 'body'
        start = time.monotonic()
        p = subprocess.run(['curl', '--noproxy', '*', '-sS', '--connect-timeout', '3',
                            '--max-time', str(timeout), '-D', str(header), '-o', str(body),
                            '-w', '%{http_code}', *(['--interface', os.environ['HTTP_INTERFACE']] if os.environ.get('HTTP_INTERFACE') else []), url], capture_output=True, text=True)
        headers = header.read_text(errors='replace') if header.exists() else ''
        data = body.read_bytes() if body.exists() else b''
        backend = re.search(r'^X-Backend:\s*(\S+)', headers, re.MULTILINE | re.IGNORECASE)
        record = {'time': time.time(), 'http': p.stdout.strip(), 'curl_exit': p.returncode,
                  'backend': backend.group(1).strip() if backend else None,
                  'elapsed': round(time.monotonic() - start, 3),
                  'interface': os.environ.get('HTTP_INTERFACE', 'default')}
        return record, data, headers


def status(out, filename='status.json'):
    instances, states = group_instances(out), target_states(out)
    result = {'instances': instances, 'targets': states}
    (BASE / 'evidence' / filename).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    for vm in instances:
        print(vm.get('instance_id'), vm.get('name'), vm.get('status'), flush=True)
    print('Network Load Balancer health:', json.dumps(states, ensure_ascii=False), flush=True)
    return result


def traffic(out, count=30, filename='traffic.json'):
    records = []
    url = 'http://' + out['load_balancer_ip'] + '/'
    for _ in range(count):
        record, body, _ = request(url)
        record['picture_link_present'] = out['picture_url'].encode() in body
        records.append(record)
    (BASE / 'evidence' / filename).write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n')
    counts = Counter(r['backend'] for r in records if r['http'] == '200')
    failed = [r for r in records if r['http'] != '200' or r['curl_exit'] != 0]
    print('URL:', url)
    print('Client interface:', os.environ.get('HTTP_INTERFACE', 'default'))
    print('Requests:', len(records), 'HTTP 200:', len(records)-len(failed), 'Failures:', len(failed))
    print('Backend responses:', json.dumps(dict(counts), ensure_ascii=False))
    print('All pages reference the bucket picture:', all(r['picture_link_present'] for r in records))
    assert not failed, failed
    assert all(r['picture_link_present'] for r in records)
    assert len(counts) == 3, counts
    return records


def storage(out):
    record, data, headers = request(out['picture_url'], timeout=20)
    expected = hashlib.sha256((BASE / 'assets/koala.png').read_bytes()).hexdigest()
    actual = hashlib.sha256(data).hexdigest()
    result = {'url': out['picture_url'], 'http': record['http'], 'size': len(data),
              'sha256_local': expected, 'sha256_downloaded': actual,
              'identical': expected == actual}
    (BASE / 'evidence/storage.json').write_text(json.dumps(result, indent=2) + '\n')
    print('Anonymous GET:', out['picture_url'])
    print('\n'.join(line for line in headers.splitlines() if line.lower().startswith(('http/', 'content-type:', 'content-length:'))))
    print('Local SHA256:     ', expected)
    print('Downloaded SHA256:', actual)
    print('Image unchanged:', result['identical'])
    assert record['http'] == '200' and expected == actual


def lamp(out):
    instances = group_instances(out)
    for vm in instances:
        info = yc('compute', 'instance', 'get', vm['instance_id'])
        ip = info['network_interfaces'][0]['primary_v4_address']['one_to_one_nat']['address']
        command = 'hostname; systemctl is-active apache2 mysql; php -v | head -1; mysql --version; curl -fsS http://127.0.0.1/health'
        p = subprocess.run(['ssh', '-i', str(BASE / '.local/ssh/id_ed25519'),
                            '-o', 'IdentitiesOnly=yes', '-o', 'StrictHostKeyChecking=accept-new',
                            '-o', 'UserKnownHostsFile=' + str(BASE / '.local/ssh/known_hosts'),
                            '-o', 'ConnectTimeout=7', '-o', 'LogLevel=ERROR', 'ubuntu@' + ip,
                            command], text=True, capture_output=True, timeout=25)
        print('VM:', vm['instance_id'], ip)
        print(p.stdout, end='')
        assert p.returncode == 0, p.stderr
        assert p.stdout.splitlines().count('active') == 2, p.stdout
        assert 'PHP ' in p.stdout and 'mysql ' in p.stdout


if __name__ == '__main__':
    out = outputs()
    mode = sys.argv[1]
    if mode == 'storage': storage(out)
    elif mode == 'status': status(out)
    elif mode == 'traffic': traffic(out)
    elif mode == 'lamp': lamp(out)
    else: raise SystemExit('Unknown verification mode')
