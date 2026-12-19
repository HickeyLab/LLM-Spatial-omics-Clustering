# Seurat anchor transfer using the staged continuous feature data layer.
args <- commandArgs(trailingOnly = TRUE)
if (!requireNamespace("Seurat", quietly = TRUE) ||
    !requireNamespace("SeuratObject", quietly = TRUE)) {
  message("This worker has no usable Seurat/SeuratObject installation.")
  quit(status = 3L)
}
version <- as.character(utils::packageVersion("Seurat"))
if (utils::packageVersion("Seurat") < "4.0.0") {
  message("This adapter requires Seurat 4.0 or newer.")
  quit(status = 3L)
}
if (length(args) != 5L) stop("Expected directory, cell count, feature count, folds, and seed.")
folder <- args[1L]
n_cells <- as.integer(args[2L])
n_features <- as.integer(args[3L])
folds <- as.integer(args[4L])
seed <- as.integer(args[5L])
set.seed(seed)
Seurat::setThreads(2L)

# Do not reinterpret signed z-scores as nonnegative UMI counts.
make_object <- function(values) {
  assay <- SeuratObject::CreateAssayObject(data = values)
  SeuratObject::CreateSeuratObject(counts = assay, assay = "Markers")
}

con <- file(file.path(folder, "features.f32"), "rb")
values <- readBin(con, what = "numeric", n = n_cells * n_features, size = 4L, endian = "little")
close(con)
if (length(values) != n_cells * n_features || any(!is.finite(values))) {
  stop("Incorrect feature payload.")
}
features <- matrix(values, nrow = n_features, ncol = n_cells,
                   dimnames = list(sprintf("marker%04d", seq_len(n_features)),
                                   sprintf("cell%09d", seq_len(n_cells))))
rm(values)

transfer <- function(fold) {
  train <- utils::read.table(file.path(folder, sprintf("train_%d.tsv", fold)),
                             header = FALSE, col.names = c("position", "label"))
  query_pos <- scan(file.path(folder, sprintf("query_%d.tsv", fold)), quiet = TRUE)
  if (anyDuplicated(train$position) || anyDuplicated(query_pos) || any(train$position %in% query_pos)) {
    stop("Invalid held-out fold memberships.")
  }
  if (length(unique(train$label)) == 1L) {
    return(data.frame(position = query_pos, label = train$label[[1L]], dimensions = 0L))
  }
  train_features <- features[, train$position, drop = FALSE]
  nonconstant <- rownames(train_features)[apply(train_features, 1, stats::var) > 0]
  max_pc <- min(30L, length(nonconstant) - 1L, nrow(train) - 1L, length(query_pos) - 1L)
  if (max_pc < 2L) stop("Insufficient nonconstant marker dimensions or cells for anchor transfer.")
  dims <- seq_len(max_pc)
  ref <- make_object(train_features)
  query <- make_object(features[, query_pos, drop = FALSE])
  ref <- Seurat::ScaleData(ref, features = nonconstant, verbose = FALSE)
  ref <- Seurat::RunPCA(ref, features = nonconstant, npcs = max_pc, seed.use = seed, verbose = FALSE)
  k <- min(nrow(train) - 1L, length(query_pos) - 1L)
  anchors <- Seurat::FindTransferAnchors(
    reference = ref, query = query, features = nonconstant, reference.reduction = "pca",
    reduction = "pcaproject", dims = dims, k.anchor = min(5L, k), k.score = min(30L, k),
    k.filter = NA, verbose = FALSE
  )
  anchor_pairs <- methods::slot(anchors, "anchors")
  # Seurat's weighting uses unique anchor cells. Keep the standard 50
  # neighbors when the fold contains that many unique anchors.
  k_weight <- min(50L, length(unique(anchor_pairs[, "cell1"])),
                  length(unique(anchor_pairs[, "cell2"])))
  if (k_weight < 2L) stop("Too few unique cells anchored for transfer weighting.")
  ref_labels <- stats::setNames(paste0("label-", train$label), colnames(ref))
  pred <- Seurat::TransferData(
    anchorset = anchors, refdata = ref_labels, dims = dims, k.weight = k_weight,
    prediction.assay = FALSE, store.weights = FALSE, verbose = FALSE
  )
  by_cell <- match(colnames(query), rownames(pred))
  if (anyNA(by_cell)) stop("TransferData did not return all query cells.")
  assigned <- as.character(pred$predicted.id[by_cell])
  if (any(!assigned %in% ref_labels)) stop("TransferData returned a label absent in reference.")
  data.frame(position = query_pos, label = as.integer(sub("^label-", "", assigned)),
             dimensions = max_pc)
}

predictions <- lapply(seq_len(folds), function(fold) {
  message(sprintf("Seurat %s fold %d/%d", version, fold, folds))
  value <- transfer(fold)
  gc(verbose = FALSE)
  value
})
utils::write.table(do.call(rbind, predictions), file.path(folder, "r_predictions.tsv"),
                   row.names = FALSE, col.names = FALSE, sep = "\t", quote = FALSE)
writeLines(c(version, R.version.string), file.path(folder, "versions.txt"))
