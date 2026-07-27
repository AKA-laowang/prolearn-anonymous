# Anonymous Data Card

## Scope

The release contains synthetic training/validation data and three unscored test
splits. It contains no evaluated model outputs and no human-participant data.

| Split | Records | Bloom distribution |
|---|---:|---|
| SFT train | 9,600 | 1,600 per level |
| SFT validation | 2,400 | 400 per level |
| DPO train | 6,075 | Understand--Create; no Remember preference pairs |
| DPO validation | 1,535 | Understand--Create; no Remember preference pairs |
| Test 1 | 600 | 100 per level |
| Test 2 | 600 | 100 per level |
| Test 3 | 600 | 100 per level |

Remember-only inputs do not form a multi-step trajectory, so they are excluded
from preference-pair construction. Every released preference record satisfies
`chosen_score - rejected_score >= 0.4`.

## Public schema

SFT records contain:

```text
id, task, input{knowledge_points,target_bloom},
target{target_bloom,learning_objective_path}, quality
```

DPO records contain:

```text
id, task, input{knowledge_points,target_bloom}, chosen, rejected, preference
```

Test records contain only an anonymous identifier, a non-empty list of target
knowledge points, target Bloom level, split number, and within-level index. They
contain no prediction or score.

## Release normalization

This anonymous representation removes prompt wrappers, raw source provenance,
original identifiers, analysis fields, and the non-manuscript `rationale` field.
Learning-objective trajectories and preference scores are otherwise preserved.
Identifiers are replaced by deterministic SHA-256-derived pseudonyms.

## Excluded material

- Model generations, automated-judge responses, evaluation scores, and logs.
- Human questionnaires, participant identifiers, and consent-related records.
- Private file paths, endpoints, credentials, and internal source metadata.

## Integrity

`release_manifest.json` gives exact counts, Bloom distributions, file sizes, and
SHA-256 hashes. `SHA256SUMS` provides command-line verification. Gzip output is
deterministic (`mtime=0`) so repeated preparation produces identical hashes.
