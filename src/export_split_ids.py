#!/usr/bin/env python3
"""Export non-content evaluation identifiers from JSONL split files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    splits: dict[str, list[str]] = {}
    seen: set[str] = set()
    for path in args.inputs:
        identifiers: list[str] = []
        with path.open("r", encoding="utf-8-sig") as handle:
            for line_no, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                record = json.loads(line)
                identifier = str(record.get("id") or record.get("source_id") or "").strip()
                if not identifier:
                    raise ValueError(f"{path}:{line_no}: missing id/source_id")
                if identifier in seen:
                    raise ValueError(f"identifier occurs in multiple splits: {identifier}")
                identifiers.append(identifier)
                seen.add(identifier)
        splits[path.stem] = identifiers

    payload = {
        "split_count": len(splits),
        "total_identifiers": sum(map(len, splits.values())),
        "splits": splits,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
