"""Command line: python -m wetter collect | evaluate"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .config import load_config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wetter", description=__doc__)
    parser.add_argument("--config", default="config.json", type=Path)
    parser.add_argument("--data-dir", default="data", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("collect", help="fetch forecasts and measurements and store them")
    sub.add_parser("evaluate", help="compare stored forecasts with measurements")
    build_parser = sub.add_parser("build", help="write weather.json for every place")
    build_parser.add_argument("--out", default="live", type=Path, help="output folder (default: live)")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config(args.config)

    if args.command == "collect":
        from .collect import collect

        result = collect(config, args.data_dir)
        print(f"Stored {result.forecast_rows} forecast rows and {result.observation_rows} new observation rows.")
        for error in result.errors:
            print(f"PROBLEM: {error}", file=sys.stderr)
        return 0 if result.ok else 1

    if args.command == "evaluate":
        from .evaluate import run

        _, markdown = run(config, args.data_dir)
        print(markdown)
        return 0

    if args.command == "build":
        from .build import build_all

        result = build_all(config, args.data_dir, args.out)
        print(f"Wrote weather.json for: {', '.join(result.places)}")
        for problem in result.problems:
            print(f"HINWEIS: {problem}", file=sys.stderr)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
