#!/usr/bin/env python3
"""Launcher for the bundled Codex insights report generator."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path


def main() -> None:
    target = Path(__file__).with_name("codex_insights.py")
    if not target.exists():
        raise SystemExit(f"Missing insights generator: {target}")

    sys.argv[0] = str(target)
    runpy.run_path(str(target), run_name="__main__")


if __name__ == "__main__":
    main()

