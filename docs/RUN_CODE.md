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

For each new script, add a section with:

- Purpose.
- Inputs (files in `data/` or GEE asset IDs).
- The command to run it.
- Outputs (files in `output/` or GEE exports).

### 6.1 `scripts/clbj_rf_classification.ipynb`

**Purpose.** Phase 1 (parity port) of the CLBJ random forest classification. The notebook is a Python port of the GEE Code Editor script `scripts/CLBJ_Random_Forest_modified_4.js`. It classifies 7 woody plant species and 3 land cover classes (grassland, water, shade) at CLBJ in 2017. It uses a `smileRandomForest(100)` classifier on 381 reflectance bands plus the canopy height model (CHM), and an 80/20 per-class split of the reference points. The accuracy numbers must match the JavaScript console output.

**Inputs (GEE asset IDs).**

- `projects/neon/AOP_NEON_Plots/CLBJ_veg_2017_filtered` (reference points)
- `projects/neon/AOP_TOS_Boundaries/D11_CLBJ_TOS_dissolve` (TOS boundary)
- `projects/neon/Airsheds/CLBJ_90percent_footprint` (airshed boundary)
- `projects/neon/DP3-30024-001_DEM` (DTM and CHM, filter `Type`)
- `projects/neon/DP3-30006-001_SDR` (reflectance)

**How to run.**

1. Complete sections 2 and 3 above (conda environment and Earth Engine authentication).
2. In VS Code, open `scripts/clbj_rf_classification.ipynb` and select the `neon-gee-rf` kernel.
3. In the setup cell, set `PROJECT_ID` to your own Google Cloud project ID.
4. Run the cells in order (Run All). The sampling, training, and accuracy cells run on the Earth Engine servers. Their run time and EECU use are not measured yet.

**Outputs.** The notebook writes no files. It prints the point counts for each class, the training accuracy, the test confusion matrix (as a pandas table with `taxonID` labels), the overall accuracy, the kappa coefficient, and the producer's and user's accuracy. It also shows three interactive `geemap` maps (input layers, reference points for each class, and the classified image with the reference points).

### 6.2 `scripts/clbj_rf_classification_v2.ipynb`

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

1. In VS Code or JupyterLab, open `scripts/clbj_rf_classification_v2.ipynb` and select the `neon-gee-rf` kernel.
2. In the setup cell, set `PROJECT_ID` to your own Google Cloud project ID.
3. Run the cells in order (Run All). The VST download takes 1-2 minutes. Querying the NEON location API for plot point coordinates takes a few minutes due to API rate limits (one request per plot-point combination). Sampling, training, and classification run on the Earth Engine servers.

**Outputs.** The notebook writes no files. It prints the VST record counts, species counts, threshold mask point counts, class lookup table, total training point counts, out-of-bag error and accuracy, training resubstitution accuracy (for comparison with Phase 1), test set overall accuracy and kappa, confusion matrix, and per-class producer's and user's accuracy. It shows four interactive `geemap` maps: input data layers (reflectance RGB, CHM, boundaries), threshold masks for non-tree classes, reference points by class, and the classified image with reference points overlay.

### 6.3 `scripts/clbj_rf_classification_v3.ipynb`

**Purpose.** Phase 3 of the CLBJ random forest classification. The notebook uses the same 2022 BRDF-corrected reflectance data as Phase 2. It builds the tree training points from VST data of 2022-04 to 2022-12 and evaluates the classifier with leave-one-plot-out cross-validation. Each VST plot is one fold. The classifier trains on all other plots and predicts the held-out plot. This measures how well the classifier works at plots that it has not seen. A random split of stems puts stems of the same plot in the training and test sets, and it gives an accuracy that is too high.

**Inputs.**

NEON API data products:
- DP1.10098.001 (Woody plant vegetation structure) - downloaded from the NEON API for site CLBJ, bouts 2022-04 to 2022-11 (`startdate='2022-04'`, `enddate='2022-12'`). The April and May records of the apparent individual table cover only two plots. The November bout adds more plots.

GEE asset IDs: the same as Phase 2 (section 6.2).

**Prerequisites.** Same as Phase 2 (section 6.2), including the `NEON_TOKEN` environment variable.

**How to run.**

1. In JupyterLab, open `scripts/clbj_rf_classification_v3.ipynb` and select the `neon-gee-rf` kernel.
2. In the setup cell, set `PROJECT_ID` to your own Google Cloud project ID.
3. Use Kernel > Restart Kernel and Run All Cells. The location queries take a few minutes. The cross-validation trains one random forest for each plot (5 classifiers), so it takes longer than the single classifier in Phase 2. I did not measure the run time or the Earth Engine compute use.

**Outputs.** The notebook writes no files. It prints:
- the number of stems by species and plot, and the species that the notebook drops (fewer than 5 stems or fewer than 2 plots);
- the class lookup table and the number of points in each class;
- the cross-validation design (held-out plot and stems in each fold);
- the out-of-bag error and accuracy, and the resubstitution accuracy of the classifier trained on all points;
- the accuracy of each fold, the pooled confusion matrix, the overall accuracy, kappa, and the producer's and user's accuracy of each class.

It shows four interactive `geemap` maps: input data layers, the manually selected non-tree points, reference points by class, and the classified image.

### 6.4 `scripts/clbj_rf_classification_v4.ipynb`

**Purpose.** Work in progress. Copy of v3 with step-wise changes to improve the tree accuracy. Each step keeps the leave-one-plot-out cross-validation of v3, so the results are comparable. The notebook has no stored outputs.

**Step 1: window mean.** The setting `BUFFER_M` (cell "Extract Predictor Values", Step 4) sets the radius in meters. The predictors of each reference point are the mean of all pixels within this radius. `BUFFER_M = 0` gives the single-pixel method of v3. `BUFFER_M = 2` is the v4 setting.

**Inputs, prerequisites, and how to run.** Same as v3 (section 6.3).

**How to compare runs.**
1. Run the notebook with `BUFFER_M = 0`. The result must match v3 (tree accuracy 52.4%, 33 of 63). If it does not, stop and find the cause.
2. Run the notebook with `BUFFER_M = 2`.
3. Read the cell "Compare the Tree Accuracy with the Baseline". It prints the tree accuracy, the baseline (all stems labeled with the most common species, 65.1% for v3), and the difference.

**Smoke test (2026-11-28).** The window-mean extraction ran on 2 points with `BUFFER_M` = 0 and 2. Both returned 429 properties (426 bands, CHM, `class`, `fold`). I did not run the full notebook.
