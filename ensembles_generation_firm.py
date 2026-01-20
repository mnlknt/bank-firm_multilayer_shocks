import pandas as pd
import numpy as np
import argparse, os
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--outdir", type = str, default = ".", help = "Directory to write Wf.csv")
ap.add_argument("--samples", type = int, required = True, help = "Number of reconstructed samples to generate") 
ap.add_argument("--model", type = str, default = ".", help = "Setup used")
args = ap.parse_args()

os.makedirs(args.outdir, exist_ok = True)
args.outdir = Path(args.outdir)

model = args.model
pair = pd.read_csv(f'reconstruction_variables_{model}.csv', index_col = 0)

#generate ensembles

num_samples = args.samples

columns = ['firm_id_source', 'firm_id_target', 'ws']
    
# generate ensemble of reconstructed networks
for i in range(num_samples):

    it = args.outdir / f"iter_{i:02d}"
    it.mkdir(exist_ok=True)

    seed = 10_000 + i
    rng = np.random.default_rng(seed)

    random_numbers = rng.random(len(pair)) #generate list of random numbers
    pair['randoms'] = random_numbers
    
    mask = pair.randoms/pair.ps < 1 #where this is true I have a link
    
    df = pair[mask][columns] #select only the columns I need for the edgelist
    df.reset_index(drop = True, inplace = True)
        
    df.to_csv(os.path.join(it, 'edgelist-firms_{}.csv'.format(i)))



