# install_packages.R

if(!requireNamespace("remotes", quietly = TRUE)) install.packages("remotes")

# Install from GitHub archive URLs

# install zip for Windows 
#remotes::install_url("https://github.com/ch-diem/misestimation_from_aggregation/raw/main/fastcascade_0.9.3.1.zip")
#remotes::install_url("https://github.com/ch-diem/misestimation_from_aggregation/raw/main/GLcascade_0.9.3.1.zip")

# install tar.gz for Linux/Mac
remotes::install_url("https://github.com/ch-diem/misestimation_from_aggregation/raw/main/fastcascade_0.9.3.1.tar.gz")
remotes::install_url("https://github.com/ch-diem/misestimation_from_aggregation/raw/main/GLcascade_0.9.3.1.tar.gz")

# install CRAN packages if missing
cran_pkgs <- c("data.table", "igraph")
for(pkg in cran_pkgs){
  if(!requireNamespace(pkg, quietly = TRUE)) install.packages(pkg)
}
