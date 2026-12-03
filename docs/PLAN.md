# Plan: Python port of the CLBJ random forest classification

Reference script: [scripts/CLBJ_Random_Forest_modified_4.js](../scripts/CLBJ_Random_Forest_modified_4.js) (GEE Code Editor, JavaScript).

## Decisions (2026-11-20)

| Topic | Decision |
|---|---|
| Format | One Jupyter notebook with `geemap` maps, in `scripts/` |
| Tutorial text | NEON Data Skills style (ASD-STE100 applies only to replies to the user) |
| Data, phase 1 | Legacy `projects/neon/` assets, same as the JavaScript script |
| Data, phase 2 | BRDF-corrected reflectance `projects/neon-prod-earthengine/assets/HSI_REFL/002` (CLBJ: 2022–2025) |
| Method | Faithful port first, then a separate, labeled corrections section |

The JavaScript script is an example. The goal is to improve on it, not only to copy it. The parity port (phase 1) is the verified start point for the improvements.

## TBD (for later discussion)

- **Multi-site tutorial (macrosystems approach).** A tutorial that analyzes AOP data from more than one NEON site. Scope, sites, and method are not decided.

## Phases

1. **Parity port.** Port the JavaScript 1:1 with the legacy assets and the same seeds. Compare the overall accuracy, kappa, and confusion matrix with the JavaScript console output.
2. **Data update.** Change to `HSI_REFL/002` and `CHM/001` for the same year, and to the `neon-prod-earthengine` feature collections. Apply the scale factor and a no-data mask.
3. **Method corrections.** One labeled section for each correction (see "Problems in the JavaScript script").
4. **Compute measurement.** Measure the EECU use of the classified-image export (`batchEecuUsageSeconds`).

## Data facts (checked 2026-11-20)

- Training points: `projects/neon/AOP_NEON_Plots/CLBJ_veg_2017_filtered`. 374 points, 44 plots. 348 points are inside the airshed.
  - Counts (all / in airshed): CELA 21/19, JUVI 45/43, PRME 3/3, QUMA3 43/43, QUST 206/184, ULAL 6/6, ULCR 20/20, GRSS 10/10, WATR 10/10, SHADE 10/10.
  - `taxonIDnum`: CELA 0, JUVI 1, PRME 2, QUMA3 3, QUST 4, ULAL 5, ULCR 6, GRSS 7, WATR 8, SHADE 9.
- Legacy 2017 reflectance: `band001`–`band426`, float, percent reflectance (0–100).
- `HSI_REFL/001/2017_CLBJ_2`: `B001`–`B426` + 16 QA bands, int16. Property `SCALE_FACTOR` = 10000. The values are 100 × the legacy values.
- `HSI_REFL/002` at CLBJ: `2022_CLBJ_6`, `2023_CLBJ_7`, `2024_CLBJ_8`, `2025_CLBJ_9`. Property name is `SCALING_FACTOR` (not `SCALE_FACTOR`). `2025_CLBJ_9`: sensor NIS2, `PROVISIONAL`. The 2017 data used sensor NIS1.
- `CHM/001` at CLBJ: 2016, 2017, 2018, 2019, 2021, 2022, 2023, 2024, 2025. Band name `CHM`.
- New feature collections: `Feature_Collections/90percent_footprint` (airsheds, all sites), `Feature_Collections/terrestrialSamplingBoundaries` (TOS boundaries).

## Problems in the JavaScript script (for phase 3)

1. The classification input is not masked for no-data (-9999). Only the display layer is masked.
2. 26 of 374 points are outside the airshed. `sampleRegions` drops them without a message. The printed training and test counts are larger than the counts that are used.
3. PRME (3 points) and ULAL (6 points) are too small for an 80/20 split. The PRME test set has 0 or 1 points.
4. The random split puts stems from the same plot in the training and test sets. The test accuracy is probably too high.
5. Stem locations of understory trees are not visible from the air. `canopyPosition` and `height` are available as filters.
6. "Train Accuracy" is a resubstitution accuracy. Use the out-of-bag error from `classifier.explain()`.

## Open issue for phase 2: temporal mismatch

The training points are from 2017, but `HSI_REFL/002` starts in 2022 (5 or more years later).

- Trees can die, fall, or grow in that time.
- The GRSS, WATR, and SHADE points were selected from the 2017 reflectance image. Shade positions change with the sun angle at flight time. Water extent changes with water level.

**Decision (2026-11-20): option (b).** The tutorial will make the training feature collection from vegetation structure (VST) field data (DP1.10098.001), for site-years that match the `HSI_REFL/002` images (2022–2025). Making the feature collection is part of the tutorial.

VST availability at CLBJ (NEON Data API, checked 2026-11-20):

- RELEASE-2026: 2022-04, 2022-05, 2022-11, 2023-11, 2024-11, 2024-12.
- PROVISIONAL: 2025-01, 2025-02, 2025-03, 2025-11.
- AOP flights at CLBJ are in late spring (2017: 1 May; 2025: 31 May).

Phase 2 decisions (2026-11-23):

1. **Year:** 2022 (`2022_CLBJ_6` from `HSI_REFL/002`). Spring VST bouts (2022-04, 2022-05) align with the late-spring AOP flight. Same NIS1 sensor as 2017. CHM is RELEASED (2022). VST is RELEASE-2026.
2. **VST bouts:** 2022-04 and 2022-05 (spring data, closest to flight). Fall bout (2022-11) excluded due to temporal mismatch.
3. **Stem positions:** geoNEON formula implemented in Python. Query NEON location API for each `(plotID, pointID)` pair to get UTM easting/northing, apply formula: `adjEasting = pointEasting + stemDistance * sin(stemAzimuth * pi/180)`, `adjNorthing = pointNorthing + stemDistance * cos(stemAzimuth * pi/180)`. Convert UTM Zone 14N (EPSG:32614) to WGS84 lon/lat with `pyproj`.
4. **VST filtering:** `plantStatus` contains "Live", `canopyPosition` in ["Full sun", "Open grown"], `height >= 3`, valid `stemDistance`/`stemAzimuth`. Addresses Phase 1 problem #5 (understory stems not visible from air).
5. **Non-tree classes (GRSS, WATR, SHADE):** Threshold-based generation from NDVI, brightness, and CHM. GRSS: `CHM < 1.5` AND `NDVI > 0.3`. WATR: `NDVI < 0.0` AND `brightness < 0.05`. SHADE: `brightness < 0.02` AND `CHM > 3`. Sample ~10–15 points per class with `stratifiedSample`.
6. **Environment:** `neonutilities` added to `environment.yml` (pip install). Brings `pyproj`, `requests`, `duckdb`, `pyarrow`, `h5py`.
7. **NEON_TOKEN:** Read from environment variable `NEON_TOKEN` (`os.environ.get('NEON_TOKEN')`), passed to `neonutilities`. Never printed or written to notebook output. NEON requires tokens for all downloads.
8. **New notebook:** `scripts/archive/clbj_rf_classification_v2.ipynb` (64 cells). Phase 1 notebook remains as verified parity reference.
9. **OOB error:** Phase 2 reports out-of-bag error from `classifier.explain()` (fixes Phase 1 problem #6).

## Phase 3 (notebook v3): decisions and results (2026-11-25)

Note: the notebook numbering (v1, v2, v3, v4) does not match the numbered list in "Phases" above. Notebook v1 is the parity port. Notebook v2 is the VST-based workflow. Notebook v3 is the cross-validation. Notebook v4 is planned.

**Data facts (checked 2026-11-25, NEON Data API, DP1.10098.001 at CLBJ).**

- `vst_apparentindividual` for 2022-04 to 2022-05 has 156 records, all with `eventID` = `vst_CLBJ_2021`, dated from 2022-04-06. They cover two plots: `CLBJ_036` (79) and `CLBJ_043` (77). Only `CLBJ_043` has georeferenced stems that pass the filters, so only one plot is usable.
- `vst_mappingandtagging` has coordinates for 830 stems in 48 plots, but the stems have no filter attributes in the April and May download.
- The download for 2022-04 to 2022-12 has 412 apparent individual records (345 individuals): 156 from `vst_CLBJ_2021` and 256 from `vst_CLBJ_2022` (dates to 2022-11-22). 65 stems in 5 plots pass the filters (`CLBJ_002`, `CLBJ_003`, `CLBJ_004`, `CLBJ_006`, `CLBJ_043`).
- Stems by species (plots): QUST 41 (5), JUVI 9 (2), ULCR 7 (2), QUMA3 6 (3), PRME 1 (1), ULAL 1 (1).

**Decisions.**

1. **VST bouts: 2022-04 to 2022-12.** This replaces decision 2 of Phase 2 (spring bouts only). Reason: the spring records give one usable plot, and plot-level validation needs several. Cost: some attributes (`plantStatus`, `canopyPosition`, `height`) are up to six months after the AOP flight.
2. **Filters (supersedes Phase 2 decision 4):** `plantStatus` contains "Live", `canopyPosition` in ["Full sun", "Partially shaded", "Mostly shaded"], `height >= 1`, valid stem distance and azimuth. The strict filter leaves too few stems. The relaxed filter keeps some understory stems that the sensor may not see. The most recent apparent individual record is used for each individual.
3. **Species rule:** keep species with at least 5 stems in at least 2 plots. This drops PRME and ULAL and keeps QUMA3.
4. **Non-tree classes (supersedes Phase 2 decision 5):** 10 manually selected points for each of GRSS, WATR, and SHADE. The user selected them quickly, by visual examination of the natural-color composite of the 2022 reflectance image. The threshold masks played no part in the selection, and the classifier does not use them. The points are not a probability sample and are not separated by plot.
5. **Validation: leave-one-plot-out cross-validation** (5 folds) instead of one 80/20 split of plots. With 5 plots, one test plot makes the accuracy depend on the plot choice. Non-tree points have no plot. They are assigned to the folds at random, with equal numbers of each class in each fold. Their spatial autocorrelation remains.
6. **One class lookup table.** Tree species 0 to 3 (alphabetical), GRSS 7, WATR 8, SHADE 9.

**Status of the six problems of the JavaScript script.**

| # | Problem | Status in notebook v3 |
|---|---|---|
| 1 | No-data (-9999) not masked in the classification input | Not done. One of 93 reference points fell on a masked pixel and was dropped at sampling. |
| 2 | Points outside the airshed dropped without a message | Not examined in v3. |
| 3 | Classes too small to split | Done by the species rule (decision 3). |
| 4 | Stems of one plot in training and test sets | Done for tree classes (decision 5). Not done for non-tree classes. |
| 5 | Understory stems not visible from the air | Not solved. The filters were relaxed (decision 2). |
| 6 | Resubstitution accuracy reported as training accuracy | Done. The notebook reports the OOB error and the cross-validated accuracy. |

**Results.** 92 held-out points (63 tree stems, 29 non-tree). Overall accuracy 66.3%, kappa 0.517. Tree accuracy 52.4% (33 of 63). Predicting "QUST" for every tree gives 65.1%. Only QUST is predicted correctly. JUVI, QUMA3, and ULCR have 0% producer's and user's accuracy. Tree accuracy for each held-out plot: 14.3% (`CLBJ_004`, 7 stems) to 85.7% (`CLBJ_003`, 14 stems). Non-tree accuracy 96.6%. OOB accuracy 72.8%.

**Earlier claims that are withdrawn.** The Phase 2 notebook reported a test accuracy of 87.5% with a random split of stems. All 16 tree points were in one plot (`CLBJ_043`), so this value does not measure generalization to new locations. The first version of notebook v3 (commit `f2e83b6`) used a plot-level 80/20 split. With one tree plot, the split put all trees in the test set and none in the training set. The "60-75% expected accuracy" in the first documents of notebook v3 was a prediction without data and was wrong.

## Phase 4 (notebook v4): step-wise tests and results (2026-11-28)

The first version of notebook v3 has the threshold cells removed (commit `be2ac5b`). Notebook v4 is a copy of v3 with three settings. Each run used the same leave-one-plot-out cross-validation (5 folds, 92 held-out points, 63 tree stems). The baseline "all QUST" gives 65.1% (41 of 63).

| Run | Tree accuracy | Overall accuracy | Kappa | Rare stems correct (of 22) |
|---|---|---|---|---|
| `BUFFER_M = 0`, all bands (v3) | 52.4% (33) | 66.3% | 0.5165 | 0 |
| `BUFFER_M = 2`, all bands | 55.6% (35) | 66.3% | 0.5224 | 0 |
| `BUFFER_M = 3`, all bands | 54.0% (34) | 67.4% | 0.5470 | 0 |
| `BUFFER_M = 2`, oversampling | 54.0% (34) | 64.1% | 0.5113 | 1 |
| `BUFFER_M = 2`, stride 5 (78 bands) | 52.4% (33) | 65.2% | 0.5096 | 0 |
| `BUFFER_M = 2`, stride 10 (40 bands) | 55.6% (35) | 66.3% | not recorded | 0 |
| `BUFFER_M = 2`, importance (30 bands) | 52.4% (33) | 66.3% | 0.5295 | 1 |

**Settings.**
- `BUFFER_M`: radius of the window (m). The predictors are the mean of the pixels in the window (`reduceRegions`, mean reducer, scale 1). `0` is the single pixel of v3.
- `OVERSAMPLE`: adds random copies of the training samples of the rare tree classes, until each tree class has as many samples as the largest tree class. It runs on the training samples of each fold only.
- `BAND_SELECTION`: `'all'`, `'stride'` (every `BAND_STRIDE`-th reflectance band plus the CHM), or `'importance'` (top `N_TOP_BANDS` bands, selected again in each fold from the training samples only).

**Findings.**
1. No setting beats the baseline. The range of 33 to 35 correct tree stems is inside the noise of 63 stems. A formal test was not done.
2. The window size gives no clear trend. The number of QUMA3 stems that the classifier labels GRSS rises with the window (1, 3, 4 stems for 0, 2, 3 m). The cause is not tested.
3. Oversampling reduces the number of rare stems labeled QUST (20, 16, 11 of 22) but does not make them correct. The classifier then also confuses GRSS and QUMA3 in both directions (3 stems each way). The oversampling copies the same 1 to 5 stems of a rare class.
4. 40 bands give the same tree accuracy as 382 bands. The number of bands is probably not the limit.
5. The importance ranking is unstable. The top-30 bands came from 115 different bands in 5 folds. No band was in all folds. The CHM was chosen in 4 of 5 folds.
6. The probable limit is the data, not the settings: JUVI 9, QUMA3 6, and ULCR 7 stems in 2 to 4 plots. This is not proven.

**Decision (2026-11-28).** Report the result with its limits in the Discussion of notebook v4. Final settings: `BUFFER_M = 2`, `OVERSAMPLE = False`, `BAND_SELECTION = 'stride'` with `BAND_STRIDE = 10`. Reason for the band setting: the same tree accuracy as all bands, with fewer predictors.

Items that remain open from the list of the JavaScript problems: no-data masking in the classification input, airshed handling, hyperparameter tuning, class probability maps.

## Phase 5 (notebook v5): more stems of the rare species (2026-11-30)

Aim: test if more stems of JUVI, QUMA3, and ULCR raise the tree accuracy above the baseline.

**Data facts (checked 2026-11-30 with `scripts/vst_bout_check.py`, NEON Data API, DP1.10098.001 at CLBJ, all years).**

- The CLBJ plots are **not** measured every year. About 5 plots are measured every year. The other plots are measured in some years only.
- Bouts (apparent individual table): 2016: 47 plots. 2017, 2018, 2019: 29 plots each. 2020: 5. 2021 (`vst_CLBJ_2021`, 2021-11-22 to 2022-04-06): 13. 2022 (November): 5. 2023: 5. 2024: 21. 2025: 5.
- The AOP flight at CLBJ in 2022 was on 2022-05-06 (date from the user; the Earth Engine image has no date property, and the NEON Data API confirms only the month).
- The Phase 3 download (2022-04 to 2022-12) missed the first part of `vst_CLBJ_2021` (2021-11 to 2022-03). That part holds the records of 13 plots, 160 to 190 days before the flight.
- For each individual, we took the record that is closest to the flight. 853 individuals have a record within 200 days. No individual has a closest record between 200 and 365 days, so any window from 200 to 365 days gives the same stems.
- Stems that pass the Phase 3 filters (plot count in parentheses): QUST 79 (9), QUMA3 29 (6), JUVI 26 (5), ULCR 10 (4), SILA20 5 (2). PRAN3 (23 stems) and CODR (19 stems) are in one plot each, so the species rule drops them.
- Heights: SILA20 median 1.3 m (4 of 5 stems are saplings). QUMA3 median 7.3 m, QUST 8.0 m. With a strict filter (Full sun or Open grown, height of 3 m or more), JUVI has 0 stems, QUMA3 3, and ULCR 1.
- Of the individuals, 1,028 have a record in one calendar year only.

**Decisions.**

1. **VST window:** download from 2021-11 to 2022-12. Keep the apparent individual record that is closest to `FLIGHT_DATE` for each individual. Use only individuals with a record at most `MAX_DAYS_FROM_FLIGHT = 200` days from the flight. `plantStatus` of this record decides if the individual is alive.
2. The Phase 3 filters and species rule do not change. The species rule now keeps five species (SILA20 is new).
3. Final settings of v5: `BUFFER_M = 2`, `OVERSAMPLE = False`, `BAND_SELECTION = 'stride'`, `BAND_STRIDE = 10`.
4. The bug in the first version of the check script (`groupby().first()` mixed fields of different records) is fixed. Do not use `groupby().first()` to select a record.

**Results** (149 tree stems in 10 plots, 178 held-out points, leave-one-plot-out cross-validation, 10 folds).

| Run | Baseline | Tree accuracy | Overall accuracy | Kappa | Rare stems correct (of 70) |
|---|---|---|---|---|---|
| v4 final settings (63 stems, 5 plots, for comparison) | 65.1% (41) | 55.6% (35) | 66.3% | not recorded | 0 of 22 |
| v5, `OVERSAMPLE = False` | 53.0% (79) | 52.4% (78) | 59.0% | 0.3945 | 9 |
| v5, `OVERSAMPLE = True` | 53.0% (79) | 42.3% (63) | 50.0% | 0.3388 | 14 |

- No setting beats the baseline. Without oversampling, the difference is 1 stem. The standard error of one accuracy value is about 4 percentage points (larger in fact, because stems in a plot are not independent). A formal test was not done.
- JUVI is partly recognized without oversampling: 9 of 26 stems, user's accuracy 60.0%. QUMA3 (29 stems), ULCR (10), and SILA20 (5) have 0 correct stems. 24 of 29 QUMA3 stems go to QUST. Both are oaks. The cause is not tested.
- The number of stems is not the only limit: QUMA3 has nearly as many stems as JUVI and is not recognized.
- SILA20 is probably not visible (saplings). 4 of 5 stems go to GRSS. Not compared with the CHM.
- Oversampling makes the result worse (net 15 stems fewer): QUST loses 20 correct stems, the rare species gain 5. SILA20 copies make 2 GRSS points and 1 SHADE point predicted as SILA20. One run for each setting. The random seed was not changed, so the variation is unknown.
- Tree accuracy per held-out plot (no oversampling): 0.0% (`CLBJ_035`, 4 stems) to 92.9% (`CLBJ_003`, 14 stems).
- Non-tree accuracy 27 of 29 (93.1%). One SHADE point had no valid pixel.

**Open risks of the v5 data.** The records of `vst_CLBJ_2021` are from winter, 160 to 190 days before the flight. A tree can die in that time. I do not know how NEON assigns `plantStatus` to leafless deciduous trees (check the user guide of DP1.10098.001). Positions were not checked against the NEON location API beyond the geoNEON formula. The taxon is from `vst_mappingandtagging`, and `vst_identificationHistory` was not used.

**Options not tested.** Merge QUST and QUMA3 into "Quercus" (108 stems, baseline 72%). Merge the rare species into "other trees". Raise the minimum height to remove invisible stems (SILA20 then falls below the species rule). Repeat the runs with other random seeds.

**Next candidate: another NEON site.** 153 images exist in `HSI_REFL/002` (2017 to 2026). Count the usable stems for each species and site with the same filters and the same rule (at least 5 stems in at least 2 plots) in a separate script. This tells us which sites support the leave-one-plot-out design. It does not tell us the accuracy. A new site needs its own flight date, UTM zone, non-tree points, and site assets (see `docs/handoffs/HANDOFF-2026-11-30.md`).

### Site survey result (2026-11-30, `scripts/vst_site_survey.py`, flight dates from `data/aop_flight_dates.csv`)

The user ran the survey for all 54 sites of `HSI_REFL/002` (153 images). 35 sites gave rows (101 site-years). The other sites have no VST data (aquatic sites) or no flight date. In 16 site-years, no species passes the species rule. The column `unmapped` is 0 in all rows. These are counts of stems, not accuracies.

Few site-years have many stems for every species. Filter: at least 4 species, at least 10 plots, and at least 15 stems for every kept species.

| Site, year | Flight date | Species | Stems | Plots | Baseline | Fewest stems of one species |
|---|---|---|---|---|---|---|
| RMNP 2025 | 2025-08-17 | 7 | 890 | 24 | 0.41 | 54 |
| WREF 2022 | 2022-07-12 | 5 | 506 | 18 | 0.37 | 16 |
| NIWO 2023 | 2023-08-07 | 4 | 596 | 15 | 0.39 | 16 |
| BONA 2024 | 2024-07-16 | 4 | 428 | 14 | 0.51 | 16 |

- RMNP 2025: PICOL 367 stems (19 plots), ABLAL 137 (8), PSME 120 (13), PIEN 87 (11), POTR5 69 (7), PIPOS 56 (9), PIFL2 54 (9). Median height 10.2 m. The survey is 9 days wide. The CSV date and the file-name date differ by 3 days. The VST data of 2025 are provisional.
- Sites with more stems have species with few stems: HARV 2025 (11 species, 928 stems, 20 plots; fewest stems 6), TALL 2024 (19 species, 880 stems, 35 plots; fewest 6), UNDE 2022 (12 species, 654 stems; fewest 5), BART 2024 (8 species, 773 stems; fewest 12). They have the same limit as CLBJ for the rarest species.
- RMNP 2025 has 7 species, so the class labels 0 to 6 do not collide with the non-tree labels 7, 8, and 9. A site with more than 7 species needs new labels.
- 24 plots mean 24 folds and 24 classifiers for each run. I did not measure the Earth Engine compute use. Grouping several plots in one fold is an option.

**Date conflicts between the CSV and the file names of DP1.30006.001** (the script used the CSV): GRSM 2022 (132 days), RMNP 2022 (39), SOAP 2023 (31), RMNP 2023 (22), NIWO 2023 (14), DEJU 2024 (12). Not resolved. RMNP 2023 and NIWO 2023 also have wide surveys (65 and 29 days). The row `D12 YELL 2024` of the CSV has the dates of 2022. STEI 2017 still has 0 usable stems from 1,162 individuals (cause unknown).

### Decision: WREF 2022 (2026-11-30)

The user rejected RMNP 2025: only 25% of the flight area was collected with less than 10% cloud cover. WREF 2022 has 100% of the area under less than 10% cloud cover. The image band `Weather_Quality_Indicator` agrees: the value is 1 (less than 10% cloud cover) for all pixels of the WREF TOS boundary. The cloud cover is not part of the survey script. The survey could read this band for every site-year. The user decided that this is not necessary, because the user checks cloud cover in the GEE data viewer app.

Facts of WREF 2022 (cached VST data and Earth Engine, checked 2026-11-30):
- The image `2022_WREF_5` has 442 bands. The band `Acquisition_Date` gives 20220712 to 20220714 over the TOS boundary (mode 20220712). The band `Acquisition_Date` of `2022_CLBJ_6` gives 20220506, which is the date of the user. This band is a source of the flight date for every image.
- The band `Cast_Shadow` marks only terrain shadow (45 of about 419,000 pixels at 10 m). It does not mark tree shade.
- 506 stems in 18 plots after the species rule: TSHE 189, PSMEM 164, ABAM 115, THPL 22, TABR2 16. The VST records are 71 to 125 days from the flight (median 97).
- Only 42 stems (8%) are in full sun. Of TSHE, 98 of 189 stems are mostly shaded. Median heights: PSMEM 27.5 m, TSHE 13.9 m, ABAM 11.5 m. With a strict filter (Full sun or Open grown, 3 m or more): PSMEM 34, TSHE 5, ABAM 3.
- Hypothesis (not tested): the sensor sees the top of the canopy, so the spectrum at a shaded TSHE or ABAM stem can be the spectrum of a PSMEM crown. The classifier then labels shaded stems with the overstory species. The new notebook reports the accuracy by canopy position and by height divided by the CHM.
- The user needs more shaded spectra (more SHADE points) for the training and test sets. With 18 plots, each class needs at least 18 points (one for each fold), and 36 points is better.

Notebook: `scripts/archive/wref_rf_classification_v1.ipynb` (see `docs/RUN_CODE.md`, section 6.8). Not run yet.

### WREF 2022 results, tree only (2026-11-30)

18 folds (one for each plot), 504 stems (ABAM 115, PSMEM 162, TABR2 16, THPL 22, TSHE 189), 40 bands (every 10th band + CHM), no oversampling. Baseline "all TSHE" 37.5% (189 stems).

| Run | Tree accuracy | Difference to baseline | Kappa | ABAM | PSMEM | TSHE | TABR2, THPL |
|---|---|---|---|---|---|---|---|
| `BUFFER_M = 2` | 39.9% (201) | +2.4 points (12 stems) | 0.118 | 33.0% | 40.1% | 51.9% | 0% |
| `BUFFER_M = 5` | 37.7% (190) | +0.2 points (1 stem) | 0.086 | 42.6% | 37.7% | 42.3% | 0% |

(Columns ABAM to TSHE: producer's accuracy.)

- Neither window beats the baseline in a way that is outside the noise. The larger window is not better (11 stems fewer than `BUFFER_M = 2`). Position error and crown size are therefore not the only limit. This is not proven.
- `BUFFER_M = 2`: full sun 61.9% (42 stems, 34 of them PSMEM), partially shaded 38.3% (274), mostly shaded 37.2% (188). `BUFFER_M = 5`: 52.4%, 38.3%, 33.5%. Shaded stems are labeled TSHE most. PSMEM is the label of 26% to 31% of the shaded stems only (`BUFFER_M = 2`).
- Plots 001 to 014 (294 stems) have 33.0% (`BUFFER_M = 2`) and 37.1% (`BUFFER_M = 5`). Plots 073 to 077 (210 stems) have 49.5% and 38.6%. TSHE is 29.6% and 48.6% of the stems of these two groups. With `BUFFER_M = 2`, the plot differences follow the species composition. With `BUFFER_M = 5`, the difference between the groups disappears. `WREF_002` (42 stems): 11.9% and 23.8%.
- Ratio of VST height to CHM: the groups depend on the window, because the CHM is a window mean. With `BUFFER_M = 5`, only 178 stems (35%) have a ratio from 0.8 to 1.2 (239, 47%, with `BUFFER_M = 2`). The accuracy rises with the ratio (33.0%, 37.0%, 38.2%, 42.9%). The two tables are not comparable.
- Not done: a random split of the stems (`CV_MODE`), `MIN_HEIGHT_CHM_RATIO`, all bands, runs with non-tree classes. The results of each run are in `output/runs/` (not tracked by git).

### Decision: clean tutorial notebook (2026-11-30)

The user decided that the project notebooks have too many tests for a tutorial. The tutorial keeps the non-tree classes, because creating reference points by hand is a typical step when no field data exist. The tests (window size, oversampling, band selection, visibility tables, `CV_MODE`) stay in the project documents and in the older notebooks.

- `scripts/clbj_rf_classification_tutorial.ipynb`: CLBJ, v5 data and final settings, no tests (see `docs/RUN_CODE.md`, section 6.9).
- The WREF notebook (`scripts/archive/wref_rf_classification_v1.ipynb`) is an optional second example (decision of the user, 2026-12-03). It is in `scripts/archive/`. The WREF non-tree points were not selected. The WREF tree-only results are above.
- Open decision: which site is the main site of the tutorial (CLBJ, which is ready, or WREF, which needs at least 18 non-tree points for each class). The clean notebook exists for CLBJ only.
