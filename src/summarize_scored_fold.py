#!/usr/bin/env python3
"""Summarize one scored 600-row fold into dimension-level JSON and CSV."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


BLOOM_LEVELS = ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]
BLOOM_INDEX = {level: index for index, level in enumerate(BLOOM_LEVELS)}
CATEGORY_KEYS = ["educational_trajectory", "text_quality", "question_evaluation"]
SMALL_METRIC_KEYS = [
    "objective_bloom_match",
    "ability_bloom_match",
    "question_bloom_match",
    "relevance",
    "clarity",
    "knowledge_relevance",
    "answerability",
    "answer_consistency",
    "support",
]
STRUCTURE_KEYS = [
    "expected_node_count",
    "actual_node_count",
    "selected_node_count",
    "missing_node_count",
    "extra_node_count",
    "positional_bloom_mismatch_count",
]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def get_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def score_of(row: dict[str, Any]) -> dict[str, Any]:
    score = row.get("score")
    return score if isinstance(score, dict) else {}


def category_score(score: dict[str, Any], key: str) -> float | None:
    item = (score.get("category_metric_scores") or {}).get(key)
    if isinstance(item, dict):
        return get_number(item.get("score"))
    return None


def small_metric(score: dict[str, Any], key: str) -> float | None:
    return get_number((score.get("small_metric_scores") or {}).get(key))


def structural_metric(score: dict[str, Any], key: str) -> float | None:
    metadata = score.get("baseline_canonical_evaluation") or {}
    if isinstance(metadata, dict):
        return get_number(metadata.get(key))
    return None


def expected_bloom_path(target: Any) -> list[str]:
    level = str(target or "")
    if level not in BLOOM_INDEX:
        return []
    return BLOOM_LEVELS[: BLOOM_INDEX[level] + 1]


def bloom_sequence_prefix_score(actual: list[str], expected: list[str]) -> float:
    count = 0
    for got, want in zip(actual, expected):
        if got != want:
            break
        count += 1
    return count / max(1, len(expected))


def declared_bloom_sequence_score(row: dict[str, Any], score: dict[str, Any]) -> float | None:
    metadata = score.get("baseline_canonical_evaluation") or {}
    if isinstance(metadata, dict):
        expected = [str(item) for item in metadata.get("expected_bloom_sequence") or [] if item]
        if not expected:
            expected = expected_bloom_path(row.get("bloom_level"))
        actual = [str(item) for item in metadata.get("actual_bloom_sequence") or []]
        if not actual:
            actual = [
                str(slot.get("source_bloom_level"))
                for slot in metadata.get("slots") or []
                if isinstance(slot, dict) and slot.get("source_bloom_level")
            ]
        if expected and actual:
            return 1.0 if actual == expected else bloom_sequence_prefix_score(actual, expected)
    direct = get_number(score.get("declared_bloom_sequence_score"))
    if direct is not None:
        return direct
    return get_number(score.get("structural_bloom_path"))


def semantic_bloom_slot_score(score: dict[str, Any]) -> float | None:
    direct = get_number(score.get("semantic_bloom_slot_score"))
    if direct is not None:
        return direct
    return small_metric(score, "objective_bloom_match")


def legacy_structural_bloom_path(score: dict[str, Any]) -> float | None:
    return get_number(score.get("structural_bloom_path"))


def structural_bloom_path(row: dict[str, Any], score: dict[str, Any]) -> float | None:
    return declared_bloom_sequence_score(row, score)
    return None


def avg(values: list[float]) -> float | None:
    return round(mean(values), 6) if values else None


def collect(rows: list[dict[str, Any]]) -> dict[str, Any]:
    final_scores: list[float] = []
    structural_scores: list[float] = []
    semantic_structural_scores: list[float] = []
    legacy_structural_scores: list[float] = []
    category_values: dict[str, list[float]] = defaultdict(list)
    small_values: dict[str, list[float]] = defaultdict(list)
    structure_values: dict[str, list[float]] = defaultdict(list)
    path_status = Counter()
    parse_ok = Counter()

    for row in rows:
        score = score_of(row)
        value = get_number(score.get("final_score") if "final_score" in score else score.get("score"))
        if value is not None:
            final_scores.append(value)
        structural = structural_bloom_path(row, score)
        if structural is not None:
            structural_scores.append(structural)
        semantic_structural = semantic_bloom_slot_score(score)
        if semantic_structural is not None:
            semantic_structural_scores.append(semantic_structural)
        legacy_structural = legacy_structural_bloom_path(score)
        if legacy_structural is not None:
            legacy_structural_scores.append(legacy_structural)
        for key in CATEGORY_KEYS:
            value = category_score(score, key)
            if value is not None:
                category_values[key].append(value)
        for key in SMALL_METRIC_KEYS:
            value = small_metric(score, key)
            if value is not None:
                small_values[key].append(value)
        for key in STRUCTURE_KEYS:
            value = structural_metric(score, key)
            if value is not None:
                structure_values[key].append(value)
        metadata = score.get("baseline_canonical_evaluation") or {}
        if isinstance(metadata, dict):
            path_status[str(metadata.get("path_length_status") or "UNKNOWN")] += 1
        generation = row.get("student_generation") or {}
        if isinstance(generation, dict) and "parse_ok" in generation:
            parse_ok["ok" if generation.get("parse_ok") else "failed"] += 1

    educational = category_values.get("educational_trajectory", [])
    text = category_values.get("text_quality", [])
    objective_only = []
    for edu, text_score in zip(educational, text):
        objective_only.append(round((0.5 * edu + 0.25 * text_score) / 0.75, 6))

    return {
        "rows": len(rows),
        "final_score": avg(final_scores),
        "objective_only_score_excluding_question_eval": avg(objective_only),
        "structural_bloom_path": avg(structural_scores),
        "declared_bloom_sequence_score": avg(structural_scores),
        "semantic_bloom_slot_score": avg(semantic_structural_scores),
        "legacy_structural_bloom_path_field": avg(legacy_structural_scores),
        "category_scores": {key: avg(category_values[key]) for key in CATEGORY_KEYS},
        "small_metric_scores": {key: avg(small_values[key]) for key in SMALL_METRIC_KEYS},
        "structure": {key: avg(structure_values[key]) for key in STRUCTURE_KEYS},
        "path_length_status_counts": dict(path_status),
        "student_parse_counts": dict(parse_ok),
    }


def flatten_for_csv(summary: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def add(scope: str, bloom_level: str, group: str, metric: str, value: Any, count: int) -> None:
        rows.append(
            {
                "scope": scope,
                "bloom_level": bloom_level,
                "metric_group": group,
                "metric": metric,
                "mean_or_count": value,
                "row_count": count,
            }
        )

    scopes = [("overall", "ALL", summary["overall"])]
    scopes.extend(("by_bloom_level", level, summary["by_bloom_level"][level]) for level in BLOOM_LEVELS if level in summary["by_bloom_level"])
    for scope, level, item in scopes:
        count = int(item.get("rows") or 0)
        add(scope, level, "score", "final_score", item.get("final_score"), count)
        add(scope, level, "score", "objective_only_score_excluding_question_eval", item.get("objective_only_score_excluding_question_eval"), count)
        add(scope, level, "score", "structural_bloom_path", item.get("structural_bloom_path"), count)
        add(scope, level, "score", "declared_bloom_sequence_score", item.get("declared_bloom_sequence_score"), count)
        add(scope, level, "score", "semantic_bloom_slot_score", item.get("semantic_bloom_slot_score"), count)
        add(scope, level, "score", "legacy_structural_bloom_path_field", item.get("legacy_structural_bloom_path_field"), count)
        for metric, value in (item.get("category_scores") or {}).items():
            add(scope, level, "category", metric, value, count)
        for metric, value in (item.get("small_metric_scores") or {}).items():
            add(scope, level, "small_metric", metric, value, count)
        for metric, value in (item.get("structure") or {}).items():
            add(scope, level, "structure", metric, value, count)
        for metric, value in (item.get("path_length_status_counts") or {}).items():
            add(scope, level, "path_length_status_count", metric, value, count)
        for metric, value in (item.get("student_parse_counts") or {}).items():
            add(scope, level, "student_parse_count", metric, value, count)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--summary-json", type=Path, required=True)
    parser.add_argument("--summary-csv", type=Path, required=True)
    args = parser.parse_args()

    rows = read_jsonl(args.input)
    by_level: dict[str, list[dict[str, Any]]] = {level: [] for level in BLOOM_LEVELS}
    for row in rows:
        level = str(row.get("bloom_level") or "UNKNOWN")
        by_level.setdefault(level, []).append(row)

    summary = {
        "input": str(args.input),
        "overall": collect(rows),
        "by_bloom_level": {level: collect(level_rows) for level, level_rows in by_level.items() if level_rows},
    }
    args.summary_json.parent.mkdir(parents=True, exist_ok=True)
    args.summary_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    csv_rows = flatten_for_csv(summary)
    args.summary_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.summary_csv.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["scope", "bloom_level", "metric_group", "metric", "mean_or_count", "row_count"])
        writer.writeheader()
        writer.writerows(csv_rows)

    print(json.dumps(summary["overall"], ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
