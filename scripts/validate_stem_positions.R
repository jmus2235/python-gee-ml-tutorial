# Validate the stem positions of the tutorial notebook against the R package geoNEON.
#
# Inputs : data/vst_survey/<SITE>_<window>/<SITE>_vst_mappingandtagging.csv (cache of vst_site_survey.py)
#          Environment variable NEON_TOKEN (optional, read, never printed).
# Output : output/<SITE>_geoNEON_stem_positions.csv (the result of geoNEON::getLocTOS for the records)
# Run    : Rscript scripts/validate_stem_positions.R [SITE] [N_MAPPED] [N_TAG_ONLY]
#          Defaults: CLBJ 100 20. Use N_MAPPED = 0 to take all mapped records.
# Then   : scripts/compare_stem_positions.py compares this file with the Python method.
# Needs  : geoNEON (remotes::install_github("NEONScience/NEON-geolocation/geoNEON"))

library(geoNEON)

args <- commandArgs(trailingOnly = TRUE)
site <- if (length(args) >= 1) args[1] else "CLBJ"
n_mapped <- if (length(args) >= 2) as.integer(args[2]) else 100L
n_tag_only <- if (length(args) >= 3) as.integer(args[3]) else 20L

# Find the repository folder (the folder with environment.yml)
root <- getwd()
while (!file.exists(file.path(root, "environment.yml")) && dirname(root) != root) root <- dirname(root)

cache <- list.dirs(file.path(root, "data", "vst_survey"), recursive = FALSE)
cache <- cache[startsWith(basename(cache), paste0(site, "_"))]
if (length(cache) == 0) stop("No cache folder for the site ", site, " in data/vst_survey/")
infile <- file.path(cache[length(cache)], paste0(site, "_vst_mappingandtagging.csv"))
cat("Input:", infile, "\n")

m <- read.csv(infile, stringsAsFactors = FALSE)
has_pos <- !is.na(m$stemDistance) & !is.na(m$stemAzimuth) & !is.na(m$pointID)
cat("Records:", nrow(m), "| with position:", sum(has_pos), "| recordType:\n")
print(table(m$recordType))

set.seed(1)
mapped <- which(has_pos)
if (n_mapped > 0 && n_mapped < length(mapped)) mapped <- sample(mapped, n_mapped)
tag_only <- which(!has_pos)
tag_only <- if (n_tag_only > 0) sample(tag_only, min(n_tag_only, length(tag_only))) else integer(0)
sel <- m[c(mapped, tag_only), ]

token <- Sys.getenv("NEON_TOKEN", unset = NA)
cat("Token set:", !is.na(token), "\n")
cat("Calling getLocTOS for", nrow(sel), "records (this queries the NEON location API)...\n")
loc <- getLocTOS(sel, "vst_mappingandtagging", token = token)

keep <- intersect(c("individualID", "namedLocation", "plotID", "pointID", "recordType", "stemDistance", "stemAzimuth",
                    "adjNorthing", "adjEasting", "adjCoordinateUncertainty", "adjElevation", "adjElevationUncertainty",
                    "adjDecimalLatitude", "adjDecimalLongitude", "utmZone", "easting", "northing",
                    "decimalLatitude", "decimalLongitude", "referenceLatitude", "referenceLongitude"), names(loc))
out <- loc[, keep, drop = FALSE]
dir.create(file.path(root, "output"), showWarnings = FALSE)
outfile <- file.path(root, "output", paste0(site, "_geoNEON_stem_positions.csv"))
write.csv(out, outfile, row.names = FALSE)
cat("Columns returned by getLocTOS:\n"); print(names(loc))
cat("Saved", nrow(out), "rows:", outfile, "\n")
