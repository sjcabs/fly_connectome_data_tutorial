# Build the odour response tables that reference chapter 07 checks its
# linear model against. Writes three CSV files to reference/data/behaviour/.
#
# Sources (all public):
#   - Lateral horn neuron (LHN) spike counts and cell types: the lhns R package
#     (github.com/jefferislab/lhns), objects lhn_odour_responses and most.lhns,
#     from Frechter et al. 2019, eLife 8:e44590, doi:10.7554/eLife.44590.
#   - Olfactory receptor neuron (ORN) responses: the DoOR database
#     (github.com/ropensci/DoOR.data), globally normalised consensus matrix
#     door_response_matrix.csv, with door_mappings.csv (receptor to glomerulus)
#     and odor.csv (odour names, CAS, InChIKey). Münch & Galizia 2016,
#     Sci Rep 6:21841, doi:10.1038/srep21841.
#
# Run from the repository root, in R with lhns installed:
#   remotes::install_github("jefferislab/lhns")
#   Rscript dev/build_odour_tables.R

out_dir <- file.path("reference", "data", "behaviour")
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
door_url <- "https://raw.githubusercontent.com/ropensci/DoOR.data/master/data/"

read_door <- function(file) {
  read.csv2(paste0(door_url, file), stringsAsFactors = FALSE,
            check.names = FALSE, encoding = "UTF-8")
}

## 1. Odours ------------------------------------------------------------------
# lhn_odour_responses: cells x odours, spike counts in the response window.
spikes <- lhns::lhn_odour_responses
odour_names <- colnames(spikes)

door_odours <- read_door("odor.csv")
# Names in Frechter et al. that DoOR spells differently.
synonyms <- c(
  "trans-2-Hexenal" = "E2-hexenal",
  "Isoamyl acetate" = "isopentyl acetate",
  "2-Phenethyl acetate" = "phenethyl acetate",
  "Acetoin" = "3-hydroxy-2-butanone",
  "Propionic acid" = "propanoic acid",
  "Phenethylamine" = "2-phenylethylamine",
  "HCl" = "hydrogen chloride",
  "CO2" = "carbon dioxide",
  "Trans-2-hexenal 10^7" = "E2-hexenal",
  "Ethyl acetate 10^8" = "ethyl acetate",
  "2-butanone 10^6" = "2-butanone",
  "Methyl salicylate 10^6" = "methyl salicylate"
)
lookup <- ifelse(odour_names %in% names(synonyms),
                 synonyms[odour_names], odour_names)
lookup[grepl("Citronellol", odour_names)] <- "beta-citronellol"
hit <- match(tolower(lookup), tolower(door_odours$Name))

blank <- c("Mineral Oil" = "OilBl", "Water Blank" = "WatBl",
           "Blank1" = "Blank1", "Blank2" = "Blank2", "Blank3" = "Blank3")
# Diluted repeats (10^n) and second presentations keep their own column.
repeat_odour <- duplicated(odour_names) |
  (!(odour_names %in% names(blank)) & grepl("10\\^|2$", odour_names))
code <- ifelse(odour_names %in% names(blank), blank[odour_names],
               door_odours$CAS[hit])
code[is.na(code) | repeat_odour] <- NA
odours <- data.frame(
  name = odour_names,
  code = code,
  cas = door_odours$CAS[hit],
  inchikey = door_odours$InChIKey[hit],
  in_door = !is.na(hit),
  stringsAsFactors = FALSE
)
odours$name[grepl("Citronellol", odours$name)] <- "beta-Citronellol"
# DoOR lists pyridine (InChIKey JUJWROOIHBZHMG-UHFFFAOYSA-N) under CAS
# 152758-95-7; the usual CAS is 110-86-1. Codes follow DoOR, so the tables join.
write.csv(odours, file.path(out_dir, "frechter_2019_odours.csv"),
          row.names = FALSE, fileEncoding = "UTF-8")

## 2. LHN responses -----------------------------------------------------------
# Cell types come from the lhns neuron metadata (names updated to the hemibrain
# scheme in lhns v2).
meta <- attr(lhns::most.lhns, "df")
type_col <- intersect(c("cell.type", "cell_type", "type"), colnames(meta))[1]
ids <- rownames(meta)
if (!is.null(meta$id)) ids <- ifelse(is.na(meta$id), ids, as.character(meta$id))
cell_type <- meta[[type_col]][match(rownames(spikes), ids)]
message(sum(!is.na(cell_type)), " of ", nrow(spikes),
        " recorded cells have a cell type in lhns::most.lhns")

keep <- !is.na(code)
responses <- as.data.frame(spikes[, keep, drop = FALSE])
colnames(responses) <- code[keep]
responses <- cbind(cell = rownames(spikes), cell_type = cell_type, responses)
write.csv(responses, file.path(out_dir, "frechter_2019_lhn_spikes.csv"),
          row.names = FALSE, na = "")

## 3. ORN responses from DoOR -------------------------------------------------
door <- read_door("door_response_matrix.csv")
mappings <- read_door("door_mappings.csv")
in_both <- odours$inchikey[!is.na(odours$code) & odours$in_door]
door <- door[rownames(door) %in% in_both, , drop = FALSE]
glomerulus <- mappings$code[match(colnames(door), mappings$receptor)]
mapped <- !is.na(glomerulus) & glomerulus != "" & colSums(!is.na(door)) > 0
door <- door[, mapped, drop = FALSE]
colnames(door) <- paste0("ORN_", glomerulus[mapped])
door <- cbind(code = odours$code[match(rownames(door), odours$inchikey)],
              door)
write.csv(door, file.path(out_dir, "door_orn_responses.csv"),
          row.names = FALSE, na = "")

message("Wrote ", nrow(odours), " odours, ", nrow(responses), " cells, ",
        nrow(door), " x ", ncol(door) - 1, " DoOR responses to ", out_dir)
