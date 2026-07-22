# Anonymous Model Card

## Model family

The manuscript evaluates two ProLearn model sizes obtained through supervised
fine-tuning followed by preference optimization. Anonymous checkpoint links,
exact file sizes, and SHA-256 checksums will be added to `checkpoints/README.md`.

## Intended use

The models generate Bloom-aligned learning-objective trajectories and paired
questions from educational inputs. They are research artifacts and should not
be used as autonomous grading, placement, or high-stakes instructional systems.

## Evaluation

The reported evaluation uses three disjoint subsets, six Bloom levels, and the
nine-metric definition documented in `README.md`. The split construction is
recorded under `data/evaluation/`.

## Limitations

Outputs can contain mathematical, pedagogical, or Bloom-level errors. Automated
judge scores are imperfect proxies for educational quality. Human review is
required before classroom deployment.

## Privacy and ethics

No raw questionnaire responses or personally identifying participant records
are distributed in this repository.
