#!/usr/bin/env python3
"""Create prompt-free, rationale-free anonymous release datasets."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


BLOOM_LEVELS = ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]
NODE_FIELDS = (
    "bloom_level",
    "objective",
    "ability_requirement",
    "knowledge_points",
    "common_errors",
    "question",
    "reference_answer",
)
FORBIDDEN_KEYS = {
    "analysis",
    "api_key",
    "api_token",
    "authorization",
    "messages",
    "password",
    "rationale",
    "source",
}
SENSITIVE_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(
        r"\b[A-Za-z]:\\(?:Users|Program Files|Windows|ProgramData|Temp)(?:\\|$)",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b[A-Za-z]:\\[^\\\s]+\\(?:scripts|outputs|training|warmup|configs)(?:\\|$)",
        re.IGNORECASE,
    ),
    re.compile(r"/home/[A-Za-z0-9_.-]+/"),
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"https?://", re.IGNORECASE),
)


def read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSONL") from exc
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_no}: expected an object")
            yield value


def clean_text(value: Any) -> str:
    return " ".join(str(value or "").replace("\x00", "").split())


def clean_list(value: Any) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for item in value:
        text = clean_text(item)
        if text and text not in result:
            result.append(text)
    return result


def anonymous_id(prefix: str, value: Any) -> str:
    digest = hashlib.sha256(clean_text(value).encode("utf-8")).hexdigest()[:20]
    return f"{prefix}_{digest}"


def extract_request(content: str) -> dict[str, Any]:
    marker_position = max(content.rfind("教师需求："), content.rfind("Teacher requirements:"))
    tail = content[marker_position:] if marker_position >= 0 else content
    start = tail.find("{")
    if start < 0:
        raise ValueError("training prompt has no structured request object")
    request, _ = json.JSONDecoder().raw_decode(tail[start:])
    if not isinstance(request, dict):
        raise ValueError("structured request is not an object")
    return request


def training_input(row: dict[str, Any]) -> dict[str, str]:
    messages = row.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        raise ValueError("training row has no user/assistant message pair")
    request = extract_request(str(messages[0].get("content") or ""))
    goal_units = request.get("goal_units") or {}
    concepts = clean_list(goal_units.get("target_concepts"))
    if not concepts:
        raise ValueError("training row has no target concepts")
    target_bloom = clean_text(request.get("target_bloom") or row.get("bloom_level"))
    if target_bloom not in BLOOM_LEVELS:
        raise ValueError(f"invalid target Bloom level: {target_bloom!r}")
    return {
        "knowledge_unit": "；".join(concepts),
        "target_bloom": target_bloom,
    }


def clean_trajectory(raw: Any, expected_bloom: str) -> dict[str, Any]:
    value = json.loads(raw) if isinstance(raw, str) else raw
    if not isinstance(value, dict):
        raise ValueError("trajectory is not an object")
    target_bloom = clean_text(value.get("target_bloom") or expected_bloom)
    if target_bloom != expected_bloom:
        raise ValueError("trajectory target Bloom does not match input")
    raw_path = value.get("learning_objective_path")
    if not isinstance(raw_path, list) or not raw_path:
        raise ValueError("trajectory path is empty")
    nodes: list[dict[str, Any]] = []
    for raw_node in raw_path:
        if not isinstance(raw_node, dict):
            raise ValueError("trajectory node is not an object")
        node: dict[str, Any] = {}
        for field in NODE_FIELDS:
            field_value = raw_node.get(field)
            if field in {"knowledge_points", "common_errors"}:
                node[field] = clean_list(field_value)
            else:
                node[field] = clean_text(field_value)
        if node["bloom_level"] not in BLOOM_LEVELS:
            raise ValueError("trajectory contains an invalid Bloom level")
        if not all(node[field] for field in ("objective", "ability_requirement", "question", "reference_answer")):
            raise ValueError("trajectory contains an incomplete node")
        nodes.append(node)
    expected_path = BLOOM_LEVELS[: BLOOM_LEVELS.index(expected_bloom) + 1]
    actual_path = [node["bloom_level"] for node in nodes]
    if actual_path != expected_path:
        raise ValueError(f"non-canonical Bloom path: {actual_path!r}")
    return {"target_bloom": target_bloom, "learning_objective_path": nodes}


def release_sft(row: dict[str, Any]) -> dict[str, Any]:
    input_record = training_input(row)
    target = clean_trajectory(row["messages"][1].get("content"), input_record["target_bloom"])
    return {
        "schema_version": "1.0",
        "id": anonymous_id("sft", row.get("id")),
        "task": "supervised_fine_tuning",
        "input": input_record,
        "target": target,
        "quality": {
            "candidate_rank": int(row.get("candidate_rank") or 0),
            "score": float(row.get("score") or 0.0),
        },
    }


def release_dpo(row: dict[str, Any]) -> dict[str, Any]:
    input_record = training_input(row)
    chosen = clean_trajectory(row["messages"][1].get("content"), input_record["target_bloom"])
    rejected = clean_trajectory(row.get("rejected_response"), input_record["target_bloom"])
    margin = float(row.get("score_margin") or 0.0)
    if margin < 0.4 - 1e-9:
        raise ValueError(f"preference margin is below 0.4: {margin}")
    return {
        "schema_version": "1.0",
        "id": anonymous_id("dpo", row.get("id")),
        "task": "preference_optimization",
        "input": input_record,
        "chosen": chosen,
        "rejected": rejected,
        "preference": {
            "chosen_score": float(row.get("chosen_score") or 0.0),
            "rejected_score": float(row.get("rejected_score") or 0.0),
            "score_margin": margin,
        },
    }


def release_test(row: dict[str, Any], split: int) -> dict[str, Any]:
    specs = row.get("goal_specs") or {}
    concepts = clean_list(specs.get("target_concepts"))
    if not concepts:
        raise ValueError("test row has no target concepts")
    target_bloom = clean_text(row.get("bloom_level"))
    if target_bloom not in BLOOM_LEVELS:
        raise ValueError("test row has an invalid Bloom level")
    return {
        "schema_version": "1.0",
        "id": anonymous_id("eval", row.get("id")),
        "knowledge_unit": "；".join(concepts),
        "target_bloom": target_bloom,
        "split": split,
        "within_level_index": int(row.get("eval_within_level_index") or 0),
    }


def assert_safe(value: Any, location: str = "root") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).casefold() in FORBIDDEN_KEYS:
                raise ValueError(f"forbidden key at {location}: {key}")
            assert_safe(child, f"{location}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            assert_safe(child, f"{location}[{index}]")
    elif isinstance(value, str):
        for pattern in SENSITIVE_PATTERNS:
            if pattern.search(value):
                raise ValueError(
                    f"sensitive-looking string at {location}; pattern={pattern.pattern!r}"
                )


def write_records(path: Path, rows: Iterable[dict[str, Any]], *, compressed: bool) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    bloom_counts: Counter[str] = Counter()
    identifiers: set[str] = set()
    count = 0
    if compressed:
        raw_handle = path.open("wb")
        gzip_handle = gzip.GzipFile(filename="", mode="wb", fileobj=raw_handle, mtime=0)
        text_handle = io.TextIOWrapper(gzip_handle, encoding="utf-8", newline="\n")
    else:
        text_handle = path.open("w", encoding="utf-8", newline="\n")
    with text_handle as handle:
        for row in rows:
            try:
                assert_safe(row)
            except ValueError as exc:
                raise ValueError(f"{path.name}:row={count + 1}: {exc}") from exc
            identifier = str(row["id"])
            if identifier in identifiers:
                raise ValueError(f"duplicate identifier in {path.name}: {identifier}")
            identifiers.add(identifier)
            target = row.get("target_bloom") or (row.get("input") or {}).get("target_bloom")
            bloom_counts[str(target)] += 1
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            count += 1
    return {"rows": count, "bloom_counts": dict(sorted(bloom_counts.items()))}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--training-source", type=Path, required=True)
    parser.add_argument("--test-source", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=Path("data"))
    args = parser.parse_args()

    training_specs = (
        ("sft_train.jsonl", release_sft),
        ("sft_val.jsonl", release_sft),
        ("dpo_train.jsonl", release_dpo),
        ("dpo_val.jsonl", release_dpo),
    )
    manifest: dict[str, Any] = {"schema_version": "1.0", "files": {}}
    all_training_ids: set[str] = set()
    for source_name, converter in training_specs:
        source_path = args.training_source / source_name
        output_path = args.output_root / "synthetic" / f"{source_name}.gz"
        converted = (converter(row) for row in read_jsonl(source_path))
        stats = write_records(output_path, converted, compressed=True)
        with gzip.open(output_path, "rt", encoding="utf-8") as handle:
            ids = {json.loads(line)["id"] for line in handle if line.strip()}
        if all_training_ids & ids:
            raise ValueError("training splits contain duplicate anonymous identifiers")
        all_training_ids.update(ids)
        stats.update({"bytes": output_path.stat().st_size, "sha256": sha256_file(output_path)})
        manifest["files"][output_path.as_posix()] = stats

    all_test_ids: set[str] = set()
    for split in (1, 2, 3):
        source_name = f"edumath_q2_fold{split:02d}_100_per_bloom.jsonl"
        source_path = args.test_source / source_name
        output_path = args.output_root / "test" / f"test_split_{split}.jsonl"
        converted = (release_test(row, split) for row in read_jsonl(source_path))
        stats = write_records(output_path, converted, compressed=False)
        ids = {row["id"] for row in read_jsonl(output_path)}
        if all_test_ids & ids:
            raise ValueError("test splits are not disjoint")
        all_test_ids.update(ids)
        stats.update({"bytes": output_path.stat().st_size, "sha256": sha256_file(output_path)})
        manifest["files"][output_path.as_posix()] = stats

    manifest_path = args.output_root / "release_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    checksums_path = args.output_root / "SHA256SUMS"
    checksum_lines = [
        f"{metadata['sha256']}  {path}\n"
        for path, metadata in sorted(manifest["files"].items())
    ]
    checksums_path.write_text("".join(checksum_lines), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
