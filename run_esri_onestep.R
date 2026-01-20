.libPaths(c("/home/anna/R/x86_64-pc-linux-gnu-library/4.4", .libPaths()))

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 4) {
  stop("Usage: run_esri_onestep.R <Wf.csv> <firms_kept.csv> <ess.csv> <outdir>")
}
Wf_path <- args[1]  #edgelist path
firms_path <- args[2] #firms kept path
ess_path  <- args[3] #ess path
outdir    <- args[4] #out directory


suppressPackageStartupMessages({
  library(data.table); library(Matrix); library(igraph)
  library(GLcascade); library(fastcascade); library(parallel)
})


cat("run_esri_onestep.R - starting\n")


w_dt <- tryCatch({
  fread(Wf_path, header = TRUE)
}, error = function(e) {
  stop("Failed reading Wf_path: ", Wf_path, "\nError: ", e$message)
})

w_dt[, V1 := NULL]
names(w_dt) <- c("source", "target", "weight")


nodes <- tryCatch({
  fread(firms_path, header = TRUE, select = c("firm_id", "NACE2"))
}, error = function(e) {
  stop("Failed reading firms_path: ", firms_path, "\nError: ", e$message)
})
names(nodes) <- c("node", "code")
nodes[, code := sprintf("%02d", as.integer(code))]

G <- graph_from_data_frame(w_dt, directed = TRUE, vertices = nodes)
G <- t(simplify(G))
adj_matrix <- as_adjacency_matrix(G, attr = "weight", sparse = TRUE)

codes <- data.frame(matrix(ncol = 2, nrow = vcount(G)))
colnames(codes) <- c("node", "code")
codes$node <- V(G)$name
codes$code <- V(G)$code

ess_mat <- tryCatch({
  fread(ess_path, header = TRUE)
}, error = function(e) {
  stop("Failed reading ess_path: ", firms_path, "\nError: ", e$message)
})

ess_mat[, 1 := NULL]
ess_matrix <- as.matrix(ess_mat)

rownames(ess_matrix) <- sprintf("%02d", as.integer(colnames(ess_mat)))
colnames(ess_matrix) <- sprintf("%02d", as.integer(colnames(ess_mat)))
firm_subset <- as.character(sort(unique(codes$code)))

ess_mat_sec <- ess_matrix[firm_subset, firm_subset]
cores <- detectCores()
n <- length(codes$code)
sectors <- sort(unique(codes$code))
m <- length(sectors)

codes$code[is.na(codes$code)] <- "9999"

### MODIFY THE PSIMAT HERE ###

# psi_mat = n times m (sparse) matrix, where element ij takes values between 0 and 1 and specifies the the shock to firm i in scenario j
# see 'https://github.com/ch-diem/misestimation_from_aggregation' for more info

nodes_to_shock <- codes$node
#nodes_to_shock <- c("0", "1", "2", "3", "4")

psi_mat <- matrix(0, nrow = n, ncol = length(nodes_to_shock))
idx <- which(codes$node %in% nodes_to_shock)
psi_mat[cbind(idx, seq_along(idx))] <- 1
nd <- "all"

############################################

nace4 <- as.character(codes$code)

ESRI <- GL_cascade(W = adj_matrix,
                   p = nace4,
                   p_market = nace4,
                   ess_mat_sec = ess_mat_sec,
                   psi_mat = psi_mat,
                   use_rcpp = FALSE,
                   ncores = cores,
                   track_h = TRUE,
                   eps = 1e9,
                   conv_type = 1)


E <- as.matrix(ESRI$ESRI)
de <- as.data.table(E)
de$node <- nodes_to_shock  #ID OF NODE SHOCKED HERE

hd <- as.matrix(ESRI$hd_T_mat)
hu <- as.matrix(ESRI$hu_T_mat)
hmin <- pmin(1 - hd, 1 - hu)

hmin_dt <- as.data.table(hmin)
setnames(hmin_dt, old = names(hmin_dt), new = nodes_to_shock) #the column name is the id of the node that I shocked
hmin_dt[, node := codes$node]
hmin_dt[, sector := codes$code]

setcolorder(hmin_dt, c("node", "sector", nodes_to_shock))
out_hmin <- file.path(outdir, paste0("hmat_one_step_", nd, ".csv"))
fwrite(hmin_dt, out_hmin)

# save hu
hu_dt <- as.data.table(1 - hu)
setnames(hu_dt, old = names(hu_dt), new = nodes_to_shock) #the column name is the id of the node that I shocked
hu_dt[, node := codes$node]
hu_dt[, sector := codes$code]
setcolorder(hu_dt, c("node", "sector", nodes_to_shock))
out_hu <- file.path(outdir, paste0("humat_one_step_", nd, ".csv"))
fwrite(hu_dt, out_hu)

# save hd
hd_dt <- as.data.table(1 - hd)
setnames(hd_dt, old = names(hd_dt), new = nodes_to_shock) #the column name is the id of the node that I shocked
hd_dt[, node := codes$node]
hd_dt[, sector := codes$code]
setcolorder(hd_dt, c("node", "sector", nodes_to_shock))
out_hd <- file.path(outdir, paste0("hdmat_one_step_", nd, ".csv"))
fwrite(hd_dt, out_hd)


ES <- as.matrix(ESRI$ESRI)
esri_dt <- data.table(node = nodes_to_shock, shock = 1,
                      ESRI = as.numeric(ES[, "ESRI_weight_1"]),
                      ESRI_d = as.numeric(ES[, "ESRI_d_weight_1"]),
                      ESRI_u = as.numeric(ES[, "ESRI_u_weight_1"]))

out_esri <- file.path(outdir, paste0("ESRI_one_step_", nd, ".csv"))
fwrite(esri_dt, out_esri)
