#!/usr/bin/env python3
"""Audit the anonymous prompt-and-data release before publication."""

from __future__ import annotations

import gzip
import json
import re
from pathlib import Path
from typing import Any, Iterable

from prepare_release_data import assert_safe, sha256_file


ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT / "data"
PROMPT_PATH = ROOT / "prompts" / "final_prompt_templates.md"
TEST_KEYS = {
    "schema_version",
    "id",
    "knowledge_points",
    "target_bloom",
    "split",
    "within_level_index",
}
FORBIDDEN_PROMPT_TERMS = {
    "rationale",
    "knowledge_points_correctness",
    "common_errors_correctness",
}


def records(path: Path) -> Iterable[dict[str, Any]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_no}: expected an object")
            yield value


def main() -> int:
    manifest = json.loads((DATA_ROOT / "release_manifest.json").read_text(encoding="utf-8"))
    report: dict[str, Any] = {"files": {}, "prompt_templates": 0}
    for relative_path, metadata in manifest["files"].items():
        path = ROOT / relative_path
        if not path.is_file():
            raise FileNotFoundError(path)
        if sha256_file(path) != metadata["sha256"]:
            raise ValueError(f"checksum mismatch: {relative_path}")
        count = 0
        identifiers: set[str] = set()
        minimum_margin: float | None = None
        for row in records(path):
            assert_safe(row)
            count += 1
            identifier = str(row.get("id") or "")
            if not identifier or identifier in identifiers:
                raise ValueError(f"missing/duplicate id in {relative_path}")
            identifiers.add(identifier)
            if "/test/" in relative_path:
                if set(row) != TEST_KEYS:
                    raise ValueError(f"unexpected test fields in {relative_path}")
                knowledge_points = row.get("knowledge_points")
            else:
                released_input = row.get("input") or {}
                knowledge_points = (
                    released_input.get("knowledge_points")
                    if isinstance(released_input, dict)
                    else None
                )
            if not isinstance(knowledge_points, list) or not knowledge_points or not all(
                isinstance(point, str) and point.strip() for point in knowledge_points
            ):
                raise ValueError(f"invalid knowledge_points in {relative_path}")
            if row.get("task") == "preference_optimization":
                margin = float((row.get("preference") or {}).get("score_margin") or 0.0)
                minimum_margin = margin if minimum_margin is None else min(minimum_margin, margin)
                if margin < 0.4 - 1e-9:
                    raise ValueError(f"DPO margin below 0.4 in {relative_path}")
        if count != metadata["rows"]:
            raise ValueError(f"row-count mismatch: {relative_path}")
        report["files"][relative_path] = {
            "rows": count,
            "sha256_verified": True,
            "minimum_dpo_margin": minimum_margin,
        }

    prompt_text = PROMPT_PATH.read_text(encoding="utf-8")
    lowered = prompt_text.casefold()
    for term in FORBIDDEN_PROMPT_TERMS:
        if term.casefold() in lowered:
            raise ValueError(f"obsolete prompt term remains: {term}")
    assert_safe(prompt_text, "final_prompt_templates")
    prompt_bodies = re.findall(r"```text\n(.*?)\n```", prompt_text, flags=re.DOTALL)
    if any(not re.search(r"[\u4e00-\u9fff]", body) for body in prompt_bodies):
        raise ValueError("every released prompt template must be Chinese")
    report["prompt_templates"] = len(prompt_bodies)
    if report["prompt_templates"] != 16:
        raise ValueError("expected exactly 16 final prompt templates")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
