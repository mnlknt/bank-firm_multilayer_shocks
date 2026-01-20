import pandas as pd
import numpy as np
import argparse, os

def equation_to_solve(dn, df_instrength):

    used_cols = dn.NACE2.unique()
    sect_sums = []
    for sect in used_cols:

        sin_sect = df_instrength[sect]
        dnf = dn[dn.NACE2 == sect]

        cols = np.where(df_instrength.index.isin(dnf.firm_id))
        rows = np.arange(0, len(dnf))

        pmat = np.column_stack((rows, cols[0]))

        outer_prod = np.multiply.outer(dnf.sout.to_numpy(), sin_sect.to_numpy())

        outer_prod[pmat[:,0], pmat[:,1]] = 0 
        outer_prod = outer_prod.flatten() 
        outer_prod = outer_prod[outer_prod != 0] 
        sect_sums.extend(outer_prod)

    sect_sums = np.array(sect_sums)

    return sect_sums


def z_solution(a, N2, link_density, dn, df_instrength, max_iter):

    desired = (N2 * (N2 - 1) * link_density)
    sect_sums = equation_to_solve(dn, df_instrength)

    for _ in range(max_iter): 
		
        result = np.array(sect_sums/(1 + a * sect_sums)).sum()
        x = desired/result
        a = x

    return a


ap = argparse.ArgumentParser()
ap.add_argument("--outdir", type = str, default = ".", help = "Directory to write Wf.csv")
ap.add_argument("--density", type = float, default = ".", help = "Density to use for firm-firm reconstruction")
ap.add_argument("--model", type = str, default = ".", help = "Setup used")
args = ap.parse_args()

os.makedirs(args.outdir, exist_ok = True)

IN_STRENGTH_FILE = "in_strength_by_sector.csv"
df_instrength = pd.read_csv(IN_STRENGTH_FILE, index_col=0)  
df_instrength.index = df_instrength.index.astype(str)

df2 = pd.read_csv("firm_data.csv", dtype = {'NACE2':str, 'firm_id':str})

rev_col = "Revenues from sales and services"
raw_col = "Raw, consum. mat. and goods for resale"
srv_col = "Services"
eq_col  = "TOTAL SHAREHOLDERS' FUNDS"

firms = df2["firm_id"].astype(str).values

ri = df2[rev_col].values
ci = (df2[raw_col] + df2[srv_col]).values
Ei_firm = df2[eq_col].values

p = df2["NACE2"].astype(str).tolist()

df2[rev_col] = pd.to_numeric(df2[rev_col], errors='coerce').fillna(0)
df2[raw_col] = pd.to_numeric(df2[raw_col], errors='coerce').fillna(0)
df2[srv_col] = pd.to_numeric(df2[srv_col], errors='coerce').fillna(0)

out_strength = df2[rev_col].values
in_strength = (df2[raw_col] + df2[srv_col]).values

N2 = len(out_strength)

if df_instrength.shape[0] != N2:
    raise ValueError(f"in_strength_by_sector.csv rows ({df_instrength.shape[0]}) != number of firms ({N2}).")

dn = df2[['firm_id', 'NACE2']].copy()
dn.loc[:, 'sin'] = in_strength
dn.loc[:, 'sout'] = out_strength

link_density = args.density

# compute value of z to use for reconstruction
z0 = 0.0000001 
z = z_solution(z0, N2, link_density, dn, df_instrength, max_iter = 200)

# compute variables for reconstruction
sin_sectors = df_instrength.stack() \
                      .reset_index() \
                      .rename(columns = {'j':'target', 'level_1':'sector', 0:'weight'})

# Keep only edges > 0
sin_sectors = sin_sectors[sin_sectors['weight'] > 0]

pair_nodes = dn[['firm_id', 'NACE2', 'sout']].merge(dn[['firm_id', 'NACE2', 'sout']], how = 'cross', suffixes = ('_source', '_target'))

# drop columns not needed
pair_nodes.drop(columns = ['sout_target', 'NACE2_target'], inplace = True)

# remove self-loops
condition = pair_nodes['firm_id_source'] == pair_nodes['firm_id_target']
pair_nodes = pair_nodes.loc[~condition]
pair_nodes.reset_index(drop = True, inplace = True)

# add info on in-strength by sector
pair = pd.merge(pair_nodes, sin_sectors, left_on = ['NACE2_source', 'firm_id_target'], 
                  right_on = ['sector', 'target'], how = 'left')

# remove columns not needed
pair.drop(columns = ['target', 'sector'], inplace = True)
pair.dropna(inplace = True)
pair.reset_index(drop = True, inplace = True)

# compute the probabilities for each possible link
pair['ps'] = (z * pair.sout_source * pair.weight)/(1 + z * pair.sout_source * pair.weight)

# compute sum of ps and use it to check that it is equal to the total number of links of the network
sps = pair.ps.sum()
desired = (N2 * (N2 - 1) * link_density)
print('FIRM RECONSTRUCTION')
print('real links: {}'.format(desired))
print('rec links: {}'.format(sps))

# compute the total outgoing strength of each sector
wtot = dn.groupby(by = ['NACE2'])['sout'].sum()
wtot = pd.DataFrame(wtot)
wtot.reset_index(inplace = True)
wtot.rename(columns = {'sout':'wtot'}, inplace = True)

# add column wtot to pair_nodes
pair = pd.merge(pair, wtot, left_on = ['NACE2_source'], 
                  right_on = ['NACE2'], how = 'left')
pair.drop(columns = ['NACE2'], inplace = True)
                  
# compute weights for each link
pair['ws'] = (pair.sout_source * pair.weight)/(pair.wtot*pair.ps)
pair.ws = pair.ws.fillna(0)

#save
pair.to_csv(f"reconstruction_variables_{args.model}.csv")






