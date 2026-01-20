import pandas as pd
import numpy as np
import argparse, os
from pathlib import Path

def solve_for_z(mat, desired_links):
    
    z = 0.0001            
    max_iter = 1000  

    for _ in range(max_iter):

        mat2 = mat/(1+z*mat)
        
        z_new = desired_links / np.sum(mat2)
        z = z_new

    return z

def reconstruct_network(N1, N2, p_mat, w_mat, seed):

    rng = np.random.default_rng(seed)
    rands = rng.random((N1, N2))
    weight_matrix = np.where(p_mat < rands, 0, w_mat)

    return weight_matrix


ap = argparse.ArgumentParser()
ap.add_argument("--outdir", type = str, default = ".", help = "Directory to write Wbf.csv")
ap.add_argument("--samples", type = int, required = True, help = "Number of reconstructed samples to generate") 
ap.add_argument("--density", type = float, required = True, help = "Density to use for bank-firm reconstruction") 

args = ap.parse_args()

os.makedirs(args.outdir, exist_ok=True)
args.outdir = Path(args.outdir)

df = pd.read_csv("bank_data.csv")
df2 = pd.read_csv("firm_data.csv", dtype = {'NACE2':str, 'firm_id':str})

rev_col = "Revenues from sales and services"
raw_col = "Raw, consum. mat. and goods for resale"
srv_col = "Services"
eq_col  = "TOTAL SHAREHOLDERS' FUNDS"

ri = df2[rev_col].values
ci = (df2[raw_col] + df2[srv_col]).values
Ei_firm = df2[eq_col].values

C = df["Corporate loans"].astype(float).values
B = df2["Due to banks all"].astype(float).values

banks = df["name"].astype(str).values
firms = df2["firm_id"].astype(str).values

N1 = len(C)
N2 = len(B)

num_samples = args.samples
link_density = args.density

mat = np.outer(C, B) #compute the product CB for all pairs
desired_links = N1 * N2 * link_density

z = solve_for_z(mat, desired_links)

p_mat = z*mat/(1+z*mat)
WW = np.sqrt(np.sum(B) * np.sum(C)) 
w_mat = mat/(WW*p_mat)

print('BANK-FIRM RECONSTRUCTION')
print('real links: {}'.format(desired_links))
print('rec links: {}'.format(p_mat.sum()))

# generate ensemble of reconstructed networks
for i in range(num_samples):

    seed = 10_000 + i
    it = args.outdir / f"iter_{i:02d}"
    it.mkdir(exist_ok=True)

    weight_mat = reconstruct_network(N1, N2, p_mat, w_mat, seed)
    
    W_mat = pd.DataFrame(weight_mat, index = banks, columns = firms)

    bf_edgelist = W_mat.stack() \
                      .reset_index() \
                      .rename(columns={'level_0':'bank', 'level_1':'firm', 0:'weight'})
    
    bf_edgelist = bf_edgelist[bf_edgelist['weight'] > 0]

    bf_edgelist.to_csv(os.path.join(it, 'edgelist-bankfirm_{}.csv'.format(i)))
    
