from __future__ import annotations

import argparse
import json

from . import analytics
from .config import get_settings
from .seed import build_demo
from .store import Store


def _print_json(value: object) -> None:
    print(json.dumps(value, indent=2, default=str))


def main() -> None:
    parser = argparse.ArgumentParser(prog="wellloop", description="WellLoop CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("seed", help="build the synthetic demo store")

    demo = sub.add_parser("demo", help="print the demo insight and experiment result")
    demo.add_argument("--json", action="store_true")

    serve = sub.add_parser("serve", help="run the local web app")
    serve.add_argument("--host")
    serve.add_argument("--port", type=int)

    args = parser.parse_args()
    settings = get_settings()

    if args.command == "seed":
        data = build_demo(settings.db_path, person_id=settings.person_id)
        print(f"Built {settings.db_path} ({len(data.days)} days)")
        return

    if args.command == "demo":
        store = Store(settings.db_path)
        try:
            insight = analytics.association(store._conn, settings.person_id, window_days=90)
            result = analytics.evaluate_experiment(store._conn, "exp-caffeine-2pm", persist=False)
            if args.json:
                _print_json({"insight": insight, "experiment": result})
            else:
                print("INSIGHT")
                print(insight["summary"])
                print()
                print("EXPERIMENT")
                print(result["summary"])
        finally:
            store.close()
        return

    if args.command == "serve":
        import uvicorn

        uvicorn.run(
            "wellloop.api:app",
            host=args.host or settings.api_host,
            port=args.port or settings.api_port,
            reload=False,
        )


if __name__ == "__main__":
    main()
