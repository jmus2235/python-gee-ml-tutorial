"""Compare the stem positions of the tutorial method with the R package geoNEON.

The tutorial method: query the NEON location API for the point (plotID.basePlot.vst.pointID),
then easting + stemDistance * sin(azimuth) and northing + stemDistance * cos(azimuth),
then convert UTM to longitude and latitude with pyproj (same code as the notebook cells).

Inputs : output/<SITE>_geoNEON_stem_positions.csv (made by scripts/validate_stem_positions.R)
Output : printed summary; output/<SITE>_stem_position_comparison.csv (one row for each record)
Run    : conda run -n neon-gee-rf python scripts/compare_stem_positions.py [SITE]
"""
import json
import math
import sys
from pathlib import Path

import pandas as pd
import pyproj
import requests

sys.stdout.reconfigure(encoding="utf-8")
SITE = sys.argv[1] if len(sys.argv) > 1 else "CLBJ"
OUT = Path(__file__).resolve().parent.parent / "output"

geo = pd.read_csv(OUT / f"{SITE}_geoNEON_stem_positions.csv", low_memory=False)
print(f"geoNEON rows: {len(geo)}")


CACHE_FILE = OUT / f"{SITE}_point_locations.json"   # the API is slow: keep the answers on disk
_cache = json.loads(CACHE_FILE.read_text()) if CACHE_FILE.exists() else {}


def get_point_location(plot_id, point_id):
    """Same query as the notebook: UTM position of a plot point from the NEON location API."""
    key = f"{plot_id}.basePlot.vst.{int(point_id)}"   # pandas reads the point ID as a float (49.0)
    if key not in _cache:
        r = requests.get(f"https://data.neonscience.org/api/v0/locations/{key}", timeout=20)
        if r.status_code == 200:
            d = r.json()["data"]
            _cache[key] = [d["locationUtmEasting"], d["locationUtmNorthing"]]
        else:
            _cache[key] = [None, None]
        CACHE_FILE.write_text(json.dumps(_cache))
    return _cache[key]


rows = []
for r in geo.itertuples():
    e = n = None
    if pd.notna(r.pointID) and pd.notna(r.stemDistance) and pd.notna(r.stemAzimuth):
        pe, pn = get_point_location(r.plotID, r.pointID)
        if pe is not None:
            az = r.stemAzimuth * math.pi / 180
            e = pe + r.stemDistance * math.sin(az)
            n = pn + r.stemDistance * math.cos(az)
    rows.append({"individualID": r.individualID, "py_easting": e, "py_northing": n})
py = pd.DataFrame(rows)

zone = int(geo["utmZone"].dropna().iloc[0].replace("N", "").strip()) if geo["utmZone"].notna().any() else None
tr = pyproj.Transformer.from_crs(f"EPSG:{32600 + zone}", "EPSG:4326", always_xy=True)
ok = py["py_easting"].notna()
py.loc[ok, "py_lon"], py.loc[ok, "py_lat"] = tr.transform(py.loc[ok, "py_easting"].values, py.loc[ok, "py_northing"].values)

cmp_df = geo.merge(py, on="individualID", how="left")
cmp_df["d_easting_m"] = cmp_df["adjEasting"] - cmp_df["py_easting"]
cmp_df["d_northing_m"] = cmp_df["adjNorthing"] - cmp_df["py_northing"]
cmp_df["d_horizontal_m"] = (cmp_df["d_easting_m"] ** 2 + cmp_df["d_northing_m"] ** 2) ** 0.5
cmp_df["d_lon_deg"] = cmp_df["adjDecimalLongitude"] - cmp_df["py_lon"]
cmp_df["d_lat_deg"] = cmp_df["adjDecimalLatitude"] - cmp_df["py_lat"]
cmp_df.to_csv(OUT / f"{SITE}_stem_position_comparison.csv", index=False)

mapped = cmp_df["py_easting"].notna()
print(f"\nRecords with a position from the tutorial method: {mapped.sum()}")
print(f"Records with a position from geoNEON:             {cmp_df['adjEasting'].notna().sum()}")
print("\nBy recordType (rows) : records, position from geoNEON, position from the tutorial method")
print(cmp_df.groupby("recordType").agg(records=("individualID", "size"),
                                       geoNEON=("adjEasting", lambda s: s.notna().sum()),
                                       tutorial=("py_easting", lambda s: s.notna().sum())).to_string())
both = cmp_df.dropna(subset=["d_horizontal_m"])
print(f"\nRecords with both positions: {len(both)}")
print("Horizontal difference (m):")
print(both["d_horizontal_m"].describe(percentiles=[0.5, 0.95]).round(6).to_string())
print("\nDifference in longitude / latitude (degrees):")
print(both[["d_lon_deg", "d_lat_deg"]].abs().max().to_string())
print("\ngeoNEON coordinate uncertainty (m):")
print(both["adjCoordinateUncertainty"].describe().round(3).to_string())
print(f"\nSaved: {OUT / (SITE + '_stem_position_comparison.csv')}")
