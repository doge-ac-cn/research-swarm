#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deprecated compatibility wrapper for scripts/integrity_check.py.

The old style gate (number budgets, precision tiers, term lists, em-dash density)
was retired: readability is judged by a target-journal reader (MS2-R), not by
rules. Old flags (`--partial`, `--config style_gate.json`) are still accepted by
integrity_check.py; the old style keys in the config are ignored.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "integrity_check.py")


def main():
    sys.stderr.write(
        "[note] style_gate.py is deprecated; running integrity_check.py (deterministic checks only)\n"
    )
    os.execv(sys.executable, [sys.executable, TARGET] + sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
