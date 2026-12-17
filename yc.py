#!/usr/bin/env python3
"""Изолированный yc CLI-профиль для ключа текущего Terraform-проекта."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import yaml

base=Path(__file__).resolve().parent
settings=json.loads((base/'settings.auto.tfvars.json').read_text())
key_path=Path(settings['service_account_key_file'])
profile={'current':'homework15','profiles':{'homework15':{
    'cloud-id':settings['cloud_id'],'folder-id':settings['folder_id'],
    'compute-default-zone':settings['zone'],'service-account-key':json.loads(key_path.read_text())}}}
with tempfile.NamedTemporaryFile(mode='w',suffix='.yaml',prefix='yc-',dir=base/'.local',delete=False) as stream:
    temporary=Path(stream.name)
    yaml.safe_dump(profile,stream)
try:
    result=subprocess.run(['/home/strelnikovam/yandex-cloud/bin/yc','--config',str(temporary),*sys.argv[1:]],cwd=base)
finally:
    temporary.unlink(missing_ok=True)
raise SystemExit(result.returncode)
