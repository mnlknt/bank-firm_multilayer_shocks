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

def reconstruct_network(N, p_mat, w_mat, seed):

    rng = np.random.default_rng(seed)
    rands = rng.random((N, N))

    weight_matrix = np.where(p_mat < rands, 0, w_mat)

    return weight_matrix


ap = argparse.ArgumentParser()
ap.add_argument("--outdir", type = str, default = ".", help = "Directory to write Wb.csv")
ap.add_argument("--samples", type = int, required = True, help = "Number of reconstructed samples to generate") 
ap.add_argument("--density", type = float, required = True, help = "Density to use for firm-firm reconstruction") 
args = ap.parse_args()

os.makedirs(args.outdir, exist_ok = True)
args.outdir = Path(args.outdir)

df = pd.read_csv("bank_data.csv")

A = df["Interbank assets"].astype(float).values
L = df["Interbank liabilities"].astype(float).values
N = len(L)
banks = df["name"].astype(str).values 

num_samples = args.samples
link_density = args.density

mat = np.outer(A, L) #so that the p_ij corresponds to element ij of the matrix mat
np.fill_diagonal(mat, 0)

desired_links = N * (N-1) * link_density

z = solve_for_z(mat, desired_links)

p_mat = z*mat/(1+z*mat)
WW = np.sqrt(np.sum(L) * np.sum(A))
w_mat = mat/(WW*p_mat) #gives nan when p_mat is zero (on the diagonal)

print('BANK-BANK RECONSTRUCTION')
print('real links: {}'.format(desired_links))
print('rec links: {}'.format(p_mat.sum()))

# generate ensemble of reconstructed networks
for i in range(num_samples):

    seed = 10_000 + i
    it = args.outdir / f"iter_{i:02d}"
    it.mkdir(exist_ok=True)

    weight_mat = reconstruct_network(N, p_mat, w_mat, seed) 
    
    #add row and column names to matrix
    W_mat = pd.DataFrame(weight_mat, index = banks, columns = banks)

    bank_edgelist = W_mat.stack() \
                      .reset_index() \
                      .rename(columns={'level_0':'bank_source', 'level_1':'bank_target', 0:'weight'})
    
    bank_edgelist = bank_edgelist[bank_edgelist['weight'] > 0]

    #save edgelist to csv
    bank_edgelist.to_csv(os.path.join(it, 'edgelist-banks_{}.csv'.format(i)))



