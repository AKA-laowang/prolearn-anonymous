"""Run a paired-bootstrap test using the manuscript's nine-metric score."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


RESAMPLES = 10_000
SEED = 2027


def paper_overall_score(record: dict) -> float | None:
    metrics = record.get("score", {}).get("small_metric_scores", {})
    groups = (
        ("objective_bloom_match", "ability_bloom_match", "question_bloom_match"),
        ("support", "relevance", "clarity"),
        ("knowledge_relevance", "answerability", "answer_consistency"),
    )
    if not all(isinstance(metrics.get(name), (int, float)) for group in groups for name in group):
        return None
    bloom_trajectory, objective_path_quality, paired_question_quality = (
        sum(metrics[name] for name in group) / 3 for group in groups
    )
    return (bloom_trajectory + objective_path_quality + paired_question_quality) / 3


def load_scores(paths: list[Path]) -> dict[str, float]:
    scores: dict[str, float] = {}
    for path in paths:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                source_id = record.get("source_id") or record.get("id", "").split("::")[0]
                score = paper_overall_score(record)
                if source_id and score is not None:
                    scores[source_id] = score
    return scores


def bootstrap_difference(
    first: dict[str, float],
    second: dict[str, float],
    rng: np.random.Generator,
    *,
    resamples: int = RESAMPLES,
) -> tuple[int, float, float, float, float]:
    matched = sorted(first.keys() & second.keys())
    if not matched:
        raise ValueError("the two inputs have no matched source identifiers")
    differences = np.asarray([first[key] - second[key] for key in matched], dtype=float)
    bootstrap_means: list[np.ndarray] = []
    for start in range(0, resamples, 250):
        count = min(250, resamples - start)
        indices = rng.integers(0, len(differences), size=(count, len(differences)))
        bootstrap_means.append(differences[indices].mean(axis=1))
    sampled = np.concatenate(bootstrap_means)
    low, high = np.quantile(sampled, (0.025, 0.975))
    lower_tail = (np.count_nonzero(sampled <= 0) + 1) / (resamples + 1)
    upper_tail = (np.count_nonzero(sampled >= 0) + 1) / (resamples + 1)
    p_value = min(1.0, 2 * min(lower_tail, upper_tail))
    return len(matched), float(differences.mean()), float(low), float(high), float(p_value)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", nargs="+", type=Path, required=True)
    parser.add_argument("--second", nargs="+", type=Path, required=True)
    parser.add_argument("--first-label", default="first")
    parser.add_argument("--second-label", default="second")
    parser.add_argument("--resamples", type=int, default=RESAMPLES)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()

    first_scores = load_scores(args.first)
    second_scores = load_scores(args.second)
    rng = np.random.default_rng(args.seed)
    n, mean, low, high, p_value = bootstrap_difference(
        first_scores,
        second_scores,
        rng,
        resamples=args.resamples,
    )
    print("comparison,paired_n,mean_difference,ci_low,ci_high,two_sided_p")
    print(
        f"{args.first_label} - {args.second_label},"
        f"{n},{mean:.6f},{low:.6f},{high:.6f},{p_value:.6f}"
    )


if __name__ == "__main__":
    main()
