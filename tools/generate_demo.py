#!/usr/bin/env python3
"""Regenerate data/demo_snapshots.json (seeded => byte-identical every run)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import demo_data

out = Path(__file__).resolve().parent.parent / "data" / "demo_snapshots.json"
out.write_text(json.dumps(demo_data.generate(), indent=1) + "\n")
print(f"wrote {out} (SYNTHETIC demo data)")
