# Random forest classification of NEON AOP reflectance data with the Google Earth Engine Python API

This project is a NEON Data Skills tutorial. It shows how to train and evaluate a random forest classifier on NEON Airborne Observation Platform (AOP) surface reflectance data. All processing uses the Google Earth Engine (GEE) Python API (`earthengine-api`).

The tutorial is a Python port of an existing random forest classification written in GEE JavaScript.

## Status

Phase 1 complete (parity port). Phase 2 complete (VST-based training data, 2022 data). Phase 3 complete (leave-one-plot-out cross-validation). Phase 4 complete (step-wise tests in notebook v4). Phase 5 complete (notebook v5: more stems from the VST bouts of 2021 and 2022). The result is negative: no tested change raised the tree accuracy above the baseline. With 149 stems, the classifier recognizes JUVI in part, but not QUMA3, ULCR, or SILA20. The number of stems is not the only limit. A survey of the VST data of all sites chose WREF 2022 as the next site (tall conifers, whole flight area under less than 10% cloud cover). The notebook `scripts/archive/wref_rf_classification_v1.ipynb` exists. It was run for the tree classes only: tree accuracy 39.9% (201 of 504 stems), baseline 37.5% (all TSHE), so it is also near the baseline. The clean tutorial notebook without the tests is `scripts/clbj_rf_classification_tutorial.ipynb`. The user ran it, and the numbers are identical to v5. The older notebooks (Phase 1 to Phase 5 and WREF) are in `scripts/archive/`.

## Start here

Open [scripts/clbj_rf_classification_tutorial.ipynb](scripts/clbj_rf_classification_tutorial.ipynb). It is the tutorial notebook (CLBJ 2022, v5 data and settings, without the tests). Section 6.9 of [docs/RUN_CODE.md](docs/RUN_CODE.md) tells how to run it.

The notebooks in [scripts/archive/](scripts/archive/) are the project record of the phases below. They are not part of the tutorial.

The tutorial notebook saves three CSV files in `output/` (for example in Excel or in GIS software): `CLBJ_2022_vst_individuals.csv` (all VST individuals in the window; the column `used_in_classifier` marks the 149 stems that the classifier used), `CLBJ_2022_reference_points.csv`, and `CLBJ_2022_cv_predictions.csv` (the result for each held-out point, with coordinates). The stem positions of the notebook agree with the R package geoNEON (largest difference 0.0 m in 100 random mapped records; see section 6.10 of [docs/RUN_CODE.md](docs/RUN_CODE.md)). At CLBJ, 2,755 of 3,588 VST records are `tag only` (NEON did not map them), so they have no position.

## Headline results

**Phase 1: Parity port** (CLBJ 2017, 10 classes, pre-made training data)

- Overall accuracy: 83.1%
- Kappa coefficient: 0.764
- Test sample: 65 points (inside airshed)
- Notebook: `scripts/archive/clbj_rf_classification.ipynb`

**Phase 2: VST-based workflow** (CLBJ 2022, 6 classes, field-data-derived training points)

- OOB accuracy: 83.8%
- Test accuracy: 87.5% (random split of stems)
- Kappa coefficient: 0.846
- Reference points: 46 (16 trees from VST + 30 non-tree manual selection). Training: 37 points. Test: 8 points.
- Notebook: `scripts/archive/clbj_rf_classification_v2.ipynb`

All 16 tree points of Phase 2 are in one plot (`CLBJ_043`). The test accuracy therefore compares stems of one plot with other stems of the same plot. It does not measure how well the classifier works at new locations.

**Phase 3: Leave-one-plot-out cross-validation** (CLBJ 2022, 7 classes, VST data from 2022-04 to 2022-12)

- Reference data: 63 tree stems in 5 plots (JUVI 9, QUMA3 6, QUST 41, ULCR 7) + 30 non-tree points. 92 of 93 points were sampled (one point fell on a no-data pixel).
- Overall accuracy: 66.3% (61 of 92 held-out points), kappa 0.517
- Tree accuracy: 52.4% (33 of 63 stems). A classifier that labels every tree "QUST" gets 65.1%.
- Only QUST is predicted correctly (producer's accuracy 80.5%, user's accuracy 61.1%). JUVI, QUMA3, and ULCR have 0% producer's and user's accuracy.
- Tree accuracy for each held-out plot: 14.3% to 85.7% (`CLBJ_004`: 1 of 7 stems; `CLBJ_003`: 12 of 14 stems).
- Non-tree accuracy: 96.6% (28 of 29 points). The non-tree points are not separated by plot, so this value is probably too high.
- OOB accuracy: 72.8%, higher than the cross-validated accuracy, because the OOB estimate ignores the plots.
- Notebook: `scripts/archive/clbj_rf_classification_v3.ipynb`

The overall accuracy looks acceptable only because the three non-tree classes are easy to separate.

**Phase 4: Step-wise tests** (notebook v4, same cross-validation as Phase 3)

Tree accuracy of 63 stems. The baseline "all QUST" gives 65.1% (41 stems).

| Setting | Tree accuracy | Overall accuracy |
|---|---|---|
| Single pixel, 382 bands (v3) | 52.4% (33) | 66.3% |
| 2 m window, 382 bands | 55.6% (35) | 66.3% |
| 3 m window, 382 bands | 54.0% (34) | 67.4% |
| 2 m window, oversampling of rare species | 54.0% (34) | 64.1% |
| 2 m window, every 5th band (78 bands) | 52.4% (33) | 65.2% |
| 2 m window, every 10th band (40 bands) | 55.6% (35) | 66.3% |
| 2 m window, top 30 bands by importance | 52.4% (33) | 66.3% |

- No setting beats the baseline. The differences of 1 to 2 stems are inside the noise of 63 stems (standard error about 6 percentage points; not tested formally).
- At most 1 of the 22 JUVI, QUMA3, and ULCR stems is correct in any run.
- 40 bands give the same tree accuracy as 382 bands.
- The top-30 bands by importance came from 115 different bands in the 5 folds. No band was in all 5 folds. The importance is unstable with 63 stems.
- Final settings of notebook v4: `BUFFER_M = 2`, `OVERSAMPLE = False`, `BAND_SELECTION = 'stride'` with `BAND_STRIDE = 10`.
- Probable cause (not proven): the rare species have 6 to 9 stems in 2 to 4 plots, and their spectra overlap with QUST. Phase 5 will add stems.

**Phase 5: more stems of the rare species** (notebook v5, same cross-validation, VST bouts of 2021 and 2022)

CLBJ plots are not measured every year (about 5 plots every year, the others in some years only). The Phase 3 download missed the first part of the bout `vst_CLBJ_2021` (2021-11 to 2022-03). v5 downloads from 2021-11 and keeps, for each individual, the record that is closest to the AOP flight (2022-05-06), at most 200 days away. Result: 149 tree stems in 10 plots (QUST 79, QUMA3 29, JUVI 26, ULCR 10, SILA20 5) + 29 non-tree points.

| Run | Baseline (all QUST) | Tree accuracy | Overall accuracy | Kappa |
|---|---|---|---|---|
| v5, no oversampling | 53.0% (79 of 149) | 52.4% (78) | 59.0% | 0.3945 |
| v5, oversampling | 53.0% (79 of 149) | 42.3% (63) | 50.0% | 0.3388 |

- The tree accuracy is not above the baseline (1 stem less, inside the noise; not tested formally). Oversampling makes it worse.
- JUVI is partly recognized (9 of 26 stems, user's accuracy 60.0%). QUMA3 (29 stems), ULCR (10), and SILA20 (5) have 0 correct stems. 24 of 29 QUMA3 stems go to QUST (both are oaks; cause not tested). SILA20 stems are saplings (median 1.3 m) and are probably not visible.
- The tree accuracy of a held-out plot is between 0.0% and 92.9%.
- Final settings of v5: `BUFFER_M = 2`, `OVERSAMPLE = False`, `BAND_SELECTION = 'stride'`, `BAND_STRIDE = 10`.

## Repository layout

| Folder | Content |
|---|---|
| `docs/` | Documents and daily handoffs (`docs/handoffs/`) |
| `scripts/` | The tutorial notebook, the helper scripts, and the JavaScript reference script |
| `scripts/archive/` | Older notebooks (Phase 1 to Phase 5), kept as the project record, and the WREF notebook (optional second example) |
| `data/` | Input data |
| `output/` | Output results |

## Documents

- [docs/PLAN.md](docs/PLAN.md) — decisions, phases, data facts, and known problems.
- [docs/RUN_CODE.md](docs/RUN_CODE.md) — environment setup and how to run each script.
- [docs/handoffs/](docs/handoffs/) — daily progress, results, and to-do items.
