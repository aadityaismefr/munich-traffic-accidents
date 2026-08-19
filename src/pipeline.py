"""One command: fetch -> clean -> analyse -> charts in output/.

    python -m src.pipeline
"""
from __future__ import annotations

import json

from .analyze import run
from .clean import clean, load_raw
from .fetch import fetch


def main() -> int:
    path = fetch()
    tidy = clean(load_raw(path))
    print(f"{len(tidy):,} tidy monthly rows, "
          f"{tidy['date'].min():%Y-%m} to {tidy['date'].max():%Y-%m}")
    result = run(tidy)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print("\ncharts written to output/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
