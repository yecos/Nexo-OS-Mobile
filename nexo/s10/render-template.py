#!/usr/bin/env python3
"""Render the exported QML template using a locally generated catalog."""
import argparse
import json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('catalog',type=Path)
p.add_argument('output',type=Path)
args=p.parse_args()
template=Path(__file__).with_name('shell.qml.in').read_text()
assert template.count('INITIAL_DATA')==1
data=json.loads(args.catalog.read_text())
if not isinstance(data.get('apps'),list) or not isinstance(data.get('palette'),dict):
    raise ValueError('Invalid catalog')
args.output.write_text(template.replace('INITIAL_DATA',json.dumps(data,ensure_ascii=True)))
