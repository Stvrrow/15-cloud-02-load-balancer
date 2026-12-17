#!/usr/bin/env python3
"""Удаление одной настоящей ВМ с измерением доступности и восстановления группы."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import json
import threading
import time
from verify import BASE, outputs, yc, group_instances, target_states, request, traffic

out = outputs()
initial = group_instances(out)
assert len(initial) == 3 and all(x['status'] == 'RUNNING_ACTUAL' for x in initial), initial
initial_ids = {x['instance_id'] for x in initial}
victim = initial[0]
samples = []
stop = threading.Event()
url = 'http://' + out['load_balancer_ip'] + '/'


def sample():
    with (BASE / 'evidence/failover-requests.jsonl').open('w') as stream:
        while not stop.is_set():
            record, body, _ = request(url, timeout=5)
            record['picture_link_present'] = out['picture_url'].encode() in body
            samples.append(record)
            stream.write(json.dumps(record) + '\n')
            stream.flush()
            stop.wait(0.5)


worker = threading.Thread(target=sample, daemon=True)
worker.start()
started = time.monotonic()
result = {}
try:
    time.sleep(2)
    print('Initial instance IDs:', ', '.join(sorted(initial_ids)), flush=True)
    print('Deleted instance:', victim['instance_id'], victim['name'], flush=True)
    print('$ yc compute instance-group delete-instances ' + out['instance_group_id'] +
          ' --instance-ids ' + victim['instance_id'] + ' --create-another --async', flush=True)
    operation = yc('compute', 'instance-group', 'delete-instances', out['instance_group_id'],
                   '--instance-ids', victim['instance_id'], '--create-another', '--async')
    print('Deletion operation:', operation.get('id'), flush=True)
    previous = None
    recovered = None
    while time.monotonic() - started < 600:
        current = group_instances(out)
        state = [(x.get('instance_id', '-'), x['status']) for x in current]
        if state != previous:
            print('Group:', '; '.join(i + ' ' + s for i, s in state), flush=True)
            previous = state
        ids = {x.get('instance_id') for x in current}
        if len(current) == 3 and victim['instance_id'] not in ids and len(ids-initial_ids) == 1 and all(x['status'] == 'RUNNING_ACTUAL' for x in current):
            health = target_states(out)
            entries = health if isinstance(health, list) else health.get('target_states', health.get('targets', []))
            if len(entries) == 3 and all(x['status'] == 'HEALTHY' for x in entries):
                recovered = current
                break
        time.sleep(5)
    assert recovered is not None, 'Three healthy instances were not restored within 600s'
    after = traffic(out, count=30, filename='traffic-after.json')
    result = {'completed_at': datetime.now(timezone.utc).isoformat(),
              'deleted_instance': {'id': victim['instance_id'], 'name': victim['name']},
              'initial_instance_ids': sorted(initial_ids),
              'final_instance_ids': sorted(x['instance_id'] for x in recovered),
              'new_instance_ids': sorted({x['instance_id'] for x in recovered}-initial_ids),
              'recovery_seconds': round(time.monotonic()-started, 1),
              'final_instances': recovered, 'target_health': target_states(out)}
finally:
    stop.set()
    worker.join(timeout=10)
    failed = [x for x in samples if x['http'] != '200' or x['curl_exit'] != 0]
    result.update({'monitor_requests': len(samples), 'monitor_http_200': len(samples)-len(failed),
                   'monitor_failures': len(failed),
                   'backend_responses': dict(Counter(x['backend'] for x in samples if x['http']=='200'))})
    (BASE / 'evidence/failover.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print('Monitoring:', result['monitor_requests'], 'requests;', result['monitor_http_200'],
          'HTTP 200;', result['monitor_failures'], 'failures', flush=True)
if recovered:
    print('Replacement instance:', ', '.join(result['new_instance_ids']), flush=True)
    print('Recovery time:', result['recovery_seconds'], 'seconds', flush=True)
    print('PASS: fixed size restored to 3; all 3 targets HEALTHY; page and picture links verified.', flush=True)
