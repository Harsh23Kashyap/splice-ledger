# Held-out splicing correction: first findings

The additional features help against the registered score-only correction, but they do not beat the strongest calibration baseline on mean absolute error in the primary assay. The useful result is a metric tradeoff, not a general accuracy improvement.

## What was run

This is a follow-up to Simon Liu, Wenjing Zhang and Oded Regev's 2026 Genome Biology paper, DOI10.1186/s13059-026-04124-9. It uses the authors' released experimental measurements and saved SpliceAI averages at upstream commit97e60f29939f175905df6f8ac0dd967105931799. No teacher model was run, no distillation was retrained and no biological experiment was conducted.

Protocol02accdf preceded implementation/cohort freeze cbcf300 and first complete outcomes7d313b2. All eligible released records were used. Calibration A, correction B and held-out test C were separated deterministically. The primary Liao assay has239772unique sequences and47792test sequences. FAS has5976units/1276test; MFASS16464units/3348test, with related variants joined into2334exon/sequence components before splitting. The source table's239772Liao rows differ from the paper's stated239722; no arbitrary50rows were removed.

## Primary result

Liao structure-aware residual Ridge versus score-only residual Ridge:

- Mean absolute error14.3129 versus14.8877percentage points.
- Paired difference−0.574876percentage points; descriptive95%bootstrap interval[−0.623827,−0.525588].
-27088test sequences improved,20704worsened, no ties under the registered1e-12tolerance.
- Adding structure beyond the sequence-feature arm improved MAE by0.407570percentage points.

However, the stronger global isotonic fit using A+B achieved12.2307percentage-point MAE. The candidate is **2.082116percentage points worse**, with descriptive interval[2.015185,2.147254]. Even isotonic fitted onlyA achieved12.2360. A favorable comparison to score-only correction is therefore insufficient to call this a better predictor overall.

There is an error-metric tradeoff: the candidate's RMSE is22.1296points, versus23.6215for isotonicA+B. Residual Ridge is trained by squared loss, whereas the primary endpoint was fixed as absolute error. This secondary RMSE finding does not replace the registered endpoint. It motivates a review tool that exposes both metrics and individual regressions, not an outcome-driven switch in the success criterion.

## Secondary assays

FAS sequence correction improves MAE relative to score-only correction by0.476264points, interval[−0.658869,−0.295020]. Relative to isotonicA+B the difference is−0.188055points, interval[−0.494247,+0.139314], including zero. These are variants of one exon, not evidence of generalization to new genes.

MFASS sequence correction improves unit-equal MAE relative to score-only by0.082401points. When each held-out connected exon/sequence group receives equal weight, the difference is only−0.005390points, group-bootstrap interval[−0.089711,+0.083384], including zero. The candidate is worse than isotonicA+B by1.556980points in unit-equal MAE. It would be misleading to promote the small unit-level result as a robust improvement across related exon groups, much less across genes.

## Checks and limits

Independent feature loops, Ridge normal equations, full saved prediction comparisons and aggregate/count checks passed. Separate weighted PAVA implementation checks both isotonic fits on allunits; one-replicate-at-a-time bootstrap replay checks all registered intervals, including MFASS group-equal intervals. First output hashes remain intact. This is numerical validation, not independent biological replication or a fresh execution of the teacher models.

Features and coefficients describe this empirical correction. CpG, stop counts and released MFE are not independently manipulated biological causes here. Fixed synthetic context, sequence-level rather than motif-family primary separation, one deterministic split, assay measurement differences, source/model licenses and conditional bootstrap uncertainty limit interpretation. No clinical, therapeutic, prospective patient, safety or universal calibration claim is made.

Next: build a source-bound review application showing which held-out cases improve or worsen, both MAE and RMSE, score/component explanations, group weighting and an exportable review memo. Website/repository publication and native application QA are not yet complete.

## Annotation interpretation correction
Native inspection of a source-bound case showed that MFASS `ensembl_id` values are ENSE exon identifiers, not gene identifiers. The frozen code groups the literal released field as specified; no split, fit, outcome or interval changes. Earlier protocol and saved code use the historical name `genes`, which is preserved in the sealed record. Read it as released exon annotations. This study does not establish gene-disjoint generalization, and equal-exon-group bootstrap need not capture all dependence among exons of one gene. See ANNOTATION_ERRATUM.md.
