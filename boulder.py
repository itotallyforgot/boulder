#!/usr/bin/env python3
"""Boulder: a job search you can run like a system. Usage: python3 boulder.py --help"""
import sys

from boulder.cli import main

if __name__ == "__main__":
    sys.exit(main())
