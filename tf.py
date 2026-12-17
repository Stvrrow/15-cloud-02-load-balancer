#!/usr/bin/env python3
"""Запуск Terraform с краткоживущим IAM-токеном из авторизованного yc CLI."""
import os
import json
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
environment = os.environ.copy()
settings_path=base/'settings.auto.tfvars.json'
settings=json.loads(settings_path.read_text()) if settings_path.exists() else {}
key_file=settings.get('service_account_key_file') or environment.get('YC_SERVICE_ACCOUNT_KEY_FILE')
if key_file:
    environment['YC_SERVICE_ACCOUNT_KEY_FILE']=str(Path(key_file).expanduser())
    environment.pop('YC_TOKEN',None)
if not environment.get('YC_SERVICE_ACCOUNT_KEY_FILE'):
    result = subprocess.run(['/home/strelnikovam/yandex-cloud/bin/yc','iam','create-token'],
                            capture_output=True,text=True,timeout=30)
    if result.returncode:
        raise SystemExit(result.stderr)
    token=result.stdout.strip()
    if not token:
        raise SystemExit('yc did not return an IAM token')
    environment['YC_TOKEN']=token
environment['TF_IN_AUTOMATION']='1'
result=subprocess.run(['terraform',*sys.argv[1:]],cwd=base,env=environment)
raise SystemExit(result.returncode)
