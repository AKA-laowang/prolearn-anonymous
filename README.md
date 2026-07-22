# ProLearn: Anonymous Review Artifact

This repository contains the anonymized prompt and dataset release accompanying
the ProLearn submission. It uses a fresh Git history and contains no author,
institution, private endpoint, credential, or machine-specific path information.

## Released contents

- `prompts/final_prompt_templates.md`: the 15 final manuscript-aligned Chinese
  prompt templates corresponding to Appendix B. No obsolete variants are included.
- `data/synthetic/sft_train.jsonl.gz`: 9,600 supervised-training records.
- `data/synthetic/sft_val.jsonl.gz`: 2,400 supervised-validation records.
- `data/synthetic/dpo_train.jsonl.gz`: 6,075 preference-training records.
- `data/synthetic/dpo_val.jsonl.gz`: 1,535 preference-validation records.
- `data/test/test_split_{1,2,3}.jsonl`: three disjoint, unscored test splits,
  each containing 600 records (100 per Bloom level).
- `data/release_manifest.json` and `data/SHA256SUMS`: counts and integrity hashes.
- `src/prepare_release_data.py`: deterministic release-data preparation and
  safety validation.

The dataset records use the manuscript-facing input schema: `knowledge_unit`
and `target_bloom`. Training targets contain only `target_bloom` and
`learning_objective_path`; the non-manuscript `rationale` field and prompt
wrappers have been removed. Original identifiers are replaced by one-way
SHA-256-derived anonymous identifiers.

## Explicit exclusions

This repository does **not** contain:

- model-generated evaluation outputs, judge responses, scores, or result tables;
- human-study responses, participant records, assent/consent forms, or other
  human data;
- raw source provenance fields, chain-of-thought/analysis fields, logs, caches,
  API credentials, private URLs, or absolute local paths;
- obsolete prompt-template versions.

## Model checkpoints

> To preserve double-blind review, anonymous download links for the model
> checkpoints and their SHA-256 checksums will be added shortly.

Checkpoint files will be hosted outside GitHub because of their size. See
`checkpoints/README.md` for the release placeholder.

## Integrity check

```bash
python src/prepare_release_data.py --help
python -m compileall -q src
```

On systems with `sha256sum`, verify the published data with:

```bash
sha256sum -c data/SHA256SUMS
```

## Double-blind policy

Please do not attempt to identify the authors during review. Questions that
would require identifying information should be raised through the venue's
anonymous review channel.
