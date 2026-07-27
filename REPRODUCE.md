# Release Reproduction

The public data were generated with Python's standard library. NumPy is needed
only for the optional paired-bootstrap utility.

```bash
python -m pip install -r requirements.txt
```

To reconstruct the anonymous release from authorized local source files:

```bash
python src/prepare_release_data.py \
  --training-source /path/to/final_training_source \
  --test-source /path/to/final_test_source \
  --output-root data
```

The preparation script:

1. extracts `knowledge_points` and `target_bloom` without retaining prompt wrappers;
2. removes `rationale`, analysis, provenance, and original identifiers;
3. checks canonical Bloom trajectories and the DPO margin threshold of 0.4;
4. verifies that test splits are mutually disjoint;
5. scans all released strings and keys for credentials, endpoints, local paths,
   email addresses, and forbidden metadata;
6. emits deterministic gzip files, a release manifest, and SHA-256 checksums.

Final Chinese prompt templates can be regenerated from the authorized local
prompt-source modules with:

```bash
python src/generate_final_prompt_templates_zh.py \
  --source-root /path/to/final_prompt_modules \
  --output prompts/final_prompt_templates.md
```

No command in this repository generates or publishes evaluated results or human
data.
