#!/usr/bin/env python3
"""Repo entrypoint for the Minecraft lab harness."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "projects" / "mc-harness" / "src"))

from mc_harness.cli import main

raise SystemExit(main())
