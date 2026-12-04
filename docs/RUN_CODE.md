# How to run the code

## 1. Requirements

- Anaconda or Miniconda.
- A Google account with access to Google Earth Engine (GEE).
- A Google Cloud project that is registered for Earth Engine. Find the project ID in the GEE Code Editor (profile icon, top right).

## 2. Make the conda environment

Run these commands from the repository root, in Anaconda Prompt or another terminal with conda:

```bash
conda env create -f environment.yml
conda activate neon-gee-rf
```

If `environment.yml` changes, update the environment:

```bash
conda env update -f environment.yml --prune
```

## 3. Authenticate with Earth Engine

Do this one time on each computer. The command opens a browser. Sign in with the Google account that has Earth Engine access.

```bash
conda activate neon-gee-rf
earthengine authenticate --auth_mode=localhost
```

Use `--auth_mode=localhost`. If the Google Cloud SDK (`gcloud`) is installed, the default mode is `gcloud`, and Google can block it with "This app is blocked". If port 8085 is in use, use `--auth_mode=localhost:0`. Do not use `--auth_mode=notebook`, because its credentials expire after 7 days.

The command writes the credentials to `~/.config/earthengine/credentials`. All Earth Engine Python installations on the computer use this one file, in all conda environments. If valid credentials already exist, the command does nothing. To replace valid credentials (for example, to change the Google account), add `--force`.

## 4. Test the connection

Replace `<project-id>` with your Cloud project ID:

```bash
python -c "import ee; ee.Initialize(project='<project-id>'); print(ee.String('Earth Engine OK').getInfo())"
```

The command must print `Earth Engine OK`.

## 5. Use the environment

**Option A: VS Code**

1. Open a `.ipynb` notebook or a `.py` file.
2. Select the kernel or interpreter `neon-gee-rf`.

**Option B: JupyterLab**

1. Activate the environment and start JupyterLab:
   ```bash
   conda activate neon-gee-rf
   jupyter lab
   ```
2. A browser window opens. Navigate to the notebook file and open it.
3. The kernel is `neon-gee-rf` (Python 3.11).

## 6. Scripts

The tutorial notebook is `scripts/clbj_rf_classification_tutorial.ipynb` (section 6.9). The notebooks of sections 6.1 to 6.5 and 6.8 are in `scripts/archive/`. They are the project record. The CLBJ notebooks do not read or write local files, so the move did not change them. The WREF notebook finds the repository folder (the folder with `environment.yml`), so it still saves to `output/runs/`.

For each new script, add a section with:

- Purpose.
- Inputs (files in `data/` or GEE asset IDs).
- The command to run it.
- Outputs (files in `output/` or GEE exports).

### 6.1 `scripts/archive/clbj_rf_classification.ipynb`

**Purpose.** Phase 1 (parity port) of the CLBJ random forest classification. The notebook is a Python port of the GEE Code Editor script `scripts/CLBJ_Random_Forest_modified_4.js`. It classifies 7 woody plant species and 3 land cover classes (grassland, water, shade) at CLBJ in 2017. It uses a `smileRandomForest(100)` classifier on 381 reflectance bands plus the canopy height model (CHM), and an 80/20 per-class split of the reference points. The accuracy numbers must match the JavaScript console output.

**Inputs (GEE asset IDs).**

- `projects/neon/AOP_NEON_Plots/CLBJ_veg_2017_filtered` (reference points)
- `projects/neon/AOP_TOS_Boundaries/D11_CLBJ_TOS_dissolve` (TOS boundary)
- `projects/neon/Airsheds/CLBJ_90percent_footprint` (airshed boundary)
- `projects/neon/DP3-30024-001_DEM` (DTM and CHM, filter `Type`)
- `projects/neon/DP3-30006-001_SDR` (reflectance)

**How to run.**

1. Complete sections 2 and 3 above (conda environment and Earth Engine authentication).
2. In VS Code, open `scripts/archive/clbj_rf_classification.ipynb` and select the `neon-gee-rf` kernel.
3. In the setup cell, set `PROJECT_ID` to your own Google Cloud project ID.
4. Run the cells in order (Run All). The sampling, training, and accuracy cells run on the Earth Engine servers. Their run time and EECU use are not measured yet.

**Outputs.** The notebook writes no files. It prints the point counts for each class, the training accuracy, the test confusion matrix (as a pandas table with `taxonID` labels), the overall accuracy, the kappa coefficient, and the producer's and user's accuracy. It also shows three interactive `geemap` maps (input layers, reference points for each class, and the classified image with the reference points).

### 6.2 `scripts/archive/clbj_rf_classification_v2.ipynb`

**Purpose.** Phase 2 of the CLBJ random forest classification. This notebook uses 2022 BRDF-corrected reflectance data (`HSI_REFL/002`) and builds training data from NEON vegetation structure (VST) field data (DP1.10098.001). It downloads VST data from April and May 2022, computes stem geographic coordinates using the geoNEON formula and NEON location API, filters to live trees with full sun exposure and height >= 3 m, generates non-tree classes (grassland, water, shade) using threshold-based methods on NDVI and CHM, trains a `smileRandomForest(100)` classifier on 381 reflectance bands plus CHM, and evaluates accuracy with out-of-bag error and an independent test set.

**Inputs.**

NEON API data products:
- DP1.10098.001 (Woody plant vegetation structure) - downloaded from NEON API for site CLBJ, bouts 2022-04 and 2022-05

GEE asset IDs:
- `projects/neon-prod-earthengine/assets/Feature_Collections/90percent_footprint` (airshed boundaries, all sites)
- `projects/neon-prod-earthengine/assets/Feature_Collections/terrestrialSamplingBoundaries` (TOS boundaries, all sites)
- `projects/neon-prod-earthengine/assets/CHM/001` (canopy height models)
- `projects/neon-prod-earthengine/assets/HSI_REFL/002/2022_CLBJ_6` (BRDF-corrected reflectance)

**Prerequisites.**

1. Complete sections 2 and 3 (conda environment and Earth Engine authentication).
2. Set the `NEON_TOKEN` environment variable with your NEON API token:
   - Get a token from your NEON user account (https://data.neonscience.org/)
   - Windows: Set a user environment variable `NEON_TOKEN` with your token value
   - Linux/Mac: Add `export NEON_TOKEN='your-token'` to `~/.bashrc` or `~/.bash_profile`
3. Never commit the token to Git. The token is read from the environment only.

**How to run.**

1. In VS Code or JupyterLab, open `scripts/archive/clbj_rf_classification_v2.ipynb` and select the `neon-gee-rf` kernel.
2. In the setup cell, set `PROJECT_ID` to your own Google Cloud project ID.
3. Run the cells in order (Run All). The VST download takes 1-2 minutes. Querying the NEON location API for plot point coordinates takes a few minutes due to API rate limits (one request per plot-point combination). Sampling, training, and classification run on the Earth Engine servers.

**Outputs.** The notebook writes no files. It prints the VST record counts, species counts, threshold mask point counts, class lookup table, total training point counts, out-of-bag error and accuracy, training resubstitution accuracy (for comparison with Phase 1), test set overall accuracy and kappa, confusion matrix, and per-class producer's and user's accuracy. It shows four interactive `geemap` maps: input data layers (reflectance RGB, CHM, boundaries), threshold masks for non-tree classes, reference points by class, and the classified image with reference points overlay.

### 6.3 `scripts/archive/clbj_rf_classification_v3.ipynb`

**Purpose.** Phase 3 of the CLBJ random forest classification. The notebook uses the same 2022 BRDF-corrected reflectance data as Phase 2. It builds the tree training points from VST data of 2022-04 to 2022-12 and evaluates the classifier with leave-one-plot-out cross-validation. Each VST plot is one fold. The classifier trains on all other plots and predicts the held-out plot. This measures how well the classifier works at plots that it has not seen. A random split of stems puts stems of the same plot in the training and test sets, and it gives an accuracy that is too high.

**Inputs.**

NEON API data products:
- DP1.10098.001 (Woody plant vegetation structure) - downloaded from the NEON API for site CLBJ, bouts 2022-04 to 2022-11 (`startdate='2022-04'`, `enddate='2022-12'`). The April and May records of the apparent individual table cover only two plots. The November bout adds more plots.

GEE asset IDs: the same as Phase 2 (section 6.2).

**Prerequisites.** Same as Phase 2 (section 6.2), including the `NEON_TOKEN` environment variable.

**How to run.**

1. In JupyterLab, open `scripts/archive/clbj_rf_classification_v3.ipynb` and select the `neon-gee-rf` kernel.
2. In the setup cell, set `PROJECT_ID` to your own Google Cloud project ID.
3. Use Kernel > Restart Kernel and Run All Cells. The location queries take a few minutes. The cross-validation trains one random forest for each plot (5 classifiers), so it takes longer than the single classifier in Phase 2. I did not measure the run time or the Earth Engine compute use.

**Outputs.** The notebook writes no files. It prints:
- the number of stems by species and plot, and the species that the notebook drops (fewer than 5 stems or fewer than 2 plots);
- the class lookup table and the number of points in each class;
- the cross-validation design (held-out plot and stems in each fold);
- the out-of-bag error and accuracy, and the resubstitution accuracy of the classifier trained on all points;
- the accuracy of each fold, the pooled confusion matrix, the overall accuracy, kappa, and the producer's and user's accuracy of each class.

It shows four interactive `geemap` maps: input data layers, the manually selected non-tree points, reference points by class, and the classified image.

### 6.4 `scripts/archive/clbj_rf_classification_v4.ipynb`

**Purpose.** Work in progress. Copy of v3 with step-wise changes to improve the tree accuracy. Each step keeps the leave-one-plot-out cross-validation of v3, so the results are comparable. The step-wise tests are complete. The final settings (the defaults in the notebook) are `BUFFER_M = 2`, `OVERSAMPLE = False`, and `BAND_SELECTION = 'stride'` with `BAND_STRIDE = 10` (40 bands). The expected tree accuracy with these settings is 55.6% (35 of 63 stems). The baseline is 65.1%.

**Step 1: window mean.** The setting `BUFFER_M` (cell "Extract Predictor Values", Step 4) sets the radius in meters. The predictors of each reference point are the mean of all pixels within this radius. `BUFFER_M = 0` gives the single-pixel method of v3. `BUFFER_M = 2` is the v4 setting.

**Step 2: oversample the rare species.** The setting `OVERSAMPLE` (cell "Balance the Training Data", Step 4) switches the balancing on or off. If it is `True`, the function `balance_training` adds random copies of the training samples of the rare tree classes. Each tree class then has as many samples as the largest tree class of the same training set. The function runs on the training samples of each fold only. The held-out samples do not change. The non-tree classes are not oversampled. `OVERSAMPLE = False` gives the result of step 1. Result of 2026-11-28 with `OVERSAMPLE = True`: tree accuracy 54.0% (34 of 63), overall accuracy 64.1%. Step 2 did not improve the result, so the default is now `False`.

**Step 3: fewer predictor bands.** The setting `BAND_SELECTION` (cell "Choose the Predictor Bands", Step 4) has three values. `'all'` uses all 382 bands. `'stride'` uses every `BAND_STRIDE`-th reflectance band and the CHM. `'importance'` uses the `N_TOP_BANDS` bands with the highest importance. The cross-validation selects the bands again in each fold, from the training samples only. This keeps the held-out plot out of the selection. The cell after the comparison cell shows how many bands each fold used and how many bands all folds share.
**Inputs, prerequisites, and how to run.** Same as v3 (section 6.3).

**How to compare runs.** All runs use `BUFFER_M = 2` and `OVERSAMPLE = False`, except where noted. The result is the tree accuracy (63 stems).
1. `BUFFER_M = 0`, `BAND_SELECTION = 'all'`: 52.4% (33). This must match v3. If it does not, stop and find the cause.
2. `BAND_SELECTION = 'all'`: 55.6% (35).
3. `OVERSAMPLE = True`, `BAND_SELECTION = 'all'`: 54.0% (34).
4. `BAND_SELECTION = 'stride'`, `BAND_STRIDE = 5`: 52.4% (33). `BAND_STRIDE = 10`: 55.6% (35).
5. `BAND_SELECTION = 'importance'`, `N_TOP_BANDS = 30`: 52.4% (33). This run trains one more classifier in each fold, so it takes longer.
6. `BUFFER_M = 3`, `BAND_SELECTION = 'all'`: 54.0% (34).

Read the cell "Compare the Tree Accuracy with the Baseline" after each run. It prints the tree accuracy, the baseline, and the difference. A difference of 1 to 2 stems is inside the noise.

**Smoke test (2026-11-28).** The window-mean extraction ran on 2 points with `BUFFER_M` = 0 and 2. Both returned 429 properties (426 bands, CHM, `class`, `fold`). I did not run the full notebook.

**Smoke test of step 2 (2026-11-28).** The function `balance_training` ran on a synthetic `FeatureCollection` (class counts 5, 2, 33, 1 for the tree classes and 8 for a non-tree class). The counts after balancing were 33, 33, 33, 33, and 8. I did not run the full notebook.

**Smoke test of step 3 (2026-11-28).** The function `select_bands` ran in all three modes on a synthetic `FeatureCollection` (40 samples, 40 reflectance bands, the CHM, one informative band). `'all'` returned 41 bands, `'stride'` with a stride of 5 returned 9 bands, and `'importance'` with `N_TOP_BANDS = 5` returned 5 bands and ranked the informative band first. I did not run the full notebook.

### 6.5 `scripts/archive/clbj_rf_classification_v5.ipynb`

**Purpose.** Phase 5. Copy of v4 with its final settings, and with a new VST selection. v5 downloads VST data from 2021-11 to 2022-12. For each individual, it keeps the apparent individual record that is closest to the AOP flight (`FLIGHT_DATE = '2022-05-06'`). It uses only individuals with a record at most `MAX_DAYS_FROM_FLIGHT = 200` days from the flight. Both settings are in the VST download cell (Step 2). The result is 149 tree stems in 10 plots (JUVI 26, QUMA3 29, QUST 79, SILA20 5, ULCR 10), so there are 10 folds and five tree classes.

**Result of the run of 2026-11-30** (`BUFFER_M = 2`, `BAND_SELECTION = 'stride'`, `BAND_STRIDE = 10`).
- `OVERSAMPLE = False` (default): tree accuracy 52.4% (78 of 149), baseline 53.0% (79), overall accuracy 59.0%, kappa 0.3945.
- `OVERSAMPLE = True`: tree accuracy 42.3% (63 of 149), overall accuracy 50.0%, kappa 0.3388.

**Inputs, prerequisites, and how to run.** Same as v3 (section 6.3), including the `NEON_TOKEN` environment variable. The cross-validation trains one random forest for each plot (10 classifiers), so it takes longer than v3. I did not measure the run time or the Earth Engine compute use. The notebook stores no outputs.

**Smoke test (2026-11-30).** The VST download from 2021-11 and the new selection ran outside the notebook (without the location API step). They gave 194 stems in 11 plots before the species rule, with the same counts for each species as `scripts/vst_bout_check.py`.

### 6.6 `scripts/vst_bout_check.py`

**Purpose.** Phase 5 data check. It lists the VST bouts at CLBJ (all years), counts the plots for each year, and counts the stems that pass the Phase 3 filters for each species, with the record that is closest to the flight. It tests how far the records are from the flight, and how many stems a window of 90, 200, 365, 730, or 5000 days gives.

**Inputs.** DP1.10098.001 for site CLBJ, all years, from the NEON API. The `NEON_TOKEN` environment variable (read, never printed).

**How to run.**

```
conda run -n neon-gee-rf python scripts/vst_bout_check.py [FLIGHT_DATE]
```

`FLIGHT_DATE` is optional (format `YYYY-MM-DD`). The default is `2022-05-06`. The first run downloads the data (about 1 minute). Later runs read the cache.

**Outputs.** Printed tables. CSV files in `data/vst_clbj/` (git does not track them). The file names start with the site code: `CLBJ_vst_apparentindividual.csv`, `CLBJ_vst_mappingandtagging.csv`, `CLBJ_vst_perplotperyear.csv` (raw NEON tables), and `CLBJ_closest_record_per_individual.csv` (the closest record to the flight for each individual, with the filter flags). The folder also has a `README.txt` that names the site and the data product. Older runs used names without the prefix. The script renames those files when it starts. To download again, delete the folder `data/vst_clbj/`.

### 6.7 `scripts/vst_site_survey.py`

**Purpose.** Phase 5, site selection. It counts the usable VST stems for each species, site, and AOP year, with the rules of notebook v5 (record closest to the flight, at most 200 days away; same filters; species rule of at least 5 stems in at least 2 plots). It shows which sites can support the leave-one-plot-out design. It does **not** measure the classification accuracy.

**Inputs.** The list of images in `HSI_REFL/002` (Earth Engine), the CSV of survey dates `data/aop_flight_dates.csv` (see below), the flight months (NEON Data API, DP3.30006.002), and the VST data (DP1.10098.001) of each site. The `NEON_TOKEN` environment variable (read, never printed). Set `EE_PROJECT` at the top of the script to your own Cloud project.

**How to run.**

```
conda run -n neon-gee-rf python scripts/vst_site_survey.py
conda run -n neon-gee-rf python scripts/vst_site_survey.py --sites CLBJ HARV
```

The first command runs all sites (about 50 downloads; I did not measure the run time or the download size). The second command runs the listed sites only. The script saves each download in `data/vst_survey/<SITE>_<first month>_<last month>/` (for example `WREF_2021-12_2026-02/`), so a second run does not download again. Each folder has the raw tables `<SITE>_vst_apparentindividual.csv` and `<SITE>_vst_mappingandtagging.csv`, and a `README.txt` with the site, the data product, and the download window. Caches of older runs had file names without the site code. The script renames those files when it reads the cache.

**Outputs.** A printed table and two CSV files in `output/` (git does not track them): `vst_site_survey.csv` (one row for each site and year) and `vst_site_survey_species.csv` (one row for each site, year, and species).

**Limits.**
- **Flight dates.** The file `data/aop_flight_dates.csv` (from the user) has the first and the last day of each survey for each site and year. Columns: `domain_site` (for example `D11 CLBJ`), `survey_year`, `survey_start`, `survey_end`, `survey_mid` (day of the year), `survey_width`. An empty date means that the site was not flown. The script uses the middle date between `survey_start` and `survey_end`. The column `flight_days` gives the width of the survey. If a survey is wide (RMNP 2023: 65 days; HEAL 2019: 55 days; BONA 2018: 48 days), a single middle date is a poor description of the flight. The script uses the dates of the file names of DP1.30006.001 (median date) or the 15th of the month only for site-years that are not in the CSV. The column `csv_vs_files_days` shows the difference between the CSV date and the file-name date, and the script prints a note if it is more than 5 days. The column `date_source` shows the source of each date.
- **Combined rows.** The CSV has the rows `D05 STEI-CHEQ` and `D05 STEI-TREE`. The script gives each row to both sites. STEI is in both rows, so STEI gets the union of the two surveys. I do not know which VST plots of STEI belong to which survey.
- **Possible error in the CSV.** The row `D12 YELL 2024` has the dates of 2022 (2022-06-22 to 2022-06-26). There is no YELL image of 2024 in `HSI_REFL/002`, so the script does not use this row. Check the row.
- The 200-day window cuts through a VST bout in some site-years, so the counts depend on the flight date. Example: CLBJ 2024 gave 49 stems (2 species) with the 15th of May as flight date, and 49 stems (3 species) with the date 2024-05-20. For CLBJ 2022 the gap between 200 and 365 days is empty, so the date does not matter. Check the column `individuals_in_window` of a candidate before you trust it.
- If a site was flown in more than one month of the same year, the script uses the first month only (the column `months_with_data` shows the number).
- Stem positions are not checked against the NEON location API.
- The filters keep short and shaded stems that the sensor may not see. Read the column `median_height`.
- The 2025 VST data are PROVISIONAL.
- Read the column `unmapped`. A high value means that many individuals in the window have no mapping record, so the stem counts are too low.

**Smoke test (2026-11-30, sites CLBJ, HARV, and STEI, with the CSV).** CLBJ 2022 (2022-05-06) gave 5 species, 149 stems, 10 plots, baseline 0.53. This is the same as notebook v5. Other rows: CLBJ 2025: 7 species, 191 stems, 17 plots, baseline 0.61. HARV 2025 (2025-08-28): 11 species, 928 stems, 20 plots, baseline 0.31. STEI 2025 (2025-06-28): 7 species, 754 stems, 15 plots, baseline 0.71. The CSV dates and the file-name dates differ by 0 to 4 days in these sites. STEI 2017 has 1,162 individuals in the window and 0 stems that pass the filters. I did not find out why. These counts are not accuracies. I did not run the other sites.

### 6.8 `scripts/archive/wref_rf_classification_v1.ipynb`

**Purpose.** Copy of notebook v5 for a new site: WREF (Wind River Experimental Forest, domain D16), flight year 2022. The method of v5 does not change (closest VST record to the flight, leave-one-plot-out cross-validation, `BUFFER_M = 2`, `OVERSAMPLE = False`, `BAND_SELECTION = 'stride'`). Reason for the site: see `docs/PLAN.md`, section "Site survey result". The 2022 flight is the only WREF flight with the whole area under less than 10% cloud cover (the band `Weather_Quality_Indicator` has the value 1 for all pixels of the TOS boundary).

**What is new compared with v5.**
- The settings `SITE`, `YEAR`, and `HSI_IMAGE_ID` (cell after the setup cell), and `FLIGHT_DATE` (VST download cell). The VST download window is computed from `FLIGHT_DATE` and `MAX_DAYS_FROM_FLIGHT`. The UTM zone is computed from the longitude of the airshed center. The variable names use `SITE_` instead of `CLBJ_`.
- A cell that prints the flight dates (band `Acquisition_Date`) and the cloud conditions (band `Weather_Quality_Indicator`) over the TOS boundary.
- The non-tree classes are optional. The lists in `non_tree_coords` are empty. A class with an empty list is dropped. If all lists are empty, the notebook classifies the tree species only. A class needs at least as many points as plots (the cell stops with an error otherwise). The notebook recommends two points for each plot.
- An optional cell that proposes candidate points for SHADE, GRSS, and WATR from thresholds on the reflectance and the CHM. The candidates are not labels. Check each one on the map.
- The property `canopyPosition` of each tree point, and the cells "Is Visibility the Limit?": accuracy by canopy position and by VST height divided by the CHM.
- The setting `MIN_HEIGHT_CHM_RATIO` (0 = off). It removes tree samples that are shorter than this fraction of the CHM at the stem position. It does not apply the species rule again.

- A cell at the end of Step 5 that saves the results of each run as CSV files in `output/runs/` (git does not track `output/`). The label of a run is made from its settings, for example `WREF_2022_buf2_stride10_cvplot_treeonly`. Files: `<label>_predictions.csv` (one row for each held-out point: plot, reference, predicted, canopy position, VST height, CHM), `_confusion.csv`, `_per_class.csv`, `_folds.csv`, `_by_position.csv`, `_by_ratio.csv`, `_stems_by_plot.csv`. It also adds one row to `output/runs/run_summary.csv` (settings, tree accuracy, baseline, kappa) for each label. A second run with the same settings replaces the files and the row of that label. The setting `RUN_NOTE` adds a remark to the row.

**Inputs, prerequisites, and how to run.** Same as v3 (section 6.3), including the `NEON_TOKEN` environment variable. The location queries run for every plot-point combination of the site and take several minutes. The cross-validation trains one random forest for each plot (18 classifiers). I did not measure the run time or the Earth Engine compute use. The notebook stores no outputs. Clear the outputs before you commit.

**CSV files for inspection outside Jupyter (added 2026-12-03).** The notebook saves three tables in `output/` (git does not track this folder). The file names start with the site and the year: `WREF_2022_vst_individuals.csv` (every individual with a VST record in the window; the column `used_in_classifier` shows the stems that passed the filters and the species rule), `WREF_2022_reference_points.csv` (the reference points with the class, fold, longitude, latitude, and the VST fields of the stems; the non-tree points have the IDs `GRSS_01`, `WATR_01`, `SHADE_01`, and so on), and, in the run files of `output/runs/`, `<label>_predictions.csv`, which now also has the `individualID`, the longitude, and the latitude of each held-out point.The notebook finds the repository folder (the folder with `environment.yml`). If it does not find it, it saves in `output/` in the current folder. I tested the cells with the cached CLBJ tables and a stub for the Earth Engine call (`all_points.getInfo()`). I did not run the new cells in Jupyter with Earth Engine, and I did not run the changed cross-validation cell.

**Smoke test (2026-11-30).** I ran the code cells from the setup to the predictor extraction in one Python session, with the location API cell skipped and with fake stem coordinates inside the TOS boundary. All cells ran without error. The VST selection gave 514 stems in 18 plots before the species rule, and 504 stems after it (ABAM 115, PSMEM 162, TABR2 16, THPL 22, TSHE 189). The survey script gave 506 stems (PSMEM 164). The 2 stems of difference probably come from the shorter download window (the latest mapping record can have another taxon). I did not check this. One fold ran with the new columns (`canopyPosition`, `height`, `CHM`). The candidate cell gave 60 candidates for SHADE, 26 for GRSS, and 0 for WATR. I did not run the location API cell, the cross-validation, or the maps with real stem positions.

### 6.9 `scripts/clbj_rf_classification_tutorial.ipynb`

**Purpose.** The clean tutorial notebook for CLBJ. It is v5 without the tests. It has the same data and the same final settings as v5, so the result should be the same as the v5 run of 2026-11-30: tree accuracy 52.4% (78 of 149 stems), baseline "all QUST" 53.0%, overall accuracy 59.0%, kappa 0.3945. **Confirmed by the user's run of 2026-11-30:** the accuracy of each fold, the pooled confusion matrix, the overall accuracy (0.5899), kappa (0.3945), and the tree accuracy against the baseline (52.35%, 78 of 149 stems, against 53.02%) are identical to the v5 run. The numbers in the Discussion are correct. I did not see the out-of-bag error, the accuracy of each class, or the maps of this run.

**What it has.**
- Setup, boundaries, CHM, and reflectance (2022, 381 bands + CHM).
- VST download from 2021-11 to 2022-12. For each individual, the record that is closest to the flight (`FLIGHT_DATE = '2022-05-06'`, at most `MAX_DAYS_FROM_FLIGHT = 200` days). The Phase 3 filters and the species rule (at least 5 stems in at least 2 plots).
- Stem positions with the geoNEON formula.
- Step 3: 30 non-tree points (GRSS, WATR, SHADE) selected by hand from the image.
- Leave-one-plot-out cross-validation (10 folds). Predictors: the mean in a window of `BUFFER_M = 2` m, every `BAND_STRIDE = 10`th reflectance band and the CHM (40 predictors).
- The classified map, the out-of-bag error, the confusion matrix, the producer's and user's accuracy, and the comparison with the baseline.

**What it does not have** (compared with v5): oversampling, band importance and other band selection modes, the comparison of runs, the resubstitution accuracy, and the cell with the bands of each fold. Window size, oversampling, and band selection were tested in v4 and v5. None of them beat the baseline.

**Inputs, prerequisites, and how to run.** Same as v3 (section 6.3), including the `NEON_TOKEN` environment variable. The location queries take several minutes. The cross-validation trains 10 classifiers. I did not measure the run time or the Earth Engine compute use. The notebook stores no outputs. Clear the outputs before you commit.

**CSV files for inspection outside Jupyter (added 2026-12-03).** The notebook saves three tables in `output/` (git does not track this folder). The file names start with the site and the year: `CLBJ_2022_vst_individuals.csv` (every individual with a VST record in the window; the column `used_in_classifier` shows the stems that passed the filters and the species rule), `CLBJ_2022_reference_points.csv` (the reference points with the class, fold, longitude, latitude, and the VST fields of the stems; the non-tree points have the IDs `GRSS_01`, `WATR_01`, `SHADE_01`, and so on), `CLBJ_2022_cv_predictions.csv` (one row for each held-out point: reference class, predicted class, `correct`, plot, fold, longitude, latitude, height). The notebook finds the repository folder (the folder with `environment.yml`). If it does not find it, it saves in `output/` in the current folder. I tested the cells with the cached CLBJ tables and a stub for the Earth Engine call (`all_points.getInfo()`). I did not run the new cells in Jupyter with Earth Engine, and I did not run the changed cross-validation cell.

**Smoke test (2026-11-30).** I ran the code cells from the setup to the predictor extraction in one Python session. I skipped the location API cell and used fake stem coordinates inside the TOS boundary. All cells ran without error. The counts match v5: 149 tree stems in 10 plots, 179 reference points, 178 samples after one shade point was dropped (no valid pixel in the window). One fold ran with the 40 predictor bands. I did not run the cross-validation, the maps, or the cells after the cross-validation.

### 6.10 `scripts/validate_stem_positions.R` and `scripts/compare_stem_positions.py`

**Purpose.** Check the stem positions of the notebooks (location API, then `easting + stemDistance × sin(azimuth)` and `northing + stemDistance × cos(azimuth)`, then `pyproj`) against the R package geoNEON (`getLocTOS`). The notebooks do not use geoNEON.

**Inputs.** The cache `data/vst_survey/<SITE>_<window>/<SITE>_vst_mappingandtagging.csv` (made by `vst_site_survey.py`). The R script needs the package geoNEON: `remotes::install_github("NEONScience/NEON-geolocation/geoNEON")`. `NEON_TOKEN` is optional (read, never printed).

**Commands.**

```
Rscript scripts/validate_stem_positions.R CLBJ 100 20
conda run -n neon-gee-rf python scripts/compare_stem_positions.py CLBJ
```

The R arguments are the site, the number of mapped records (0 = all), and the number of `tag only` records. The R script takes about 10 seconds for 120 records. The Python script queries the location API for each plot point. This is slow (several minutes) and the script keeps the answers in `output/<SITE>_point_locations.json`. If `pyproj` reports "no database context", start Python from an activated environment, or set `PROJ_DATA` to `<env>/Library/share/proj`.

**Outputs** (in `output/`, git does not track them): `<SITE>_geoNEON_stem_positions.csv`, `<SITE>_stem_position_comparison.csv`, `<SITE>_point_locations.json`.

**Result (2026-12-03, CLBJ, 100 random mapped records and 20 `tag only` records).** The positions of geoNEON and of the notebook method are the same: the largest horizontal difference is 0.0 m (the longitude and latitude differ by 6e-14 degrees at most). geoNEON gives no position for the 20 `tag only` records. The `adjCoordinateUncertainty` of geoNEON is 0.69 m to 0.77 m. I did not test the other 733 mapped records or another site.

