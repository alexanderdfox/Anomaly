#!/usr/bin/env python3
"""Compatibility wrapper for the packaged app."""

from security_automata_app.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
