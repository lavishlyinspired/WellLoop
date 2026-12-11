"""Verify that the committed demo store matches a fresh build of the seed.

Relate's file bytes are not stable because internal Parquet segments get random
names, so this compares the canonical graph fingerprint instead. Exit code 0
means the committed store's content is reproducible.

    python scripts/verify_sample.py
    python scripts/verify_sample.py --expected /tmp/copy.rl
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from wellloop.canonical import graph_fingerprint  # noqa: E402
from wellloop.seed import build_demo  # noqa: E402
from wellloop.store import connect  # noqa: E402


def fingerprint(path: Path) -> dict:
    conn = connect(path)
    try:
        return graph_fingerprint(conn)
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", type=Path, default=ROOT / "examples" / "demo.rl")
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if not args.expected.exists():
        raise SystemExit(f"store not found: {args.expected}")

    with tempfile.TemporaryDirectory(prefix="wellloop-verify-") as tmp:
        built_path = Path(tmp) / "demo.rl"
        build_demo(built_path, days=args.days, seed=args.seed, reset=True)
        expected = fingerprint(args.expected)
        built = fingerprint(built_path)

    same = expected["sha256"] == built["sha256"]
    print(f"committed: {expected['sha256']}  ({expected['nodes']} nodes, {expected['relationships']} relationships)")
    print(f"rebuilt:   {built['sha256']}  ({built['nodes']} nodes, {built['relationships']} relationships)")

    if same:
        print("OK: the committed store is content-reproducible from the seed.")
        return 0

    print("MISMATCH: the committed store differs from a fresh build.")
    expected_labels = expected["labels"]
    built_labels = built["labels"]
    for label in sorted(set(expected_labels) | set(built_labels)):
        if expected_labels.get(label) != built_labels.get(label):
            print(f"  {label}: committed={expected_labels.get(label)} rebuilt={built_labels.get(label)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
