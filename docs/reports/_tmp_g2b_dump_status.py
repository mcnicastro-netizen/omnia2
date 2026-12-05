#!/usr/bin/env python3
import json
from pathlib import Path

d = json.loads(Path("/tmp/g2b-rail/status.json").read_text(encoding="utf-8"))
print(json.dumps(d, indent=2, default=str)[:12000])
