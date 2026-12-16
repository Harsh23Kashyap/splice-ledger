# Frozen protocol — Held-out splicing correction

Prospective17December2026, after reading paper/source code and input headers/counts, before any correction fit or new endpoint computation. All first outcomes, failures and exclusions will remain. No parameter search or outcome-driven rerun.

## Question and evidence
Can simple sequence/structure covariates improve held-out assay accuracy beyond a score-only residual correction of released SpliceAI predictions? This tests a post-processing direction suggested by Liu/Zhang/Regev2026; not novel multicalibration, new model training or full paper reproduction.

Use all eligible rows of three hash-pinned upstream CSVs in sources/data-acquisition.json. Liao primary: exon, PSI (already0..1), spliceai_avg, predicted_MFE. FAS secondary: sequence, psi/100, spliceai_avg. MFASS secondary: author filter(label=exon OR category=natural), exon, v2_index, spliceai_avg, ensembl_id. Exclude empty/non-ACGT sequences, nonfinite/invalid measured PSI outside[0,1], nonfinite score, nonfinite primaryMFE; preserve per-reason counts. Raw score clipped[1e-4,1-1e-4] for logits. No label-based selection within validrange, no outlier deletion. No predictions from AlphaGenome/Pangolin.

Collapse identical exon sequences within each assay into one equal-weight unit, average measuredPSI/rawscore/MFE across retained copies. Keep source-row list/count. For MFASS construct connected components joining units sharing any nonempty ensembl_id; sequence collapsing additionally prevents identical-exon leakage. Liao/FAS group by exact sequence. FAS is within-one-exon variant generalization, not independent-gene generalization. Liao synthetic exact-sequence separation does not prove motif-family separation.

Split group deterministically: SHA256('splicing-heldout-v1|'+assay+'|'+sorted component sequence hashes joinedwith '|'), first8bytes unsigned big-endian modulo10. Buckets0..5=calibration A,6..7=correction B,8..9=test C. Freeze cohort/split manifest before fitting; do not rebalance. Require >=50testunits and >=50units eachA/B perassay, otherwise mark thatassay nonestimable and stop its fit without alternate split.

## Fixed arms and fitting
Base global isotonic regression maps clipped raw logits to measuredPSI logits (targetclip[.001,.999]), fittedonlyA, out_of_bounds clip, inverse-logit predictions. Correction models fit residual target y-base onB, then add tobase and clip[0,1]. Every correction uses identicalB and no testlabels. Features standardized with B means/populationSD; constant feature scale1. Fixed Ridge alpha1, unpenalized intercept, float64; do not tune.

Arms:
1 raw clipped score.
2 isotonic_A.
3 mean residual: scalar mean(y-base) onB.
4 score-only Ridge: base,base².
5 composition Ridge: base,base²,GCfraction,GpCprintedratio,length.
6 sequence Ridge: arm5 plus CpGprintedratio and overlappingstopcount/length.
7 structure Ridge (Liao only): arm6 plus releasedMFE and MFE².
8 isotonic_AB: sameglobalprocedure fittedA+B; stronger additional-label comparison, no residualmodel.

Allfeatures computable without testlabels. CpGprintedratio=N_CG*L/(N_C*N_G);GpCanalogous;zero ifC/G absent. stop scan TAA/TAG/TGA at every validwindow. MFEfeature uses upstream prediction, not fresh RNAfold. Correction component decomposition uses standardizedcoefficient*feature plusintercept and clipping; no mechanistic causality claim.

## Endpoints and uncertainty
Primary comparison: Liao structureRidge versus score-onlyRidge on allC units, difference in mean absolutePSI error (candidate minuscontrol;negativebetter). Units equalweight. Report MAE,RMSE,meanbias andPearson perarm, gains/ties/losses(absdelta tolerance1e-12). Primary descriptive95percentilebootstrap of paired unit absolute-error differences,2000replicates using NumPydefault_rng(20261217). Chunk bootstrap to boundmemory. This is conditional on released data/fixedfit, not sampling new experiments or inference over allhumanexons.

Secondary prespecified contrasts: Liao sequence vs composition; structure vs sequence; structure vs isotonic_AB. FAS/MFASS sequence vs score-only and vs isotonic_AB. MFASS report group-equal MAE and group-cluster paired bootstrap(2000,seed20261218) besideunitMAE. Do not declare primary from secondary. No multiple-comparison significanceclaim. Primary CI including0 or losses are retained.

Fixed held-out slices: CpGprintedratio [0,.5),[.5,1),[1,1.5),[1.5,inf); stopcount0,1..2,>=3; LiaoMFE <-25,[-25,-15),>=-15. Report n,MAE,bias for allarms; empty explicitlyundefined; no proof of safety/coverage. No selection of display cases from fits until complete results saved; display gains and losses together with deterministic IDs and honestselectionrule.

## Validation and stopping
Before fitting: authored feature fixtures, deterministic split/duplicate/component checks, disjoint A/B/C groups and exact datahashes. Freeze implementation commit beforefit. Run once; save modelparameters, perunit predictions/outcomes, source IDs, environment, aggregate/CI and COMPLETE receipt onlyafterall3assays terminal. Persist firsterrors; no silentfallback. Independent checker reimplements feature counts, isotonic prediction interpolation, Ridge normal equations fromB and metrics; full perunit score checks and separate bootstrap arithmetic. Fresh run only as explicit validation with original firstoutput retained, no retuning. No clinical utilityclaim, no newexperimentalbiology, no teacher-modeltrainingclaim.
