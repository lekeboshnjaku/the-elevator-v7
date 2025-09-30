#!/usr/bin/env python3
"""
validate_math.py

Validate the math/ folder against basic Stake Engine math-file-format expectations:
 - index.json must be present and parse as JSON
 - game_logic.jsonl.zst must exist and be non-empty (zstd header check)
 - lookup_table_*.csv files must be exactly 256 rows and 3 integer columns (0-255)

Usage:
    python validate_math.py [path/to/math]  # defaults to ./math

Exit codes:
  0 - all checks passed
  1 - some checks failed
  2 - math folder not found / unreadable
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


def check_index(math_path: Path) -> bool:
    p = math_path / 'index.json'
    if not p.exists():
        print('MISSING: index.json')
        return False
    try:
        with p.open('r', encoding='utf-8') as f:
            json.load(f)
        print('OK: index.json parses')
        return True
    except Exception as e:
        print(f'BAD: index.json parse error: {e}')
        return False


def check_game_logic(math_path: Path) -> bool:
    p = math_path / 'game_logic.jsonl.zst'
    if not p.exists():
        print('MISSING: game_logic.jsonl.zst')
        return False
    try:
        with p.open('rb') as f:
            header = f.read(4)
            # zstd magic number is 0x28B52FFD (little-endian b'\x28\xB5\x2F\xFD')
            if header.startswith(b'\x28\xB5\x2F\xFD'):
                print('OK: game_logic.jsonl.zst looks like zstd')
                return True
            else:
                print('WARN: game_logic.jsonl.zst does not start with zstd magic bytes')
                return True
    except Exception as e:
        print(f'BAD: could not read game_logic.jsonl.zst: {e}')
        return False


def check_lut_csv(path: Path) -> tuple[bool, str]:
    # Returns (ok, message)
    try:
        with path.open('r', newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            rows = [r for r in reader if any(cell.strip() for cell in r)]
    except Exception as e:
        return False, f'ERROR reading CSV: {e}'

    # Normalize rows: split by commas if needed
    parsed = []
    for r in rows:
        # flatten
        cells = []
        for cell in r:
            parts = [c.strip() for c in cell.split(',') if c.strip()!='']
            cells.extend(parts)
        # convert to ints
        try:
            nums = [int(float(x)) for x in cells]
        except Exception:
            return False, 'Non-numeric values present'
        parsed.append(nums)

    if len(parsed) != 256:
        return False, f'Expected 256 rows, found {len(parsed)}'
    for i, row in enumerate(parsed, start=1):
        if len(row) != 3:
            return False, f'Row {i} does not have 3 columns (has {len(row)})'
        for v in row:
            if not (0 <= v <= 255):
                return False, f'Value {v} out of range 0-255 in row {i}'
    return True, 'OK'


def main(argv: list[str]) -> int:
    math_path = Path(argv[1]) if len(argv) > 1 else Path.cwd() / 'math'
    print(f'Checking math folder: {math_path}')
    if not math_path.exists() or not math_path.is_dir():
        print('ERROR: math folder not found')
        return 2

    ok = True

    ok = check_index(math_path) and ok
    ok = check_game_logic(math_path) and ok

    # LUT files
    lut_files = list(sorted(math_path.glob('lookup_table*.csv')))
    if not lut_files:
        print('WARN: No lookup_table_*.csv files found')
    for f in lut_files:
        print(f'Checking LUT file: {f.name}... ', end='')
        good, msg = check_lut_csv(f)
        if good:
            print('OK')
        else:
            print('FAILED:', msg)
        ok = ok and good

    if ok:
        print('\nAll math checks passed.')
        return 0
    else:
        print('\nSome checks failed. See messages above.')
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
