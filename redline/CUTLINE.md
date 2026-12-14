# Cutline: technical editing from archived manuals

This protocol is written before generating any new model answers. Previous Redline studies informed the hypotheses; none of their scores count as results for this experiment.

## Question

When editing unfamiliar technical prose, can supervised training on actual documentation make Inkling remove more redundant language without changing a literal, quantity, condition or actor? The same editing instruction and deterministic decoding go to the original Inkling and the trained version. Neither sees the source or the teacher. The main comparison is trained vs the original; prompt skills on Inkling, Cadence and Nemotron are additional controls where available. The first complete one-epoch seed-42 candidate is primary. No selection of prompts, checkpoints or answers based on their outputs. New attempts require fresh validation.

## Held-out material

Use three projects excluded from the training pool: Python, Click and Prometheus. Use dated blobs and the public Git history before 2022-11-01 UTC. The cutoff is for supervised targets only. Check normalized 12-word spans, document ownership and near duplicates between splits. Screened material is not independently certified or safe to use as current product advice.

Build a 300-case diagnostic:
- 150 reconstructed assistant drafts from an inference family different from the one used in training, screened against the archived human passage. The reference author did not edit the assistant draft. Treat the archive as one possible answer.
- 60 clean paragraphs, for an explicit proofread-only request. Exact preservation tests restraint.
- 60 controlled edits, inserting redundant phrases or sentences into human prose with independent held-out corruptions. Report source recovery separately, never combine with natural revisions.
- 30 real before/after edits from Click and Prometheus if available. Use every qualifying pair up to 30; if fewer qualify, fill the balance with additional clean cases and report counts. Historical revisions are a diagnostic, not training preferences reviewed for this project.

## Scoring

Primary: corpus SARI against the human reference for the reconstructed subset, with paired sentence bootstrap (5,000 draws, seed 31415). Report matched contrasts, not an average of unlike tasks. Also check the direction under resampling by source file. The natural edits get their own score. Report exact recoveries for controlled edits, word counts, copies and unfinished responses in all relevant groups. Include every result in file order, including truncated replies.

Guardrails: count any missing or introduced number, code span, long option or uppercase abbreviation relative to the archived answer. Report the same check on the draft. Count preservation of polarity and modal cues separately; synonyms can cause false alarms. Require a positive lower bound for the primary comparison, no increase in literal errors vs base and at most a 5 percentage point loss of exact restraint before calling the change a promising technical editing improvement. A higher SARI score by itself is not a human win. Quantify misreadings on a separate comprehension check. An independent reader ballot is needed for preference claims. Use machine feature checks, never detector scores or automated judge votes, to characterize the output. No reader agreements are inferred from the archives.

For direct application, only send the user's named input passage to the private Modal project. Keep training material, outputs and claims private pending attribution and release review. No public posting in this experiment.
