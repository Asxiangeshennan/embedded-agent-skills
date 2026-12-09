#!/usr/bin/env python3
"""Smoke test for the embedded skill set.

Runs every skill CLI with ``--help``. This catches:
  - missing shared modules (tool_config / profile_store / idf_env)
  - syntax / import errors
  - argparse conflicts (e.g. duplicate --profile)

Usage:
    python scripts/check_skills.py [-v]
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SCRIPTS = [
    "build-cmake/scripts/cmake_builder.py",
    "build-iar/scripts/iar_builder.py",
    "build-idf/scripts/idf_builder.py",
    "build-keil/scripts/keil_builder.py",
    "build-makefile/scripts/makefile_builder.py",
    "build-platformio/scripts/platformio_builder.py",
    "flash-idf/scripts/idf_flasher.py",
    "flash-jlink/scripts/jlink_flasher.py",
    "flash-keil/scripts/keil_flasher.py",
    "flash-openocd/scripts/openocd_flasher.py",
    "flash-platformio/scripts/pio_flasher.py",
    "debug-gdb-openocd/scripts/gdb_debugger.py",
    "debug-jlink/scripts/jlink_debugger.py",
    "memory-analysis/scripts/memory_analyzer.py",
    "rtos-debug/scripts/rtos_debugger.py",
    "static-analysis/scripts/static_analyzer.py",
]


def main() -> int:
    verbose = "-v" in sys.argv or "--verbose" in sys.argv
    failures: list[tuple[str, str]] = []

    for rel in SCRIPTS:
        path = ROOT / rel
        if not path.is_file():
            failures.append((rel, "file missing"))
            print(f"FAIL {rel} (missing)")
            continue
        try:
            result = subprocess.run(
                [sys.executable, str(path), "--help"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            failures.append((rel, "timeout"))
            print(f"FAIL {rel} (timeout)")
            continue

        if result.returncode == 0:
            print(f"OK   {rel}")
        else:
            output = (result.stderr or result.stdout).strip().splitlines()
            detail = output[-1] if output else f"exit {result.returncode}"
            failures.append((rel, detail))
            print(f"FAIL {rel} ({result.returncode})")
            if verbose:
                print("\n".join(output[-15:]))

    print()
    if failures:
        print(f"{len(failures)} / {len(SCRIPTS)} failed")
        for rel, detail in failures:
            print(f"  - {rel}: {detail}")
        return 1
    print(f"all {len(SCRIPTS)} skills OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
