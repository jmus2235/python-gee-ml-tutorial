"""Phase 5, step 1: list the VST bouts at CLBJ and test the re-measure assumption.

Question: are the CLBJ plots measured every year, so that each individual has a
record close to the 2022 AOP flight?

Inputs : NEON Data API, DP1.10098.001 (Vegetation structure), site CLBJ, all years.
         Environment variable NEON_TOKEN (read, never printed).
Outputs: printed tables, and CSV files in data/vst_clbj/ (file names start with CLBJ_; not tracked by git).
Run    : conda run -n neon-gee-rf python scripts/vst_bout_check.py
"""
import os
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)
pd.set_option("display.max_rows", 200)

SITE = "CLBJ"
DPID = "DP1.10098.001"
OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "vst_clbj"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TABLE_NAMES = ["vst_apparentindividual", "vst_mappingandtagging", "vst_perplotperyear"]


def write_readme():
    """Write a short README.txt in the output folder, so that the site is clear."""
    text = (
        f"Site: {SITE}\n"
        f"NEON data product: {DPID} (Vegetation structure), all years\n"
        "Source: neonutilities.load_by_product (provisional data included)\n"
        "Made by: scripts/vst_bout_check.py. Git does not track this folder.\n\n"
        f"{SITE}_vst_apparentindividual.csv, {SITE}_vst_mappingandtagging.csv, {SITE}_vst_perplotperyear.csv:\n"
        "  raw NEON tables.\n"
        f"{SITE}_closest_record_per_individual.csv: for each individual, the measurement that is closest\n"
        "  to the flight date, with the filter flags (live, has_pos, canopy_ok, height_ok, pass_filters).\n"
    )
    (OUT_DIR / "README.txt").write_text(text, encoding="utf-8")


def load_tables():
    """Load the VST tables from the CSV cache, or download them."""
    names = TABLE_NAMES
    # Older runs used file names without the site code. Rename them.
    for n in names + ["closest_record_per_individual"]:
        old, new = OUT_DIR / f"{n}.csv", OUT_DIR / f"{SITE}_{n}.csv"
        if old.exists() and not new.exists():
            old.rename(new)
    write_readme()
    if all((OUT_DIR / f"{SITE}_{n}.csv").exists() for n in names):
        return {n: pd.read_csv(OUT_DIR / f"{SITE}_{n}.csv", low_memory=False) for n in names}

    import neonutilities as nu

    token = os.environ.get("NEON_TOKEN")
    if not token:
        raise SystemExit("NEON_TOKEN is not set.")
    data = nu.load_by_product(
        dpid=DPID,
        site=SITE,
        include_provisional=True,
        check_size=False,
        token=token,
    )
    print("Tables in the download:", sorted(data.keys()))
    tables = {}
    for n in names:
        tables[n] = data[n]
        data[n].to_csv(OUT_DIR / f"{SITE}_{n}.csv", index=False)
    return tables


tables = load_tables()
app = tables["vst_apparentindividual"].copy()
mat = tables["vst_mappingandtagging"].copy()
ppy = tables["vst_perplotperyear"].copy()

for df in (app, mat, ppy):
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

print("\n=== Columns of vst_apparentindividual ===")
print(list(app.columns))
print("\n=== Columns of vst_mappingandtagging ===")
print(list(mat.columns))

# ---- 1. Bouts (eventID) ----------------------------------------------------
app["year"] = app["date"].dt.year
bouts = (
    app.groupby("eventID")
    .agg(
        first_date=("date", "min"),
        last_date=("date", "max"),
        plots=("plotID", "nunique"),
        individuals=("individualID", "nunique"),
        records=("individualID", "size"),
    )
    .sort_values("first_date")
)
print("\n=== Bouts in vst_apparentindividual (by eventID) ===")
print(bouts)

# ---- 2. Plots measured in each calendar year --------------------------------
plots_all = sorted(app["plotID"].dropna().unique())
by_year = app.groupby("year")["plotID"].nunique()
print(f"\n=== Plots with apparent individual records, by calendar year (total plots: {len(plots_all)}) ===")
print(by_year)

# ---- 3. Records for each individual -----------------------------------------
n_rec = app.groupby("individualID").size()
years_per_ind = app.groupby("individualID")["year"].nunique()
print("\n=== Number of calendar years with a record, per individual ===")
print(years_per_ind.value_counts().sort_index())

# ---- 4. Plot-year matrix for plots in perplotperyear (sampled area) ---------
if "plotID" in ppy.columns:
    ppy["year"] = ppy["date"].dt.year
    keep = [c for c in ["plotID", "eventID", "date", "treesPresent", "totalSampledAreaTrees"] if c in ppy.columns]
    print("\n=== vst_perplotperyear: records per calendar year ===")
    print(ppy.groupby("year")["plotID"].nunique())

# ---- 5. Status of the record closest to the flight --------------------------
# FLIGHT_DATE is the date of the 2022 AOP flight at CLBJ (6 May 2022, from the user).
# The Earth Engine image has no date property. Pass another date as the first argument.
FLIGHT_DATE = pd.Timestamp(sys.argv[1]) if len(sys.argv) > 1 else pd.Timestamp("2022-05-06")
print(f"\nFlight date used: {FLIGHT_DATE.date()}")

app["days_from_flight"] = (app["date"] - FLIGHT_DATE).dt.days
app["abs_days"] = app["days_from_flight"].abs()
# One whole record for each individual (not groupby().first(), which mixes fields).
closest = (
    app.sort_values(["individualID", "abs_days", "date"])
    .drop_duplicates("individualID", keep="first")
    .reset_index(drop=True)
)
print("\n=== Individuals: distance (days) of the closest record to the flight ===")
print(pd.cut(closest["abs_days"], [-1, 30, 90, 200, 365, 730, 5000]).value_counts().sort_index())
print("\n=== plantStatus of the closest record (all individuals) ===")
print(closest["plantStatus"].value_counts(dropna=False))

# Latest mapping record for each individual: taxon and position
mat_latest = mat.sort_values("date").drop_duplicates("individualID", keep="last")
cols = [c for c in ["individualID", "taxonID", "pointID", "stemDistance", "stemAzimuth"] if c in mat_latest.columns]
closest = closest.merge(mat_latest[cols], on="individualID", how="left", suffixes=("", "_map"))
tax_col = "taxonID_map" if "taxonID_map" in closest.columns else "taxonID"
closest["taxon"] = closest[tax_col]

closest["live"] = closest["plantStatus"].astype(str).str.contains("Live", na=False)
closest["has_pos"] = closest["stemDistance"].notna() & closest["stemAzimuth"].notna() & closest["pointID"].notna()
closest["canopy_ok"] = closest["canopyPosition"].isin(["Full sun", "Partially shaded", "Mostly shaded"])
closest["height_ok"] = closest["height"] >= 1
closest["pass_filters"] = closest["live"] & closest["has_pos"] & closest["canopy_ok"] & closest["height_ok"]

closest.to_csv(OUT_DIR / f"{SITE}_closest_record_per_individual.csv", index=False)

# ---- 6. Usable stems per species, by data window ----------------------------
rare = ["QUST", "JUVI", "QUMA3", "ULCR"]
print("\n=== Stems that pass the filters at the closest record, by species and by window ===")
print("(window = maximum days between the closest record and the flight; plots = plots with the species)")
rows = []
for window in [90, 200, 365, 730, 5000]:
    sub = closest[closest["pass_filters"] & (closest["abs_days"] <= window)]
    for sp, g in sub.groupby("taxon"):
        rows.append({"window_days": window, "taxon": sp, "stems": len(g), "plots": g["plotID"].nunique()})
tab = pd.DataFrame(rows)
if not tab.empty:
    wide = tab.pivot_table(index="taxon", columns="window_days", values=["stems", "plots"], aggfunc="sum").fillna(0).astype(int)
    print(wide)
    print("\nRare species and QUST only:")
    print(wide.loc[wide.index.isin(rare)])
