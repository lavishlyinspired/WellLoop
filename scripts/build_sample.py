from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wellloop.config import get_settings  # noqa: E402
from wellloop.seed import build_demo  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the synthetic WellLoop demo store")
    parser.add_argument("--reset", action="store_true", default=True, help="replace the store")
    parser.add_argument("--no-reset", dest="reset", action="store_false")
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    settings = get_settings()
    data = build_demo(
        settings.db_path,
        person_id=settings.person_id,
        days=args.days,
        seed=args.seed,
        reset=args.reset,
    )
    print(f"Built {settings.db_path}")
    print(
        f"  days={len(data.days)} sleeps={len(data.sleeps)} moods={len(data.moods)} "
        f"habits={len(data.habits)} checkins={len(data.checkins)}"
    )


if __name__ == "__main__":
    main()
