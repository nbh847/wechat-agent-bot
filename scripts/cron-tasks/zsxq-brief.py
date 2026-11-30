#!/usr/bin/env python3
"""Compatibility entry point; the Knowledge Planet Skill owns the job."""

from __future__ import annotations

import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SKILL_RUNNER = ROOT / "personal" / "skills" / "zsxq-raw-brief" / "scripts" / "run.py"

if not SKILL_RUNNER.is_file():
    print("Knowledge Planet raw brief Skill runner is unavailable", file=sys.stderr)
    raise SystemExit(1)

os.execv(sys.executable, [sys.executable, str(SKILL_RUNNER), *sys.argv[1:]])
