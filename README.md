# Splice Ledger

A held-out review of post-processing corrections for released splicing-model predictions. The interface compares individual assay sequences, shows errors and fitted correction components, and exports a review memo with provenance.

The sequence/structure correction improves the registered comparison with a score-only residual model. It does not beat the stronger global isotonic baseline on mean absolute error in the primary assay. Lower RMSE is a secondary tradeoff, not a replacement for the registered endpoint. See FINDINGS.md for exact results and limitations.

## Research and sources

Follow-up to Simon Liu, Wenjing Zhang and Oded Regev, *Interpretable distillation reveals that deep learning splicing models suffer from pervasive confounders and blind spots*, Genome Biology 27:264 (2026), https://doi.org/10.1186/s13059-026-04124-9.

Released data are pinned to regev-lab/splicing-interpretable-distillation commit97e60f29939f175905df6f8ac0dd967105931799. SOURCE_DATA.json records the three source table hashes. The public cohort includes only selected assay measurements, sequences, source row IDs, released SpliceAI averages and the features used here. The original multimodel tables, model weights and article graphics are not included.

All 52,416 displayed test units were excluded from both fitting stages. The larger frozen cohort contains calibration/correction/test records for reproducibility. This is not independent biological replication, new teacher inference, a trained distilled model or a clinical tool. Read ANNOTATION_ERRATUM.md: MFASS's ENSE identifiers are exon annotations, not gene identifiers. The historical genes key in sealed records is retained; gene-disjoint generalization is not established.

## Check the saved study

Python 3.14 (the validated environment), CPU only:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-lock.txt
python scripts/check_saved.py
python scripts/build_site.py
python -m http.server 8000 --bind 127.0.0.1 --directory _site
```

The saved-check wrapper uses a temporary copy so the original first validation receipts are not overwritten. The checks read the saved outcomes; they do not repeat teacher inference or fit new scientific models. Float64 arithmetic can differ slightly between platforms; independent comparisons use stated small absolute tolerances. File hashes remain exact. Bootstrap checks use the fixed saved models and do not estimate refitting uncertainty.

## Fresh scratch rerun

Keep this release's first outputs intact. Make a separate scratch directory containing scripts/, requirements-lock.txt and SOURCE_DATA.json, with no cohort/ or analysis/ directory. After installing the pinned requirements there:

```sh
python scripts/fetch_sources.py
python scripts/study.py prepare
python scripts/check_preflight.py
python scripts/study.py run
python scripts/check_results.py
python scripts/check_uncertainty.py
```

The runner refuses to overwrite existing cohort/ or analysis/. Scratch output bytes are not promised identical across library/platform versions. Compare scientific quantities and split identities, and preserve first failures.

## Website and validation

Open https://harsh23kashyap.github.io/splice-ledger/ after the Pages deployment succeeds. Initial content loads only the small summary. Opening the review downloads the selected assay index; individual full cases load in checksum-bound blocks. Notes stay in browser storage unless explicitly exported. Browser computations review saved evidence and do not train or query a teacher model.

Native local checks covered all 162 assay/method-pair combinations, outcome filters, pagination, notes, actual export, editor Cancel, keyboard targets, narrow layouts and authored HTTP/checksum failures. Manual spoken-reader, OS reduced-motion and complete all-state contrast coverage remain gaps. Hosted release checks and dated performance evidence are recorded separately when available. Do not infer them merely from a green build.

## Attribution and terms

This noncommercial research project preserves source attribution. The upstream study's code is GPLv3; underlying assay data and model outputs retain their source terms. SpliceAI model use is licensed CC BY-NC 4.0; no SpliceAI source code or weights are redistributed. No AlphaGenome or Pangolin output is displayed. Liao et al. 2023, Baeza-Centurión et al. 2025 and Chong et al. 2019 supply the experimental assays, linked in the website and SOURCE_DATA.json. Article figures are not copied or adapted. No affiliation or endorsement by the authors is implied.
