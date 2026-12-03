"""Phase 5, next step: count the usable VST stems for each species, site, and AOP year.

Question: which NEON sites support the leave-one-plot-out design of the tutorial?
The rule is the rule of notebook v5: a species counts if it has at least 5 stems
in at least 2 plots. The script does NOT measure the classification accuracy.

For each image of HSI_REFL/002 in Earth Engine (site and year):
  0. Flight dates from the CSV file FLIGHT_CSV (data/aop_flight_dates.csv: first and last
     day of each survey, from the user). The script uses the middle date of the survey.
     The script uses steps 1 and 2 below only for site-years that are not in the CSV, and to
     compare the dates (the column "csv_vs_files_days").
  1. Find the flight month (NEON Data API, DP3.30006.002). Then find the flight date:
     the file names of the flightline product DP1.30006.001 contain the date
     (for example NEON_D11_CLBJ_DP1_L017-2_20220506_directional_reflectance.h5).
     A site is often flown on several days. The script uses the median date. If the
     file names give no date, it uses the 15th of the month (error: about 15 days).
  2. Download the VST data (DP1.10098.001) of the site for the window of the flight
     (MAX_DAYS_FROM_FLIGHT days before and after).
  3. For each individual, keep the apparent individual record that is closest to the flight.
     Keep the individual only if the record is at most MAX_DAYS_FROM_FLIGHT days away.
  4. Apply the filters of notebook v5: plantStatus contains "Live"; canopyPosition is
     Full sun, Partially shaded, or Mostly shaded; height >= 1 m; pointID, stemDistance,
     and stemAzimuth are present.
  5. Apply the species rule.

Limits (read before you use the result):
  - The flight dates come from file names. The column "flight_days" gives the spread (in
    days) between the first and the last date of the flight in that month.
  - The position of a stem is NOT checked against the NEON location API. Only the
    presence of pointID, stemDistance, and stemAzimuth is tested.
  - The filters keep short and shaded stems that the sensor may not see (see the median
    height column).
  - The taxon comes from the latest vst_mappingandtagging record of the individual.
  - The column "unmapped" shows the share of individuals in the window without a mapping
    record. If it is high, the download window did not include the mapping records.
  - Sites without VST (aquatic sites) give no rows.

Inputs : Earth Engine (list of HSI_REFL/002 images), NEON Data API, environment
         variable NEON_TOKEN (read, never printed).
Outputs: printed table; output/vst_site_survey.csv (one row for each site and year);
         output/vst_site_survey_species.csv (one row for each site, year, and species);
         cache in data/vst_survey/<SITE>_<first month>_<last month>/ with files <SITE>_<table>.csv and a
         README.txt (git does not track either folder).
Run    : conda run -n neon-gee-rf python scripts/vst_site_survey.py [--sites CLBJ HARV ...]
"""
import argparse
import os
import re
import sys
from pathlib import Path

import pandas as pd
import requests

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)
pd.set_option("display.max_rows", 300)

# ---- Settings ----------------------------------------------------------------
EE_PROJECT = "neon-sandbox-dataflow-ee"   # change to your own Cloud project
HSI_COLLECTION = "projects/neon-prod-earthengine/assets/HSI_REFL/002"
FLIGHT_CSV = Path(__file__).resolve().parent.parent / "data" / "aop_flight_dates.csv"
MAX_DAYS_FROM_FLIGHT = 200
MIN_STEMS = 5
MIN_PLOTS = 2
CANOPY_OK = ["Full sun", "Partially shaded", "Mostly shaded"]
MIN_HEIGHT = 1.0
# ------------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "vst_survey"
OUT = ROOT / "output"
API = "https://data.neonscience.org/api/v0"


def token():
    t = os.environ.get("NEON_TOKEN")
    if not t:
        raise SystemExit("NEON_TOKEN is not set.")
    return t


def list_images():
    """Return a DataFrame (site, year, image) of the HSI_REFL/002 images."""
    import ee

    ee.Initialize(project=EE_PROJECT)
    assets, page = [], None
    while True:
        args = {"parent": HSI_COLLECTION, "pageSize": 1000}
        if page:
            args["pageToken"] = page
        r = ee.data.listAssets(args)
        assets += r.get("assets", [])
        page = r.get("nextPageToken")
        if not page:
            break
    rows = []
    for a in assets:
        name = a["id"].split("/")[-1]
        m = re.match(r"(\d{4})_([A-Z]{4})_(\d+)$", name)
        if m:
            rows.append({"site": m.group(2), "year": int(m.group(1)), "image": name})
    return pd.DataFrame(rows).sort_values(["site", "year"]).reset_index(drop=True)


def load_flight_csv():
    """Read the CSV of survey dates. Return {(site, year): (middle date, width in days, label)}.

    The column domain_site has the form "D11 CLBJ". Two rows combine sites ("D05 STEI-CHEQ"
    and "D05 STEI-TREE"). The row STEI-CHEQ gives the dates of STEI and CHEQ, and the row
    STEI-TREE gives the dates of STEI and TREE. STEI is in both rows, so the script uses
    the union of the two surveys for STEI. Empty dates mean that the site was not flown.
    """
    if not FLIGHT_CSV.exists():
        print(f"Flight date CSV not found: {FLIGHT_CSV}. The script uses the NEON API dates only.")
        return {}
    df = pd.read_csv(FLIGHT_CSV)
    df = df.dropna(subset=["survey_start", "survey_end"])
    spans = {}
    for _, r in df.iterrows():
        code = str(r["domain_site"]).split(" ", 1)[1]
        start, end = pd.Timestamp(r["survey_start"]), pd.Timestamp(r["survey_end"])
        for site in code.split("-"):
            key = (site, int(r["survey_year"]))
            old = spans.get(key)
            spans[key] = (min(old[0], start), max(old[1], end), old[2] + 1) if old else (start, end, 1)
    out = {}
    for key, (start, end, n_rows) in spans.items():
        mid = start + (end - start) // 2
        label = "csv" if n_rows == 1 else f"csv (union of {n_rows} surveys)"
        out[key] = (mid, (end - start).days + 1, label)
    return out


def flight_months(site, headers):
    """Months with AOP reflectance data for the site (DP3.30006.002), as a list of 'YYYY-MM'."""
    r = requests.get(f"{API}/products/DP3.30006.002", headers=headers, timeout=60)
    r.raise_for_status()
    for s in r.json()["data"]["siteCodes"]:
        if s["siteCode"] == site:
            return s["availableMonths"]
    return []


def flight_date(site, month, headers):
    """Return (Timestamp, spread in days, source) for the flight of `site` in `month` ('YYYY-MM').

    Uses the dates in the file names of DP1.30006.001. Falls back to the 15th of the month.
    """
    fallback = (pd.Timestamp(month + "-15"), None, "15th of month")
    try:
        r = requests.get(f"{API}/data/DP1.30006.001/{site}/{month}", headers=headers, timeout=120)
        if r.status_code != 200:
            return fallback
        names = [f["name"] for f in r.json()["data"]["files"]]
    except Exception:
        return fallback
    ymd = month.replace("-", "")
    dates = sorted({pd.Timestamp(d) for n in names for d in re.findall(r"(?<!\d)(\d{8})(?!\d)", n)
                    if d.startswith(ymd)})
    if not dates:
        return fallback
    median = dates[len(dates) // 2]
    return median, (dates[-1] - dates[0]).days, "file names"


VST_TABLES = ["vst_apparentindividual", "vst_mappingandtagging"]


def write_cache_readme(d, site, start, end):
    """Write a short README.txt in a cache folder, so that the site and the window are clear."""
    text = (
        f"Site: {site}\n"
        f"NEON data product: DP1.10098.001 (Vegetation structure)\n"
        f"Download window: {start} to {end}\n"
        "Source: neonutilities.load_by_product (basic package, provisional data included)\n"
        "Made by: scripts/vst_site_survey.py. Git does not track this folder.\n\n"
        f"{site}_vst_apparentindividual.csv: one row for each measurement of an individual\n"
        "  (plantStatus, canopyPosition, height, stem diameter). Raw NEON table.\n"
        f"{site}_vst_mappingandtagging.csv: one row for each mapped individual\n"
        "  (taxonID, plotID, pointID, stemDistance, stemAzimuth). Raw NEON table.\n"
        "The tables are raw. They have no stem coordinates, no species rule, and no selection of\n"
        "the record closest to the flight. The column siteID in each table also gives the site.\n"
    )
    (d / "README.txt").write_text(text, encoding="utf-8")


def load_vst(site, start, end):
    """Download (or read from the cache) the VST tables of one site for a month range.

    The files in the cache folder start with the site code, for example
    data/vst_survey/WREF_2021-12_2026-02/WREF_vst_apparentindividual.csv.
    """
    import neonutilities as nu

    d = CACHE / f"{site}_{start}_{end}"
    # Older caches used file names without the site code. Rename them.
    for n in VST_TABLES:
        old, new = d / f"{n}.csv", d / f"{site}_{n}.csv"
        if old.exists() and not new.exists():
            old.rename(new)
    if d.exists() and not (d / "README.txt").exists():
        write_cache_readme(d, site, start, end)
    if all((d / f"{site}_{n}.csv").exists() for n in VST_TABLES):
        return {n: pd.read_csv(d / f"{site}_{n}.csv", low_memory=False) for n in VST_TABLES}
    data = nu.load_by_product(
        dpid="DP1.10098.001",
        site=site,
        startdate=start,
        enddate=end,
        include_provisional=True,
        check_size=False,
        token=token(),
    )
    if not data or any(n not in data for n in VST_TABLES):
        return None
    d.mkdir(parents=True, exist_ok=True)
    out = {}
    for n in VST_TABLES:
        data[n].to_csv(d / f"{site}_{n}.csv", index=False)
        out[n] = data[n]
    write_cache_readme(d, site, start, end)
    return out


def usable_stems(app, mat, flight):
    """Stems that pass the filters, with the record closest to `flight` (a Timestamp)."""
    app = app.copy()
    app["date"] = pd.to_datetime(app["date"], errors="coerce")
    app["days"] = (app["date"] - flight).dt.days.abs()
    closest = (
        app.dropna(subset=["date"])
        .sort_values(["individualID", "days", "date"])
        .drop_duplicates("individualID", keep="first")
    )
    closest = closest[closest["days"] <= MAX_DAYS_FROM_FLIGHT]
    mat = mat.copy()
    mat["date"] = pd.to_datetime(mat["date"], errors="coerce")
    mat_latest = mat.sort_values("date").drop_duplicates("individualID", keep="last")
    cols = ["individualID", "plotID", "taxonID", "pointID", "stemDistance", "stemAzimuth"]
    n_window = len(closest)
    j = closest.drop(columns=["plotID"], errors="ignore").merge(mat_latest[cols], on="individualID", how="left")
    unmapped = j["taxonID"].isna().mean() if len(j) else float("nan")
    ok = (
        j["taxonID"].notna()
        & j["plantStatus"].astype(str).str.contains("Live", na=False)
        & j["canopyPosition"].isin(CANOPY_OK)
        & (j["height"] >= MIN_HEIGHT)
        & j["pointID"].notna()
        & j["stemDistance"].notna()
        & j["stemAzimuth"].notna()
    )
    return j[ok], n_window, unmapped


def summarize(stems):
    """Apply the species rule. Return (summary dict, species table)."""
    sp = stems.groupby("taxonID").agg(
        stems=("individualID", "size"),
        plots=("plotID", "nunique"),
        median_height=("height", "median"),
    )
    keep = sp[(sp["stems"] >= MIN_STEMS) & (sp["plots"] >= MIN_PLOTS)]
    if keep.empty:
        return {"n_species": 0, "stems": 0, "plots": 0, "top": "", "baseline": float("nan"),
                "rare_stems": 0, "min_species_stems": 0, "median_height": float("nan")}, sp
    kept = stems[stems["taxonID"].isin(keep.index)]
    top = keep["stems"].idxmax()
    return {
        "n_species": len(keep),
        "stems": int(keep["stems"].sum()),
        "plots": int(kept["plotID"].nunique()),
        "top": top,
        "baseline": float(keep["stems"].max() / keep["stems"].sum()),
        "rare_stems": int(keep["stems"].sum() - keep["stems"].max()),
        "min_species_stems": int(keep["stems"].min()),
        "median_height": float(kept["height"].median()),
    }, sp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sites", nargs="*", help="Site codes. Default: all sites in HSI_REFL/002.")
    args = ap.parse_args()
    headers = {"X-API-Token": token()}

    images = list_images()
    if args.sites:
        images = images[images["site"].isin(args.sites)]
    print(f"Images: {len(images)} in {images['site'].nunique()} sites")

    csv_dates = load_flight_csv()
    rows, species_rows, notes = [], [], []
    for site, grp in images.groupby("site"):
        months = flight_months(site, headers)
        flights, flight_info = {}, {}
        for y in grp["year"]:
            ym = sorted(m for m in months if m.startswith(str(y)))
            api_date, spread, api_source = (flight_date(site, ym[0], headers) if ym else (None, None, None))
            if (site, y) in csv_dates:
                flights[y], width, source = csv_dates[(site, y)]
                diff = abs((flights[y] - api_date).days) if api_date is not None and api_source == "file names" else None
                flight_info[y] = (width, source, len(ym), diff)
                if diff is not None and diff > 5:
                    notes.append(f"{site} {y}: CSV date {flights[y].date()} differs by {diff} days from the file-name date {api_date.date()}")
            elif api_date is not None:
                flights[y] = api_date
                flight_info[y] = (spread, api_source, len(ym), None)
                notes.append(f"{site} {y}: not in the CSV; date from {api_source}")
            else:
                notes.append(f"{site} {y}: no flight date in the CSV or the NEON API")
        if not flights:
            notes.append(f"{site}: no flight month in the NEON API for the years of the images")
            continue
        lo = min(flights.values()) - pd.Timedelta(days=MAX_DAYS_FROM_FLIGHT)
        hi = max(flights.values()) + pd.Timedelta(days=MAX_DAYS_FROM_FLIGHT)
        hi = min(hi, pd.Timestamp.today())
        try:
            tables = load_vst(site, lo.strftime("%Y-%m"), hi.strftime("%Y-%m"))
        except Exception as e:  # network or API error: report and continue
            notes.append(f"{site}: VST download failed ({type(e).__name__}: {e})")
            continue
        if tables is None:
            notes.append(f"{site}: no VST tables")
            continue
        for y, flight in flights.items():
            stems, n_window, unmapped = usable_stems(
                tables["vst_apparentindividual"], tables["vst_mappingandtagging"], flight
            )
            summary, sp = summarize(stems)
            image = grp.loc[grp["year"] == y, "image"].iloc[0]
            rows.append({"site": site, "year": y, "image": image, "flight_date": flight.strftime("%Y-%m-%d"),
                         "flight_days": flight_info[y][0], "date_source": flight_info[y][1],
                         "months_with_data": flight_info[y][2], "csv_vs_files_days": flight_info[y][3],
                         "individuals_in_window": n_window, "unmapped": round(unmapped, 3) if n_window else None,
                         "pass_filters": len(stems), **summary})
            for taxon, r in sp.iterrows():
                species_rows.append({"site": site, "year": y, "taxon": taxon, "stems": int(r["stems"]),
                                     "plots": int(r["plots"]), "median_height": round(float(r["median_height"]), 1),
                                     "passes_rule": bool(r["stems"] >= MIN_STEMS and r["plots"] >= MIN_PLOTS)})
        print(f"  done: {site} ({len(flights)} years)")

    OUT.mkdir(exist_ok=True)
    res = pd.DataFrame(rows)
    if res.empty:
        print("No results.")
        for n in notes:
            print(" note:", n)
        return
    res = res.sort_values(["rare_stems", "stems"], ascending=False)
    res.to_csv(OUT / "vst_site_survey.csv", index=False)
    pd.DataFrame(species_rows).to_csv(OUT / "vst_site_survey_species.csv", index=False)

    show = res[["site", "year", "flight_date", "flight_days", "date_source", "csv_vs_files_days", "months_with_data", "individuals_in_window", "unmapped", "pass_filters", "n_species",
                "stems", "plots", "top", "baseline", "rare_stems", "min_species_stems", "median_height"]]
    print("\n=== Site-years, sorted by the number of stems that are not of the most common species ===")
    print("(n_species, stems, plots: after the species rule; baseline: share of the top species;")
    print(" rare_stems: stems of the other species; unmapped: share of individuals without a mapping record)")
    print(show.head(40).to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    print("\nNotes:")
    for n in notes or ["none"]:
        print(" -", n)
    print("\nFor comparison, CLBJ 2022 in the notebook v5 (exact flight date): "
          "5 species, 149 stems, 10 plots, baseline 0.53, rare stems 70.")


if __name__ == "__main__":
    main()
