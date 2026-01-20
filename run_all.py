import os
import sys
import subprocess
import json
import numpy as np
from pathlib import Path
import time
import pandas as pd

num_samples = 100

#compute also reconstruction?
rec = 'yes' # 'yes' or 'no', choose no when reconstructed networks have already been computed

firm_d = 0.0056
bank_firm_d = 0.017
bank_d = 0.18
model = 'multilayer'

BASE = Path.cwd()
OUT  = BASE / "outputs_{}x_{}".format(num_samples, model)
OUT.mkdir(exist_ok=True)

RECON_FIRM = BASE / "firm_reconstruction.py"
ENS_GENERATION = BASE / "ensembles_generation_firm.py"
RECON_BF   = BASE / "bank-firm_reconstruction.py"
RECON_B    = BASE / "bank_reconstruction.py"

FIRMS_KEPT = BASE / "firm_data.csv"
BANKS      = BASE / "bank_data.csv"
ESS        = BASE / "ess_NACE2-rows-expanded.csv"

def run_py(script, args):
    cmd = [sys.executable, str(script), *map(str, args)]
    subprocess.run(cmd, check=True)

def run_R(script, args):
    cmd = ["Rscript", str(script), *map(str, args)]
    subprocess.run(cmd, check=True)

### RECONSTRUCTION ###

if(rec == 'yes'):
    rec_path = Path(BASE / f"reconstruction_variables_{model}.csv")

    start_time = time.time()

    try:
        if(rec_path.exists()):

            run_py(ENS_GENERATION, ["--outdir", OUT, "--samples", num_samples, "--model", model])
            run_py(RECON_BF,   ["--outdir", OUT, "--samples", num_samples, "--density", bank_firm_d])
            run_py(RECON_B,    ["--outdir", OUT, "--samples", num_samples, "--density", bank_d])

        else:

            run_py(RECON_FIRM, ["--outdir", OUT, "--density", firm_d, "--model", model])
            run_py(ENS_GENERATION, ["--outdir", OUT, "--samples", num_samples, "--model", model])
            run_py(RECON_BF,   ["--outdir", OUT, "--samples", num_samples, "--density", bank_firm_d])
            run_py(RECON_B,    ["--outdir", OUT, "--samples", num_samples, "--density", bank_d])

    except subprocess.CalledProcessError as e:
        print(f"ERROR:\n  {e.cmd}\nReturn code: {e.returncode}")
        raise

    end_time = time.time()
    tot_time = end_time-start_time
    print(f"Total time taken to reconstruct {num_samples} samples: {tot_time}")


### SHOCK PROPAGATION

# specify in the run_esri.R/run_esri_onestep.R which nodes to shock, default is all nodes

#node to shock
n = 'all' #label to use for all outputs

#compute one-step iteration or not?
onestep = 'no' # 'yes' or 'no'

if onestep == 'yes':

    ESRI_R     = BASE / "run_esri_onestep.R"
    FSRI_DR    = BASE / "compute_fsri-dr_onestep.py"    

elif onestep == 'no':

    ESRI_R     = BASE / "run_esri.R"
    FSRI_DR    = BASE / "compute_fsri-dr.py"

else:
    print("Wrong value chosen for onestep")


start_time = time.time()

rows = []

for k in range(0, num_samples):

    it = OUT / f"iter_{k:02d}"
    it.mkdir(exist_ok = True)

    f_el = it / f"edgelist-firms_{k}.csv"

    try:

        if onestep == 'yes':

            run_R(ESRI_R, [f_el, FIRMS_KEPT, ESS, it])

            run_py(FSRI_DR, [
                "--firms_kept", FIRMS_KEPT,
                "--banks",      BANKS,
                "--firm_edgelist",  f_el,
                "--bank_firm_edgelist", it / f"edgelist-bankfirm_{k}.csv",
                "--bank_edgelist",  it / f"edgelist-banks_{k}.csv",
                "--hmin",       it / f"hmat_one_step_{n}.csv",
                "--hd",       it / f"hdmat_one_step_{n}.csv",
                "--hu",       it / f"humat_one_step_{n}.csv",
                "--esri",       it / f"ESRI_one_step_{n}.csv",
                "--outdir",     it,
                "--node_to_shock", n
            ])            

        else:

            run_R(ESRI_R, [f_el, FIRMS_KEPT, ESS, it])

            run_py(FSRI_DR, [
                "--firms_kept", FIRMS_KEPT,
                "--banks",      BANKS,
                "--firm_edgelist",  it / f"edgelist-firms_{k}.csv",
                "--bank_firm_edgelist", it / f"edgelist-bankfirm_{k}.csv",
                "--bank_edgelist",  it / f"edgelist-banks_{k}.csv",
                "--hmin",       it / f"hmat_convergence_{n}.csv",
                "--hd",       it / f"hd_convergence_{n}.csv",
                "--hu",       it / f"hu_convergence_{n}.csv",
                "--esri",       it / f"ESRI_convergence_{n}.csv",
                "--outdir",     it,
                "--node_to_shock", n
            ])

    except subprocess.CalledProcessError as e:
        print(f"ERROR: subprocess failed in iteration {k}. Command:\n  {e.cmd}\nReturn code: {e.returncode}")
        print("Check the script output in the iteration folder and R/Python errors shown above.")
        raise

    if onestep == 'yes':
        metrics_path = it / "metrics_onestep_{}.json".format(n)

        try:
            mj = json.loads(metrics_path.read_text())
        except Exception as e:
            raise RuntimeError(f"Iteration {k:02d}: failed to parse {metrics_path}: {e}")

        if not all(key in mj for key in ("node", "ESRI", "FSRI", "DR")):
            raise RuntimeError(f"Iteration {k:02d}: metrics_onestep.json missing required keys. Found keys: {list(mj.keys())}")

    else:
        metrics_path = it / "metrics_convergence_{}.json".format(n)

        try:
            mj = json.loads(metrics_path.read_text())
        except Exception as e:
            raise RuntimeError(f"Iteration {k:02d}: failed to parse {metrics_path}: {e}")

        if not all(key in mj for key in ("node", "ESRI", "FSRI", "DR")):
            raise RuntimeError(f"Iteration {k:02d}: metrics.json missing required keys. Found keys: {list(mj.keys())}")

    if not metrics_path.exists():
        raise FileNotFoundError(
            f"Iteration {k:02d}: expected metrics.json at {metrics_path} but file not found. "
            f"Check compute_fsri_dr_oncen.py output."
        )

    rows.append(mj)

end_time = time.time()
tot_time = end_time-start_time
print(f"Total time taken to propagate shocks on {num_samples} samples: {tot_time}")


#### SUMMARIZE RESULTS 

if onestep == 'yes':

    if len(rows) == 0:
        raise RuntimeError("No successful iterations completed; 'rows' is empty.")

    sectors_all = [tuple(r["node"]) for r in rows]
    if len(set(sectors_all)) != 1:
        raise RuntimeError("Node labels/order differ across iterations. Ensure each iteration reports sectors in the same order.")

    sectors = list(rows[0]["node"])

    def collect_matrix(rows, key):
        mats = []
        for idx, r in enumerate(rows, start=1):
            arr = np.array(r[key], dtype=float)
            if arr.shape[0] != len(sectors):
                raise RuntimeError(f"Iteration {idx}: length of {key} ({arr.shape[0]}) != number nodes ({len(sectors)}).")
            mats.append(arr)
        return np.vstack(mats)

    ESRI_mat = collect_matrix(rows, "ESRI")
    FSRI_mat = collect_matrix(rows, "FSRI")
    DR_mat   = collect_matrix(rows, "DR")

    summary = {
    "nodes":   sectors,
    "ESRI_mean": ESRI_mat.mean(axis=0).tolist(),
    "ESRI_std":  ESRI_mat.std(axis=0, ddof=1).tolist(),
    "FSRI_mean": FSRI_mat.mean(axis=0).tolist(),
    "FSRI_std":  FSRI_mat.std(axis=0, ddof=1).tolist(),
    "DR_mean":   DR_mat.mean(axis=0).tolist(),
    "DR_std":    DR_mat.std(axis=0, ddof=1).tolist()
    }
    (OUT / f"summary_{num_samples}x_onestep_{n}.json").write_text(json.dumps(summary, indent=2))
    print("\nSaved:", OUT / f"summary_{num_samples}x_onestep_{n}.json")

else:

    if len(rows) == 0:
        raise RuntimeError("No successful iterations completed; 'rows' is empty.")

    sectors_all = [tuple(r["node"]) for r in rows]
    if len(set(sectors_all)) != 1:
        raise RuntimeError("Sector labels/order differ across iterations. Ensure each iteration reports sectors in the same order.")

    sectors = list(rows[0]["node"])

    def collect_matrix(rows, key):
        mats = []
        for idx, r in enumerate(rows, start=1):
            arr = np.array(r[key], dtype=float)
            if arr.shape[0] != len(sectors):
                raise RuntimeError(f"Iteration {idx}: length of {key} ({arr.shape[0]}) != number sectors ({len(sectors)}).")
            mats.append(arr)
        return np.vstack(mats)

    ESRI_mat = collect_matrix(rows, "ESRI")
    FSRI_mat = collect_matrix(rows, "FSRI")
    DR_mat   = collect_matrix(rows, "DR")

    summary = {
    "node":   sectors,
    "ESRI_mean": ESRI_mat.mean(axis=0).tolist(),
    "ESRI_std":  ESRI_mat.std(axis=0, ddof=1).tolist(),
    "FSRI_mean": FSRI_mat.mean(axis=0).tolist(),
    "FSRI_std":  FSRI_mat.std(axis=0, ddof=1).tolist(),
    "DR_mean":   DR_mat.mean(axis=0).tolist(),
    "DR_std":    DR_mat.std(axis=0, ddof=1).tolist()
    }
    (OUT / f"summary_{num_samples}x_convergence_{n}.json").write_text(json.dumps(summary, indent=2))
    print("\nSaved:", OUT / f"summary_{num_samples}x_convergence_{n}.json")
