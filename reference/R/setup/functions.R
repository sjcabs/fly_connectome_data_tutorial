# Helper Functions for Fly Connectome Data Access
# ================================================
# These functions provide unified access to connectome data from both
# Google Cloud Storage and local file systems, with support for lazy
# loading and filtering of large Parquet datasets.

#' Setup GCS Filesystem
#'
#' Creates an authenticated Google Cloud Storage filesystem object using gcsfs.
#' This is required for accessing data from GCS buckets.
#'
#' @param token Authentication method. Use "google_default" for gcloud auth,
#'   or "anon" for public buckets (default: "anon")
#'
#' @return A Python gcsfs.GCSFileSystem object
#'
#' @details
#' Before using this function with authenticated buckets, run:
#' \code{gcloud auth application-default login}
#'
#' @examples
#' \dontrun{
#' fs <- setup_gcs_filesystem()
#' }
#'
#' @export
setup_gcs_filesystem <- function(token = "anon") {
  if (!requireNamespace("reticulate", quietly = TRUE)) {
    stop("Package 'reticulate' is required for GCS access. Install with: install.packages('reticulate')")
  }

  gcsfs <- reticulate::import("gcsfs")
  cat("Authenticating with Google Cloud Storage...\n")
  fs <- gcsfs$GCSFileSystem(token = token)

  return(fs)
}

#' Query Parquet from GCS with Server-Side Filtering
#'
#' Reads Parquet from GCS with filters applied on the server before downloading.
#' Only matching rows and selected columns are transferred. Uses DuckDB for
#' robust Parquet handling and efficient predicate pushdown.
#'
#' @param path GCS path to Parquet file (gs://bucket/file.parquet)
#' @param gcs_filesystem GCS filesystem object (not used with DuckDB, kept for compatibility)
#' @param filters SQL WHERE clause as string (e.g., "neuropil LIKE 'MB%'")
#' @param columns Character vector of column names to load (NULL = all)
#'
#' @return Tibble with filtered results
#'
#' @details
#' Uses DuckDB with httpfs extension to read Parquet from GCS with server-side
#' filtering via predicate pushdown. Only the filtered subset is downloaded,
#' making this efficient for large files. DuckDB handles various Parquet formats
#' robustly and uses gcloud credentials automatically.
#'
#' Requires: gcloud auth application-default login
#'
#' @examples
#' \dontrun{
#' fs <- setup_gcs_filesystem()
#'
#' # Read with SQL filter and column selection
#' mb_synapses <- query_parquet_gcs(
#'   "gs://bucket/synapses.parquet",
#'   gcs_filesystem = fs,
#'   filters = "neuropil LIKE 'MB%'",  # SQL WHERE clause
#'   columns = c("id", "pre", "post", "neuropil")
#' )
#'
#' # Complex filters
#' filtered <- query_parquet_gcs(
#'   path,
#'   fs,
#'   filters = "neuropil LIKE 'MB%' AND cleft_score > 50",
#'   columns = c("id", "pre", "post")
#' )
#' }
#'
#' @export
query_parquet_gcs <- function(path, gcs_filesystem, filters = NULL, columns = NULL) {
  if (!grepl("^gs://", path)) {
    stop("This function is for GCS paths. Use open_dataset_lazy() for local files.")
  }

  cat("Reading Parquet from GCS using Python backend...\n")

  # Find the Python script - try multiple locations
  this_file <- tryCatch(sys.frame(1)$ofile, error = function(e) NULL)

  possible_paths <- c(
    "setup/gcs_parquet_reader.py",                    # From R/ directory
    "R/setup/gcs_parquet_reader.py",                  # From tutorial root
    "gcs_parquet_reader.py",                          # Legacy fallback
    file.path(getwd(), "setup", "gcs_parquet_reader.py")  # Absolute from working dir
  )

  # Add path relative to functions.R if we can find it
  if (!is.null(this_file) && is.character(this_file)) {
    possible_paths <- c(possible_paths,
                       file.path(dirname(this_file), "gcs_parquet_reader.py"))
  }

  python_script <- NULL
  for (script_path in possible_paths) {
    if (!is.null(script_path) && file.exists(script_path)) {
      python_script <- script_path
      break
    }
  }

  if (is.null(python_script)) {
    stop("Cannot find gcs_parquet_reader.py. Tried:\n  ",
         paste(possible_paths, collapse = "\n  "))
  }

  cat("Using Python script:", python_script, "\n")
  reticulate::source_python(python_script)

  # Parse filter to extract column and prefix
  filter_column <- NULL
  filter_prefix <- NULL

  if (!is.null(filters) && is.character(filters)) {
    # Parse SQL LIKE 'pattern%' filter
    if (grepl("LIKE\\s+'([^']+)'", filters, ignore.case = TRUE)) {
      pattern <- sub(".*LIKE\\s+'([^']+)'.*", "\\1", filters, ignore.case = TRUE)
      filter_column <- sub("(.+)\\s+LIKE.*", "\\1", filters, ignore.case = TRUE)
      filter_column <- trimws(filter_column)

      # Extract prefix (remove trailing %)
      if (grepl("%$", pattern)) {
        filter_prefix <- sub("%$", "", pattern)
      }
    }
  }

  # Call Python function
  tryCatch({
    # Write debug info to log file
    logfile <- "/tmp/gcs_parquet_debug.log"
    writeLines(c(
      paste("=== GCS Parquet Query Debug ==="),
      paste("Time:", Sys.time()),
      paste("Python script:", python_script),
      paste("GCS path:", path),
      paste("Columns:", if(is.null(columns)) "NULL" else paste(columns, collapse=", ")),
      paste("Filter column:", if(is.null(filter_column)) "NULL" else filter_column),
      paste("Filter prefix:", if(is.null(filter_prefix)) "NULL" else filter_prefix),
      ""
    ), logfile)

    result_df <- query_parquet_gcs(
      gcs_path = path,
      columns = columns,
      filter_column = filter_column,
      filter_prefix = filter_prefix,
      show_progress = TRUE
    )

    # Convert to tibble
    result <- tibble::as_tibble(result_df)

    return(result)

  }, error = function(e) {
    # Log the error
    logfile <- "/tmp/gcs_parquet_debug.log"
    cat(file = logfile, append = TRUE,
      "\n=== ERROR ===\n",
      "Error type:", paste(class(e), collapse=", "), "\n",
      "Error message:", conditionMessage(e), "\n",
      "Full error:\n",
      paste(capture.output(print(e)), collapse="\n"), "\n"
    )

    # Also write to stderr for immediate visibility
    message("\n⚠️  GCS PARQUET ERROR ⚠️")
    message("Error: ", conditionMessage(e))
    message("See details in: /tmp/gcs_parquet_debug.log")
    message("")

    # Check for common issues
    if (grepl("gcsfs|pyarrow|ModuleNotFoundError|ImportError", conditionMessage(e), ignore.case = TRUE)) {
      message("Possible cause: Python packages not installed")
      message("Run: python3 -m pip install --user gcsfs pyarrow pandas")
    }

    if (grepl("FileNotFoundError|No such file", conditionMessage(e), ignore.case = TRUE)) {
      message("Possible cause: GCS authentication or file not found")
      message("Run: gcloud auth application-default login")
    }

    stop("Cannot read Parquet from GCS. See /tmp/gcs_parquet_debug.log for details.", call. = FALSE)
  })
}

#' Open Dataset with Lazy Evaluation (Local Files)
#'
#' Opens a local Parquet dataset for lazy evaluation with dplyr.
#' For GCS files, use query_parquet_gcs() instead.
#'
#' @param path Local path to dataset
#' @param format File format: "parquet" or "feather" (default: "parquet")
#'
#' @return An Arrow Dataset object for lazy evaluation
#'
#' @details
#' For local files, Arrow's lazy evaluation allows:
#' - filter() - Filter rows (pushed down to Parquet)
#' - select() - Select columns (only loads selected columns)
#' - collect() - Execute and load into memory
#'
#' For GCS files, use query_parquet_gcs() which applies filters server-side.
#'
#' @examples
#' \dontrun{
#' # Local lazy loading
#' ds <- open_dataset_lazy("~/data/synapses.parquet")
#' mb <- ds %>%
#'   filter(str_detect(neuropil, "^MB")) %>%
#'   select(id, pre, post) %>%
#'   collect()
#' }
#'
#' @export
open_dataset_lazy <- function(path, format = "parquet") {
  is_gcs <- grepl("^gs://", path)

  if (is_gcs) {
    stop(
      "For GCS Parquet files, use query_parquet_gcs() instead.\n",
      "Example:\n",
      "  result <- query_parquet_gcs(\n",
      "    path = '", path, "',\n",
      "    gcs_filesystem = gcs_fs,\n",
      "    filters = \"neuropil LIKE 'MB%'\",\n",
      "    columns = c('id', 'pre', 'post', 'neuropil')\n",
      "  )"
    )
  }

  cat("Opening dataset from local path (lazy evaluation):", path, "\n")

  # Local path - use Arrow's native filesystem with lazy evaluation
  ds <- arrow::open_dataset(path, format = format)

  cat("✓ Dataset opened for lazy evaluation\n")
  cat("  Use filter() and select() to define your query, then collect() to execute\n")
  cat("  Arrow will only load filtered rows and selected columns into RAM\n")

  return(ds)
}

#' Read Feather File (Eager Loading)
#'
#' Reads a Feather file into memory immediately. Works with both GCS and local paths.
#' For large files with Parquet format, prefer \code{open_dataset_lazy()} instead.
#'
#' @param path Full path to feather file (can be gs:// for GCS or local path)
#' @param gcs_filesystem Optional GCS filesystem object (required for GCS paths)
#' @param show_progress Show progress messages (default: TRUE)
#'
#' @return A tibble with the file contents
#'
#' @details
#' This function loads the ENTIRE file into memory. For large synapse files,
#' consider using Parquet format with \code{open_dataset_lazy()} for better
#' performance and memory efficiency.
#'
#' For GCS access, the file is streamed from GCS, written to a temporary file,
#' then read by Arrow.
#'
#' @examples
#' \dontrun{
#' # GCS access
#' fs <- setup_gcs_filesystem()
#' data <- read_feather_smart("gs://bucket/data.feather", gcs_filesystem = fs)
#'
#' # Local access
#' data <- read_feather_smart("~/data/data.feather")
#' }
#'
#' Read Feather File with Automatic GCS Detection
#'
#' Convenience wrapper around read_feather_smart that automatically handles GCS vs local paths.
#'
#' @param path Full path to feather file (can be gs:// for GCS or local path)
#' @param use_gcs Boolean indicating whether to use GCS (if TRUE, sets up filesystem automatically)
#' @param show_progress Show progress messages (default: TRUE)
#'
#' @return A tibble with the file contents
#'
#' @export
read_feather_gcs <- function(path, use_gcs = FALSE, show_progress = TRUE) {
  if (use_gcs || grepl("^gs://", path)) {
    gcs_fs <- setup_gcs_filesystem()
    return(read_feather_smart(path, gcs_filesystem = gcs_fs, show_progress = show_progress))
  } else {
    return(read_feather_smart(path, gcs_filesystem = NULL, show_progress = show_progress))
  }
}

#' @export
read_feather_smart <- function(path, gcs_filesystem = NULL, show_progress = TRUE) {
  is_gcs <- grepl("^gs://", path)

  if (is_gcs) {
    if (is.null(gcs_filesystem)) {
      stop("gcs_filesystem argument required for GCS paths. Create with setup_gcs_filesystem()")
    }

    if (show_progress) cat("Reading from GCS:", path, "\n")

    # Get Python builtins for file operations
    builtins <- reticulate::import_builtins()

    # Create temporary file
    tmp <- tempfile(fileext = ".feather")
    on.exit(unlink(tmp), add = TRUE)

    if (show_progress) {
      cat("Downloading from GCS... (this may take several minutes for large files)\n")
    }

    # Strip gs:// prefix for gcsfs
    gcs_path_clean <- sub("^gs://", "", path)

    # Stream from GCS and write to temp file
    gcs_file <- gcs_filesystem$open(gcs_path_clean, "rb")
    py_bytes <- gcs_file$read()
    gcs_file$close()

    if (show_progress) {
      cat("Downloaded", round(length(py_bytes) / 1024^2, 2), "MB from GCS\n")
      cat("Loading into memory with Arrow...\n")
    }

    # Write bytes to temp file
    out_file <- builtins$open(tmp, "wb")
    out_file$write(py_bytes)
    out_file$close()

    # Read with Arrow
    result <- arrow::read_feather(tmp)
    if (show_progress) cat("✓ Done! Loaded", nrow(result), "rows\n")

    return(result)

  } else {
    # Local path
    if (show_progress) cat("Reading from local path:", path, "\n")
    result <- arrow::read_feather(path)
    if (show_progress) cat("✓ Done! Loaded", nrow(result), "rows\n")

    return(result)
  }
}

#' BANC bucket root (used for skeleton / mesh assets that live outside compiled_data/)
BANC_BUCKET_ROOT <- "gs://lee-lab_brain-and-nerve-cord-fly-connectome"

#' Construct Dataset Paths
#'
#' Build a full path to a connectome data file in the new bucket layout
#' (`gs://lee-lab_brain-and-nerve-cord-fly-connectome/compiled_data/{dataset}_{version}/`).
#'
#' @param data_root Root data directory (e.g.
#'   `"gs://lee-lab_brain-and-nerve-cord-fly-connectome/compiled_data"`) or a local mirror.
#' @param dataset Dataset name with version (e.g., "banc_888", "fafb_783").
#' @param file_type One of: "meta", "synapses", "edgelist_simple", "edgelist_split",
#'   "edgelist" (alias for "edgelist_simple"), "metrics", or "skeletons".
#' @param space_suffix Optional space name for skeletons (defaults to native space,
#'   e.g. "banc_space").
#'
#' @return Full path (string) to the requested file or directory.
#'
#' @details
#' BANC's compiled_data layout differs from the other datasets:
#' - Edgelists are named `banc_888_edgelist_simple_v3.feather` and
#'   `banc_888_edgelist_split.feather` (not `_simple_edgelist`/`_split_edgelist`).
#' - Synapses are `banc_888_synapses_v2_enriched.parquet`.
#' - SWC skeletons live at `gs://lee-lab_brain-and-nerve-cord-fly-connectome/
#'   neuron_skeletons/swcs-from-pcg-skel/`, **not** inside `compiled_data/banc_888/`.
#' - Region/neuropil OBJ meshes are not under `compiled_data/banc_888/obj/`.
#'
#' FAFB / MANC / Hemibrain / maleCNS keep `_simple_edgelist`, `_split_edgelist`,
#' `_synapses` naming and `*_swc/` + `obj/` subfolders inside their dataset folder.
#'
#' @examples
#' \dontrun{
#' meta_path <- construct_path(
#'   "gs://lee-lab_brain-and-nerve-cord-fly-connectome/compiled_data",
#'   "banc_888", "meta")
#' # gs://lee-lab_brain-and-nerve-cord-fly-connectome/compiled_data/banc_888/banc_888_meta.feather
#'
#' skel_path <- construct_path(
#'   "gs://lee-lab_brain-and-nerve-cord-fly-connectome/compiled_data",
#'   "banc_888", "skeletons")
#' # gs://lee-lab_brain-and-nerve-cord-fly-connectome/neuron_skeletons/swcs-from-pcg-skel
#' }
#'
#' @export
construct_path <- function(data_root, dataset, file_type = "meta", space_suffix = NULL) {
  dataset_name <- strsplit(dataset, "_")[[1]][1]

  # Resolve aliases
  if (file_type == "edgelist") file_type <- "edgelist_simple"

  # BANC SWC skeletons live at the bucket root, not inside compiled_data/
  if (file_type == "skeletons" && dataset_name == "banc") {
    return(file.path(BANC_BUCKET_ROOT, "neuron_skeletons", "swcs-from-pcg-skel"))
  }

  extension <- switch(file_type,
    "meta"            = ".feather",
    "metrics"         = ".feather",
    "synapses"        = ".parquet",
    "edgelist_simple" = ".feather",
    "edgelist_split"  = ".feather",
    "skeletons"       = "",
    stop("Unknown file_type. Choose: meta, synapses, edgelist_simple, edgelist_split, metrics, skeletons")
  )

  if (file_type == "skeletons") {
    if (is.null(space_suffix)) space_suffix <- paste0(dataset_name, "_space")
    filename <- paste0(dataset_name, "_", space_suffix, "_swc", extension)
  } else if (dataset_name == "banc") {
    # BANC uses different naming inside compiled_data/banc_888/
    filename <- switch(file_type,
      "meta"            = paste0(dataset, "_meta", extension),
      "metrics"         = paste0(dataset, "_metrics", extension),
      "synapses"        = paste0(dataset, "_synapses_v2_enriched", extension),
      "edgelist_simple" = paste0(dataset, "_edgelist_simple_v3", extension),
      "edgelist_split"  = paste0(dataset, "_edgelist_split", extension)
    )
  } else {
    filename <- switch(file_type,
      "meta"            = paste0(dataset, "_meta", extension),
      "metrics"         = paste0(dataset, "_metrics", extension),
      "synapses"        = paste0(dataset, "_synapses", extension),
      "edgelist_simple" = paste0(dataset, "_simple_edgelist", extension),
      "edgelist_split"  = paste0(dataset, "_split_edgelist", extension)
    )
  }

  # New layout: compiled_data/{dataset}_{version}/{filename}
  file.path(data_root, dataset, filename)
}

#' Construct path to OBJ mesh directory for a dataset
#'
#' BANC's mesh assets are under `region_outlines/` at the bucket root in
#' Neuroglancer-precomputed format (not OBJ files), so this returns `NULL` for BANC.
#' Other datasets keep OBJ meshes under `compiled_data/{dataset}_{version}/obj/`.
#'
#' @param data_root Root data directory.
#' @param dataset Dataset name with version (e.g., "fafb_783").
#' @param subdir One of `"."` (top-level), `"neuropils"`.
#'
#' @return Full path to the mesh directory, or `NULL` if not available.
#'
#' @export
construct_obj_path <- function(data_root, dataset, subdir = ".") {
  dataset_name <- strsplit(dataset, "_")[[1]][1]
  if (dataset_name == "banc") return(NULL)
  base <- file.path(data_root, dataset, "obj")
  if (subdir == "." || is.null(subdir)) base else file.path(base, subdir)
}

#' Map a region/subset name to its filter logic
#'
#' Returns a list describing how to subset a dataset to a brain region. Used by
#' [subset_by_region()]. The filters mirror
#' `bancpipeline/banc/share/banc-sjcabs.R` so that subsets reproduce the cut-outs
#' that previously shipped as separate folders inside each dataset directory.
#'
#' @param region One of: `"mushroom_body"`, `"antennal_lobe"`, `"central_complex"`,
#'   `"optic"`, `"suboesophageal_zone"`, `"front_leg"`, `"abdominal_neuromere"`.
#'
#' @return A list with elements `mode` ("metadata" or "synapse"), `pattern` (regex),
#'   `side` (or NA), `min_synapses` (or NA), and `metadata_extra` (optional regex
#'   applied to metadata even for synapse-mode subsets, used by mushroom_body).
#'
#' @export
region_filter_spec <- function(region) {
  region <- tolower(region)
  switch(region,
    "mushroom_body" = list(
      mode = "metadata_with_kc_partners",
      pattern = "mushroom_body|kenyon_cell|APL|DPM|LHMB1|OA-VPM3",
      side = "right",
      min_synapses = 100
    ),
    "antennal_lobe" = list(
      mode = "metadata",
      pattern = "antennal_lobe|olfactory_receptor|thermosensory_receptor|hygrosensory_receptor|CSD",
      side = NA, min_synapses = NA
    ),
    "central_complex" = list(
      mode = "metadata",
      pattern = "central_complex",
      side = NA, min_synapses = NA
    ),
    "optic" = list(
      mode = "synapse",
      pattern = "^LO|^LOP|^AME|^ME",
      side = "right",
      min_synapses = 100
    ),
    "suboesophageal_zone" = list(
      mode = "synapse",
      pattern = "^FLA|^SEZ|^GNG|^SAD|^AMMC|^PRW",
      side = NA,
      min_synapses = 100
    ),
    "front_leg" = list(
      mode = "synapse",
      pattern = "^LegNp\\(T1\\)|T1|^ProNM-T1|^LNp_T1",
      side = "right",
      min_synapses = 100
    ),
    "abdominal_neuromere" = list(
      mode = "synapse",
      pattern = "^ANm|^ABDNM|^ADNM",
      side = NA,
      min_synapses = 100
    ),
    stop("Unknown region: ", region,
         ". Choose: mushroom_body, antennal_lobe, central_complex, ",
         "optic, suboesophageal_zone, front_leg, abdominal_neuromere")
  )
}

#' Subset a dataset to a named region
#'
#' Reproduces the pre-computed region cut-outs that used to ship in
#' `compiled_data/{dataset}/{region}/`. Filters mirror
#' `bancpipeline/banc/share/banc-sjcabs.R`.
#'
#' Two filter modes:
#' - **metadata**: regex against `super_class`, `cell_class`, `cell_sub_class`,
#'   `cell_type` (used for `antennal_lobe`, `central_complex`, `mushroom_body`).
#' - **synapse**: regex against `neuropil` in the synapse table; neurons need
#'   ≥`min_synapses` synapses inside matching neuropils (used for `optic`,
#'   `suboesophageal_zone`, `front_leg`, `abdominal_neuromere`).
#'
#' For the synapse mode you must pass `synapses` — typically the dataset's
#' synapse Parquet/Feather table. For BANC, the synapse table uses
#' `pre_root_id`/`post_root_id`; for other datasets `pre`/`post`. The function
#' handles both.
#'
#' @param meta Full meta data frame for the dataset.
#' @param dataset Dataset name with version (e.g., "banc_888"). Used to pick the
#'   ID column (`{dataset}_id`) and to know which synapse column names to expect.
#' @param region Region name (see [region_filter_spec()]).
#' @param edgelist Optional edgelist (required for `mushroom_body` to find KC
#'   partners; ignored otherwise).
#' @param synapses Optional synapse data frame (required for synapse-mode regions).
#'   Must contain `neuropil`, `side` (optional), and pre/post columns.
#' @param neuropil_counts Optional per-neuron synapse counts by neuropil, from
#'   [read_neuropil_counts()]. Used instead of `synapses` for synapse-mode regions.
#'
#' @return A list with `ids` (vector of neuron IDs in the subset) and
#'   `meta` (meta filtered to those IDs).
#'
#' @examples
#' \dontrun{
#' meta <- arrow::read_feather("gs://.../banc_888/banc_888_meta.feather")
#' edge <- arrow::read_feather("gs://.../banc_888/banc_888_edgelist_simple_v3.feather")
#' mb <- subset_by_region(meta, "banc_888", "mushroom_body", edgelist = edge)
#' message(length(mb$ids), " neurons in MB subset")
#' }
#'
#' @export
subset_by_region <- function(meta, dataset, region,
                             edgelist = NULL, synapses = NULL,
                             neuropil_counts = NULL) {
  spec <- region_filter_spec(region)
  id_col <- paste0(dataset, "_id")
  if (!id_col %in% colnames(meta)) {
    stop("meta does not contain ID column '", id_col, "'")
  }

  meta_meta_match <- function(m, pat, side = NA) {
    m_filt <- m %>%
      dplyr::filter(
        grepl(pat, super_class)    |
        grepl(pat, cell_class)     |
        grepl(pat, cell_sub_class) |
        grepl(pat, cell_type)
      )
    if (!is.na(side)) {
      m_filt <- m_filt %>% dplyr::filter(side == !!side)
    }
    m_filt
  }

  if (spec$mode == "metadata") {
    meta_subset <- meta_meta_match(meta, spec$pattern, spec$side)

  } else if (spec$mode == "metadata_with_kc_partners") {
    if (is.null(edgelist)) {
      stop("subset_by_region(region = 'mushroom_body') requires `edgelist`.")
    }
    kc_ids <- meta %>%
      dplyr::filter(cell_class == "kenyon_cell")
    if (!is.na(spec$side)) kc_ids <- kc_ids %>% dplyr::filter(side == !!spec$side)
    kc_ids <- kc_ids %>% dplyr::pull(.data[[id_col]])

    if (length(kc_ids) == 0) {
      meta_subset <- meta_meta_match(meta, spec$pattern, spec$side)
    } else {
      kc_partners <- edgelist %>%
        dplyr::filter(pre %in% kc_ids | post %in% kc_ids) %>%
        dplyr::mutate(pre  = ifelse(pre  %in% kc_ids, "KC", as.character(pre)),
                      post = ifelse(post %in% kc_ids, "KC", as.character(post))) %>%
        dplyr::group_by(pre, post) %>%
        dplyr::summarise(count = sum(count, na.rm = TRUE), .groups = "drop") %>%
        dplyr::filter(count >= spec$min_synapses)
      partner_ids <- setdiff(unique(c(kc_partners$pre, kc_partners$post)),
                             c(as.character(kc_ids), "KC"))
      meta_subset <- meta %>%
        dplyr::filter(
          (is.na(spec$side) | side == spec$side) &
          (
            grepl(spec$pattern, super_class)    |
            grepl(spec$pattern, cell_class)     |
            grepl(spec$pattern, cell_sub_class) |
            grepl(spec$pattern, cell_type)      |
            as.character(.data[[id_col]]) %in% partner_ids
          )
        )
    }

  } else if (spec$mode == "synapse" && !is.null(neuropil_counts)) {
    counts <- neuropil_counts %>% dplyr::filter(grepl(spec$pattern, neuropil))
    if (!is.na(spec$side)) {
      counts <- counts %>% dplyr::filter(side == spec$side)
    }
    if (nrow(counts) == 0) {
      stop("No neuropil in the count table matches region '", region, "'")
    }
    chosen_ids <- counts %>%
      dplyr::group_by(.data[[id_col]]) %>%
      dplyr::summarise(output_synapses = sum(output_synapses),
                       input_synapses = sum(input_synapses)) %>%
      dplyr::filter(output_synapses >= spec$min_synapses |
                    input_synapses >= spec$min_synapses) %>%
      dplyr::pull(.data[[id_col]])
    meta_subset <- meta %>%
      dplyr::filter(as.character(.data[[id_col]]) %in% as.character(chosen_ids))

  } else if (spec$mode == "synapse") {
    if (is.null(synapses)) {
      stop("subset_by_region(region = '", region,
           "') requires `synapses` or `neuropil_counts` (filter by neuropil).")
    }
    pre_col  <- if ("pre_root_id"  %in% colnames(synapses)) "pre_root_id"  else "pre"
    post_col <- if ("post_root_id" %in% colnames(synapses)) "post_root_id" else "post"

    syns <- synapses %>% dplyr::filter(grepl(spec$pattern, neuropil))
    if (!is.na(spec$side) && "side" %in% colnames(syns)) {
      syns <- syns %>% dplyr::filter(side == spec$side)
    }
    pre_ids <- syns %>%
      dplyr::count(.data[[pre_col]]) %>%
      dplyr::filter(n >= spec$min_synapses) %>%
      dplyr::pull(.data[[pre_col]])
    post_ids <- syns %>%
      dplyr::count(.data[[post_col]]) %>%
      dplyr::filter(n >= spec$min_synapses) %>%
      dplyr::pull(.data[[post_col]])
    chosen_ids <- unique(c(pre_ids, post_ids))
    meta_subset <- meta %>%
      dplyr::filter(.data[[id_col]] %in% chosen_ids)
  }

  ids <- na.omit(unique(meta_subset[[id_col]]))
  list(ids = ids, meta = meta_subset)
}

#' Read Synapse Counts per Neuron, Neuropil and Side
#'
#' Reads the small table that ships with the tutorial in `reference/data`
#' (see the README there). It lets us choose neurons by where they make
#' synapses without reading the full synapse table (20 GB for BANC).
#'
#' @param dataset Dataset name with version (default "banc_888").
#'
#' @return A tibble with columns `{dataset}_id`, `neuropil`, `side`,
#'   `output_synapses` and `input_synapses`.
#'
#' @export
read_neuropil_counts <- function(dataset = "banc_888") {
  path <- file.path("..", "data", paste0(dataset, "_neuropil_counts.parquet"))
  if (!file.exists(path)) {
    stop("No neuropil count table for ", dataset, " at ", path,
         ". One is provided for banc_888; for other datasets pass `synapses` to subset_by_region().")
  }
  arrow::read_parquet(path)
}

#' List SWC Files in Directory or ZIP Archive
#'
#' Lists all SWC files contained in a directory or ZIP archive.
#' Supports both local and GCS paths.
#'
#' @param zip_path Path to directory or ZIP file (can be gs:// for GCS or local path)
#' @param gcs_filesystem Optional GCS filesystem object (required for GCS paths)
#'
#' @return Character vector of SWC filenames
#'
#' @details
#' Automatically detects whether path is a directory or ZIP file.
#' For GCS paths to directories, uses gcsfs to list files.
#' For GCS paths to ZIPs, downloads temporarily to read file list.
#'
#' @examples
#' \dontrun{
#' # Local directory
#' swc_files <- list_swc_in_zip("~/data/skeletons/")
#'
#' # GCS directory
#' fs <- setup_gcs_filesystem()
#' swc_files <- list_swc_in_zip("gs://bucket/skeletons/", gcs_filesystem = fs)
#' }
#'
#' @export
list_swc_in_zip <- function(zip_path, gcs_filesystem = NULL) {
  is_gcs <- grepl("^gs://", zip_path)
  is_zip <- grepl("\\.zip$", zip_path, ignore.case = TRUE)

  if (is_gcs) {
    if (is.null(gcs_filesystem)) {
      stop("gcs_filesystem argument required for GCS paths")
    }

    # Strip gs:// prefix for gcsfs
    gcs_path_clean <- sub("^gs://", "", zip_path)

    if (is_zip) {
      # Handle ZIP file from GCS
      tmp_zip <- tempfile(fileext = ".zip")
      on.exit(unlink(tmp_zip), add = TRUE)

      cat("Downloading ZIP from GCS to read file list:", zip_path, "\n")
      builtins <- reticulate::import_builtins()

      gcs_file <- gcs_filesystem$open(gcs_path_clean, "rb")
      py_bytes <- gcs_file$read()
      gcs_file$close()

      out_file <- builtins$open(tmp_zip, "wb")
      out_file$write(py_bytes)
      out_file$close()

      # List files in ZIP
      file_list <- unzip(tmp_zip, list = TRUE)$Name
      swc_files <- file_list[grepl("\\.swc$", file_list, ignore.case = TRUE)]
    } else {
      # Handle directory from GCS
      cat("Listing SWC files from GCS directory:", zip_path, "\n")

      # List files in GCS directory
      file_list <- gcs_filesystem$ls(gcs_path_clean)

      # Filter for .swc files (basename only)
      swc_files <- basename(file_list[grepl("\\.swc$", file_list, ignore.case = TRUE)])
    }
  } else {
    # Local path
    if (is_zip) {
      # Handle local ZIP
      file_list <- unzip(zip_path, list = TRUE)$Name
      swc_files <- file_list[grepl("\\.swc$", file_list, ignore.case = TRUE)]
    } else {
      # Handle local directory
      swc_files <- list.files(zip_path, pattern = "\\.swc$", ignore.case = TRUE)
    }
  }

  cat("Found", length(swc_files), "SWC files\n")

  return(swc_files)
}

#' Read Neurons from Directory (Simplified)
#'
#' Simplified function to read SWC files using nat::read.neurons.
#' Supports both local and GCS directories.
#'
#' @param dir_path Path to directory containing SWC files (can be gs:// for GCS)
#' @param neuron_ids Vector of neuron IDs (SWC files will be named {id}.swc)
#' @param gcs_filesystem Optional GCS filesystem object (required for GCS paths)
#'
#' @return neuronlist object from nat package
#'
#' @details
#' This is a simple wrapper around nat::read.neurons that handles GCS paths.
#' For GCS paths, files are downloaded to a temporary directory first, then
#' read with nat::read.neurons.
#'
#' @examples
#' \dontrun{
#' # Local directory
#' neurons <- read_neurons_dir("/path/to/skeletons/", c("123", "456", "789"))
#'
#' # GCS access
#' fs <- setup_gcs_filesystem()
#' neurons <- read_neurons_dir("gs://bucket/skeletons/",
#'                            c("123", "456", "789"),
#'                            gcs_filesystem = fs)
#' }
#'
#' @export
read_neurons_dir <- function(dir_path, neuron_ids, gcs_filesystem = NULL) {
  is_gcs <- grepl("^gs://", dir_path)

  if (is_gcs) {
    if (is.null(gcs_filesystem)) {
      stop("gcs_filesystem argument required for GCS paths")
    }

    # Download files to temp directory
    tmp_dir <- tempfile()
    dir.create(tmp_dir)
    on.exit(unlink(tmp_dir, recursive = TRUE), add = TRUE)

    cat("Downloading", length(neuron_ids), "SWC files from GCS...\n")

    # Strip gs:// prefix for gcsfs
    gcs_path_clean <- sub("^gs://", "", dir_path)

    # Download each file
    builtins <- reticulate::import_builtins()
    downloaded <- 0
    for (id in neuron_ids) {
      swc_filename <- paste0(id, ".swc")
      swc_path_gcs <- paste(gcs_path_clean, swc_filename, sep = "/")
      swc_path_local <- file.path(tmp_dir, swc_filename)

      tryCatch({
        gcs_file <- gcs_filesystem$open(swc_path_gcs, "rb")
        py_bytes <- gcs_file$read()
        gcs_file$close()

        # Decode and write to temp file
        text_content <- py_bytes$decode("utf-8")
        writeLines(text_content, swc_path_local)
        downloaded <- downloaded + 1
      }, error = function(e) {
        warning("Could not download ", swc_filename, ": ", e$message)
      })
    }

    cat("✓ Downloaded", downloaded, "files\n")

    # Use nat::read.neurons on temp directory with parallelization
    cat("Reading neurons with nat::read.neurons (parallel)...\n")
    neurons <- nat::read.neurons(tmp_dir, pattern = "\\.swc$", format = "swc", .parallel = TRUE)

  } else {
    # Local path - use nat::read.neurons directly with parallelization
    swc_files <- paste0(neuron_ids, ".swc")
    cat("Reading", length(swc_files), "neurons with nat::read.neurons (parallel)...\n")
    neurons <- nat::read.neurons(dir_path, files = swc_files, format = "swc", .parallel = TRUE)
  }

  cat("✓ Loaded", length(neurons), "neurons\n")
  return(neurons)
}

#' Read Single SWC File from Directory or ZIP Archive
#'
#' Reads one SWC file from a directory or ZIP archive.
#' Returns parsed SWC data as a nat neuron object or data frame.
#'
#' @param zip_path Path to directory or ZIP file (can be gs:// for GCS or local path)
#' @param swc_filename Name of the SWC file (e.g., "neuron_123.swc")
#' @param gcs_filesystem Optional GCS filesystem object (required for GCS paths)
#' @param format Return format: "nat" (default), "dataframe", or "raw"
#'
#' @return
#' - If format="nat": A nat::neuron object with methods for plotting and analysis
#' - If format="dataframe": A data frame with columns: PointNo, Label, X, Y, Z, R, Parent
#' - If format="raw": Raw character vector of file lines
#'
#' @details
#' Automatically detects whether path is a directory or ZIP file.
#' For GCS directories, reads files directly without downloading.
#' For GCS ZIPs, downloads entire ZIP to temporary file first.
#'
#' The nat::neuron object provides many useful methods:
#' - plot3d() / plot() for visualization
#' - summary() for morphology statistics
#' - Cable length, Strahler analysis, etc.
#'
#' SWC format specification:
#' - PointNo: Point identifier (positive integer)
#' - Label: Type (0=undefined, 1=soma, 2=axon, 3=dendrite, etc.)
#' - X, Y, Z: 3D coordinates in nanometers
#' - R: Radius in nanometers
#' - Parent: Parent point identifier (-1 for root)
#'
#' @examples
#' \dontrun{
#' # Read as nat neuron object (recommended)
#' neuron <- read_swc_from_zip("~/data/skeletons.zip", "neuron_123.swc")
#' plot3d(neuron)
#' summary(neuron)
#'
#' # Read as data frame for custom analysis
#' neuron_df <- read_swc_from_zip("~/data/skeletons.zip",
#'                                "neuron_123.swc",
#'                                format = "dataframe")
#' ggplot(neuron_df, aes(X, Y)) + geom_path()
#'
#' # GCS access
#' fs <- setup_gcs_filesystem()
#' neuron <- read_swc_from_zip("gs://bucket/skeletons.zip",
#'                             "neuron_123.swc",
#'                             gcs_filesystem = fs)
#' }
#'
#' @export
read_swc_from_zip <- function(zip_path, swc_filename,
                               gcs_filesystem = NULL,
                               format = c("nat", "dataframe", "raw")) {
  format <- match.arg(format)
  is_gcs <- grepl("^gs://", zip_path)
  is_zip <- grepl("\\.zip$", zip_path, ignore.case = TRUE)

  # Read file content based on source type
  if (is_gcs) {
    if (is.null(gcs_filesystem)) {
      stop("gcs_filesystem argument required for GCS paths")
    }

    # Strip gs:// prefix for gcsfs
    gcs_path_clean <- sub("^gs://", "", zip_path)

    if (is_zip) {
      # Handle ZIP file from GCS
      tmp_zip <- tempfile(fileext = ".zip")
      on.exit(unlink(tmp_zip), add = TRUE)

      cat("Downloading ZIP from GCS:", zip_path, "\n")
      builtins <- reticulate::import_builtins()

      gcs_file <- gcs_filesystem$open(gcs_path_clean, "rb")
      py_bytes <- gcs_file$read()
      gcs_file$close()

      out_file <- builtins$open(tmp_zip, "wb")
      out_file$write(py_bytes)
      out_file$close()

      # Extract file from ZIP
      cat("Reading", swc_filename, "from ZIP...\n")
      con <- unz(tmp_zip, swc_filename)
      lines <- readLines(con)
      close(con)
    } else {
      # Handle directory from GCS
      cat("Reading", swc_filename, "from GCS directory:", zip_path, "\n")
      builtins <- reticulate::import_builtins()

      # Construct full path to SWC file
      # Use paste with forward slashes for GCS (not file.path which uses system separator)
      swc_path <- paste(gcs_path_clean, swc_filename, sep = "/")

      # Read file directly from GCS
      gcs_file <- gcs_filesystem$open(swc_path, "rb")
      py_bytes <- gcs_file$read()
      gcs_file$close()

      # Decode bytes to string in Python, then split in R
      text_content <- py_bytes$decode("utf-8")
      lines <- strsplit(text_content, "\n")[[1]]
    }
  } else {
    # Local path
    if (is_zip) {
      # Handle local ZIP
      cat("Reading", swc_filename, "from ZIP...\n")
      con <- unz(zip_path, swc_filename)
      lines <- readLines(con)
      close(con)
    } else {
      # Handle local directory
      cat("Reading", swc_filename, "from directory:", zip_path, "\n")
      swc_path <- file.path(zip_path, swc_filename)
      lines <- readLines(swc_path)
    }
  }

  # Return raw if requested
  if (format == "raw") {
    return(lines)
  }

  # Write to temp file for parsing
  tmp_swc <- tempfile(fileext = ".swc")
  on.exit(unlink(tmp_swc), add = TRUE)
  writeLines(lines, tmp_swc)

  # Parse with nat or as data frame
  if (format == "nat") {
    neuron <- nat::read.neuron(tmp_swc)
    cat("✓ Loaded neuron:", nrow(neuron$d), "points\n")
    return(neuron)
  } else {
    # Parse as data frame
    neuron_df <- parse_swc(lines)
    return(neuron_df)
  }
}

#' Parse SWC File Content
#'
#' Parses SWC format data into a structured data frame.
#'
#' @param lines Character vector of SWC file lines
#'
#' @return Data frame with columns: PointNo, Label, X, Y, Z, R, Parent
#'
#' @details
#' SWC format:
#' - Lines starting with # are comments (skipped)
#' - Data lines: PointNo Label X Y Z R Parent
#' - Label types: -1=root, 0=undefined, 1=soma, 2=axon, 3=dendrite,
#'   4=apical dendrite, 5-6=custom, 7=primary dendrite, 9=primary neurite
#'
#' @examples
#' \dontrun{
#' lines <- readLines("neuron.swc")
#' neuron_df <- parse_swc(lines)
#' }
#'
#' @export
parse_swc <- function(lines) {
  # Remove comments and empty lines
  data_lines <- lines[!grepl("^#", lines) & nchar(trimws(lines)) > 0]

  if (length(data_lines) == 0) {
    warning("No data found in SWC file")
    return(data.frame())
  }

  # Parse into data frame
  # Expected format: PointNo Label X Y Z R Parent
  swc_df <- read.table(text = data_lines,
                       col.names = c("PointNo", "Label", "X", "Y", "Z", "R", "Parent"),
                       colClasses = c("integer", "integer", "numeric", "numeric",
                                     "numeric", "numeric", "integer"))

  cat("✓ Parsed SWC:", nrow(swc_df), "points\n")

  return(swc_df)
}

#' Batch Read Multiple SWC Files from ZIP
#'
#' Efficiently reads multiple SWC files from a ZIP archive.
#' Useful for loading a set of neurons at once.
#'
#' @param zip_path Path to ZIP file (can be gs:// for GCS or local path)
#' @param swc_filenames Character vector of SWC filenames to read
#' @param gcs_filesystem Optional GCS filesystem object (required for GCS paths)
#' @param format Return format: "nat" (default), "dataframe", or "neuronlist"
#' @param show_progress Show progress messages (default: TRUE)
#'
#' @return
#' - If format="nat": Named list of nat::neuron objects
#' - If format="dataframe": Named list of data frames
#' - If format="neuronlist": A nat::neuronlist object (for batch operations)
#'
#' @details
#' For GCS paths, the ZIP is downloaded once, then all requested files are
#' extracted. This is much faster than calling read_swc_from_zip() repeatedly.
#'
#' The "neuronlist" format returns a nat::neuronlist object which supports:
#' - Batch plotting: plot3d(neurons)
#' - Batch operations: nlapply()
#' - Summary statistics across neurons
#'
#' @examples
#' \dontrun{
#' # Read as neuronlist (recommended for multiple neurons)
#' neurons <- batch_read_swc_from_zip("skeletons.zip",
#'                                    c("n1.swc", "n2.swc"),
#'                                    format = "neuronlist")
#' plot3d(neurons)
#' summary(neurons)
#'
#' # Read as list of neurons
#' neurons <- batch_read_swc_from_zip("skeletons.zip",
#'                                    c("n1.swc", "n2.swc"))
#' plot3d(neurons[[1]])
#' }
#'
#' @export
batch_read_swc_from_zip <- function(zip_path, swc_filenames,
                                    gcs_filesystem = NULL,
                                    format = c("nat", "dataframe", "neuronlist"),
                                    show_progress = TRUE) {
  format <- match.arg(format)
  is_gcs <- grepl("^gs://", zip_path)
  is_zip <- grepl("\\.zip$", zip_path, ignore.case = TRUE)

  # Setup for reading
  local_zip_path <- NULL
  if (is_gcs && is_zip) {
    # Download ZIP from GCS only if it's a ZIP file
    if (is.null(gcs_filesystem)) {
      stop("gcs_filesystem argument required for GCS paths")
    }

    tmp_zip <- tempfile(fileext = ".zip")
    on.exit(unlink(tmp_zip), add = TRUE)

    if (show_progress) cat("Downloading ZIP from GCS:", zip_path, "\n")
    builtins <- reticulate::import_builtins()

    # Strip gs:// prefix for gcsfs
    gcs_path_clean <- sub("^gs://", "", zip_path)

    gcs_file <- gcs_filesystem$open(gcs_path_clean, "rb")
    py_bytes <- gcs_file$read()
    gcs_file$close()

    out_file <- builtins$open(tmp_zip, "wb")
    out_file$write(py_bytes)
    out_file$close()

    local_zip_path <- tmp_zip
  }

  # Read all requested files
  result <- list()
  n_files <- length(swc_filenames)

  for (i in seq_along(swc_filenames)) {
    filename <- swc_filenames[i]

    if (show_progress) {
      cat(sprintf("[%d/%d] Reading %s...\n", i, n_files, filename))
    }

    # Read file based on source type
    if (is_gcs) {
      if (is_zip) {
        # Read from downloaded ZIP
        con <- unz(local_zip_path, filename)
        lines <- readLines(con)
        close(con)
      } else {
        # Read directly from GCS directory
        gcs_path_clean <- sub("^gs://", "", zip_path)
        # Use paste with forward slashes for GCS (not file.path which uses system separator)
        swc_path <- paste(gcs_path_clean, filename, sep = "/")

        builtins <- reticulate::import_builtins()
        gcs_file <- gcs_filesystem$open(swc_path, "rb")
        py_bytes <- gcs_file$read()
        gcs_file$close()

        # Decode bytes to string in Python, then split in R
        text_content <- py_bytes$decode("utf-8")
        lines <- strsplit(text_content, "\n")[[1]]
      }
    } else {
      # Local path
      if (is_zip) {
        # Read from local ZIP
        con <- unz(zip_path, filename)
        lines <- readLines(con)
        close(con)
      } else {
        # Read from local directory
        swc_path <- file.path(zip_path, filename)
        lines <- readLines(swc_path)
      }
    }

    # Parse based on format
    if (format == "dataframe") {
      result[[filename]] <- parse_swc(lines)
    } else {
      # Parse with nat (for both "nat" and "neuronlist")
      tmp_swc <- tempfile(fileext = ".swc")
      writeLines(lines, tmp_swc)
      result[[filename]] <- nat::read.neuron(tmp_swc)
      unlink(tmp_swc)
    }
  }

  if (show_progress) cat("✓ Loaded", n_files, "SWC files\n")

  # Convert to neuronlist if requested
  if (format == "neuronlist") {
    result <- nat::as.neuronlist(result)
  }

  return(result)
}


# Function to download and read SWC file
read_swc_neuron <- function(neuron_id, swc_path, temp_dir) {
  tryCatch({
    # Find SWC file for this neuron
    swc_pattern <- paste0(neuron_id, ".swc")
    gsutil_cmd <- paste("gsutil ls", swc_path, "| grep", swc_pattern)
    swc_file <- system(gsutil_cmd, intern = TRUE, ignore.stderr = TRUE)
    
    if (length(swc_file) == 0) return(NULL)
    
    # Download to temp location
    temp_file <- file.path(temp_dir, basename(swc_file))
    download_cmd <- paste("gsutil cp", swc_file, temp_file)
    system(download_cmd, ignore.stdout = TRUE, ignore.stderr = TRUE)
    
    # Read SWC
    if (file.exists(temp_file)) {
      neuron <- read.neuron(temp_file)
      return(neuron)
    }
    return(NULL)
  }, error = function(e) {
    return(NULL)
  })
}

# Custom cosine similarity for sparse matrices
cosine_similarity_sparse <- function(X) {
  # X is a sparse matrix (features x samples)
  # Normalize each column (sample)
  col_norms <- sqrt(colSums(X^2))
  col_norms[col_norms == 0] <- 1  # Avoid division by zero
  
  X_norm <- t(t(X) / col_norms)
  
  # Compute cosine similarity
  sim_matrix <- as.matrix(crossprod(X_norm))
  
  return(sim_matrix)
}

#' Download a File from the Public Bucket Once and Return the Local Copy
#'
#' Large tables that cannot be filtered on the server (for example the FAFB
#' synapse table, 2 GB, or the maleCNS edgelist, 3.4 GB) are downloaded once
#' into a cache folder outside the tutorial, then read locally with Arrow.
#' Local paths are returned unchanged.
#'
#' @param path A gs:// path in the public bucket, or a local path.
#' @param cache_dir Where to keep downloads (default: the R user cache folder).
#'
#' @return The local path to the file.
#'
#' @export
cache_gcs_file <- function(path, cache_dir = tools::R_user_dir("sjcabs", "cache")) {
  if (!grepl("^gs://", path)) return(path)
  local <- file.path(cache_dir, sub("^gs://", "", path))
  if (!file.exists(local)) {
    dir.create(dirname(local), recursive = TRUE, showWarnings = FALSE)
    url <- sub("^gs://", "https://storage.googleapis.com/", path)
    cat("Downloading", basename(path), "to", dirname(local), "(once)...\n")
    tmp <- paste0(local, ".part")
    curl::curl_download(url, tmp, quiet = TRUE)
    file.rename(tmp, local)
  }
  local
}

#' Read a Simple Edgelist and Filter It While Reading
#'
#' Whole-CNS edgelists are large (maleCNS v0.9: 143 million rows, 3.4 GB).
#' Loading one whole into R needs more memory than most laptops have. This
#' downloads the file once (see [cache_gcs_file()]), reads it with Arrow one batch at a time and
#' keeps only rows with `count >= min_count` and/or `norm >= min_norm` before
#' anything is loaded into R.
#'
#' @param path Local or gs:// path to a Feather (Arrow IPC) edgelist.
#' @param min_count Keep edges with at least this many synapses (optional).
#' @param min_norm Keep edges whose normalised weight is at least this (optional).
#'
#' @return A tibble with the filtered edges.
#'
#' @export
read_edgelist <- function(path, min_count = NULL, min_norm = NULL) {
  # Read one record batch at a time (arrow::open_dataset() can clash with a
  # pyarrow already loaded through reticulate)
  file <- arrow::ReadableFile$create(cache_gcs_file(path))
  on.exit(file$close())
  reader <- arrow::RecordBatchFileReader$create(file)
  kept <- list()
  n_total <- 0
  for (i in seq_len(reader$num_record_batches) - 1) {
    batch <- reader$get_batch(i)
    n_total <- n_total + batch$num_rows
    keep <- rep(TRUE, batch$num_rows)
    if (!is.null(min_count)) keep <- keep & as.vector(batch$count) >= min_count
    if (!is.null(min_norm))  keep <- keep & as.vector(batch$norm) >= min_norm
    kept[[length(kept) + 1]] <- as.data.frame(batch[which(keep), ])
  }
  edges <- tibble::as_tibble(dplyr::bind_rows(kept))
  cat("✓ Kept", format(nrow(edges), big.mark = ","), "of",
      format(n_total, big.mark = ","), "edges\n")
  edges
}
