"""Download the monthly road-accident statistics published by the City of Munich.

Source: opendata.muenchen.de - "Monatszahlen Verkehrsunfälle", published by
Landeshauptstadt München, Kreisverwaltungsreferat.
Licence: Datenlizenz Deutschland - Namensnennung - Version 2.0
"""

from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

DATA_URL = (
    "https://opendata.muenchen.de/dataset/5e73a82b-7cfb-40cc-9b30-45fe5a3fa24e"
    "/resource/40094bd6-f82d-4979-949b-26c8dc00b9a7/download/verkehrsunfaelle.csv"
)

RAW_PATH = Path(__file__).resolve().parents[1] / "data" / "verkehrsunfaelle.csv"


def fetch(url: str = DATA_URL, dest: Path = RAW_PATH, force: bool = False) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        print(f"using cached {dest} ({dest.stat().st_size:,} bytes)")
        return dest

    print(f"downloading {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "munich-traffic-analysis/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        payload = r.read()
    dest.write_bytes(payload)
    print(f"wrote {dest} ({len(payload):,} bytes)")
    return dest


if __name__ == "__main__":
    try:
        fetch(force="--force" in sys.argv)
    except Exception as exc:                       # noqa: BLE001
        print(f"download failed: {exc}", file=sys.stderr)
        print("The portal occasionally moves resource IDs. If this 404s, look up\n"
              "the current CSV link at https://opendata.muenchen.de/dataset/"
              "monatszahlen-verkehrsunfaelle and update DATA_URL.", file=sys.stderr)
        raise SystemExit(1)
