This repository contains codes to run the reconstruction of a multilayer bank-firm network and shock propagation dynamics. It outputs an ensemble of reconstructed networks, each with computed values of ESRI, FSRI and DebtRank. A summary json file with the statistics of each score on the ensemble is also generated.

The project uses both **Python** and **R**.

## Requirements
- Python 3.8+
- numpy
- R >= 4.4

## Installation Python
pip install -r requirements.txt

## Installation R
**Choose which to install based on operating system (see install_packages.R file)**  
Rscript install_packages.R

## Input data format

The codes expect three CSV input files. **Dummy datasets are provided for a sample run of the codes, which are randomly generated and do not correspond to any real data**.

### 1. ipt-opt-rows-expanded.csv

Input-Output tables to compute the in-strength for each NACE2 sector.  
The data used in the paper was downloaded from https://www.istat.it/tavole-di-dati/il-sistema-di-tavole-input-output-anni-2015-2019/

**Format**  
- CSV file  
- Header and index equal to NACE2 sectors  

### 2. firm_data.csv

The CSV file with all firm data.

**Format**  
- CSV file  
- Header with required column names  

**Required columns**  
| Column | Description |  
|------|------------|  
| firm_id | ID of firm (integer) |  
| NACE2 | NACE 2 code of firm (string) |  
| Revenues from sales and services | Revenues from sales and services (float) |  
| Raw, consum. mat. and goods for resale | Raw materials, consumable materials and goods for resale (float)|  
| Services | Purchased services from other companies (float) |  
| TOTAL SHAREHOLDERS' FUNDS | Total assets - total liabilities (float) |  
| Due to banks all | Total amount due to banks, current and beyond 12 months (float) |  

### 2. bank_data.csv

The CSV file with all bank data.

**Format**  
- CSV file  
- Header with required column names  

**Required columns**  
| Column | Description |  
|------|------------|  
| name | name of bank (string) |  
| Interbank assets | Interbank assets (float) |  
| Interbank liabilities | Interbank liabilities (float) |  
| Corporate loans | Corporate loans (float)|  
| Total equity | Total equity (float) |  

### Additional information

Keep codes and data in the same directory.  
Be sure to have enough space to save the reconstructed samples, or diminish the number of samples in the run_all.py file.  
The files  
- run_all.py  
- run_esri.R  
- run_esri_onestep.R   
need to be edited for each selected scenario, read comments on files for further information.  
For further information on the ESRI computation and it's tunable parameters, refer to https://github.com/ch-diem/misestimation_from_aggregation

### How to run
Once the files mentioned above have been tuned for a specific scenario, run only the run_all.py file.

### Notice
This project uses code from repository misestimation_from_aggregation licensed under GPL-3.0.
