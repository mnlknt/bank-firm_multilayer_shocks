import argparse, json, numpy as np, pandas as pd
from pathlib import Path

def update_L(Wb, init_equity, h):
    L = np.zeros_like(Wb, dtype=float)
    active = (h < 1.0)
    select = active & (init_equity > 0)
    Wb_scaled = Wb / init_equity.reshape(-1, 1)
    L[select, :] = Wb_scaled[select]
    L[h >= 1.0, :] = 0.0
    L[:, h >= 1.0] = 0.0
    return L


def debtrank(h0, Wb, init_equity, max_iterations=1000):
    h_prev = np.zeros_like(h0)
    h = h0.copy()
    alpha = 2 # non linear debtrank

    for k in range(max_iterations):

        L = update_L(Wb, init_equity, h)
        h_new = h.copy()

        h_transformed = h * np.exp(alpha * (h-1)) 
        h_prev_transformed =  h_prev * np.exp(alpha * (h_prev-1))


        delta_h = h_transformed - h_prev_transformed
        incr = L @ delta_h  
        
        active = (h < 1.0)
        h_new = h + incr * active.astype(float)
        h_new[active] = np.minimum(h_new[active], 1.0)

        h_prev = h.copy()
        h = h_new.copy()
        if np.allclose(h, h_prev, rtol=1e-12, atol=1e-12):
            break

    return h

p = argparse.ArgumentParser()
p.add_argument("--firms_kept",   required = True)
p.add_argument("--banks",        required = True)
p.add_argument("--firm_edgelist",   required = True)  
p.add_argument("--bank_firm_edgelist",  required = True)  
p.add_argument("--bank_edgelist",   required = True)  
p.add_argument("--hmin",         required = True)
p.add_argument("--hd",         required = True)
p.add_argument("--hu",         required = True)
p.add_argument("--esri",         required = True)
p.add_argument("--outdir",       required = True)
p.add_argument("--node_to_shock",   required = True)

p.add_argument("--strict_shapes", action = "store_true", help = "kept for compatibility.")
args = p.parse_args()

OUTDIR = Path(args.outdir)
OUTDIR.mkdir(parents = True, exist_ok = True)

nd = args.node_to_shock

bk_df = pd.read_csv(args.banks)
bk_df["bank_id"] = bk_df["name"].astype(str)

df2 = pd.read_csv(args.firms_kept, dtype = {'NACE2':str, 'firm_id':int})

banks = bk_df.bank_id
firms = df2.firm_id.sort_values()

bk_df = bk_df.set_index("bank_id")
df2 = df2.set_index("firm_id")
df2.sort_index(inplace = True)

rev_col = "Revenues from sales and services"
raw_col = "Raw, consum. mat. and goods for resale"
srv_col = "Services"
eq_col  = "TOTAL SHAREHOLDERS' FUNDS"

b_df  = pd.read_csv(args.bank_edgelist,  index_col = 0)
bf_df = pd.read_csv(args.bank_firm_edgelist, index_col = 0)


Wb_df = b_df.pivot_table(
    index = "bank_source",
    columns = "bank_target",
    values = "weight",
    fill_value = 0)

Wbf_df = bf_df.pivot_table(
    index = "bank",
    columns = "firm",
    values = "weight",
    fill_value = 0)

Wb_df = Wb_df.reindex(index = banks, columns = banks, fill_value = 0)
Wbf_df = Wbf_df.reindex(index = banks, columns = firms, fill_value = 0)

E_alpha = pd.to_numeric(bk_df['Total equity'], errors="coerce").to_numpy(dtype=float)
ri = pd.to_numeric(df2[rev_col], errors="coerce").to_numpy(dtype=float)
ci = (pd.to_numeric(df2[raw_col], errors="coerce") + pd.to_numeric(df2[srv_col], errors="coerce")).to_numpy(dtype=float)
Ei_firm = pd.to_numeric(df2[eq_col], errors="coerce").to_numpy(dtype=float)

Nb = len(banks)
Nf = len(firms)

W_b  = Wb_df.to_numpy(dtype=float)           
W_bf = Wbf_df.to_numpy(dtype=float)    

firmwise = pd.read_csv(args.hmin, index_col = None)
firmwise_d = pd.read_csv(args.hd, index_col = None)
firmwise_u = pd.read_csv(args.hu, index_col = None)

firmwise.set_index('node', inplace = True)
firmwise_d.set_index('node', inplace = True)
firmwise_u.set_index('node', inplace = True)

firmwise.sort_index(inplace = True)
firmwise_d.sort_index(inplace = True)
firmwise_u.sort_index(inplace = True)

node_labels = firmwise.columns[1:]

firm_h_arrays = {
    c: pd.to_numeric(firmwise[c], errors="coerce").to_numpy(dtype=float)
    for c in node_labels
}
firm_hd_arrays = {
    c: pd.to_numeric(firmwise_d[c], errors="coerce").to_numpy(dtype=float)
    for c in node_labels
}
firm_hu_arrays = {
    c: pd.to_numeric(firmwise_u[c], errors="coerce").to_numpy(dtype=float)
    for c in node_labels
}

esri_df = pd.read_csv(args.esri, index_col=None)

fsri_vals = []
dr_total_vals = []

vv = E_alpha / np.sum(E_alpha) if np.sum(E_alpha) > 0 else np.ones_like(E_alpha) / len(E_alpha)
init_equity = E_alpha.copy()

hdf = pd.DataFrame()
hdf['node'] = banks
hdf['h_alpha'] = np.zeros(len(banks))

for c in node_labels:

    h_final = firm_h_arrays[c]                
    h_d = firm_hd_arrays[c]
    h_u = firm_hu_arrays[c]  

    delta_p = np.maximum(0, (1-h_u)*ri - (1-h_d)*ci)
    
    h_1 = np.zeros(Nb, dtype=float)

    #min_factor for all firms
    min_factor = np.where(Ei_firm > 0, np.minimum(1.0, delta_p / Ei_firm), 0.0)

    #weighted sum over firms for each bank
    sum_term = W_bf @ min_factor

    #divide by E_alpha
    h_1 = np.where(E_alpha > 0, sum_term / E_alpha, 0.0)

    #cap h_1 to be maximum 1
    h_1 = np.minimum(h_1, 1)
 
    FSRI = float(np.sum((E_alpha * h_1) / np.sum(E_alpha))) if np.sum(E_alpha) > 0 else 0.0
    fsri_vals.append(FSRI)
    
    h0 = h_1.copy()
    hh_final = debtrank(h0, W_b, init_equity, max_iterations=1000)   
    dr_total = float(np.sum(hh_final * vv))
    dr_total_vals.append(dr_total)

    hdf['h_alpha'] += pd.Series(h0)
    
hdf['h_alpha'] = hdf['h_alpha']/Nf  #average over all shock scenarios
hdf.to_csv(args.outdir + f'/avg_h_alpha_convergence_{nd}.csv')


outdf = pd.DataFrame()
outdf['node'] = node_labels
outdf['ESRI'] = esri_df.ESRI.values
outdf['FSRI'] = fsri_vals
outdf['DR'] = dr_total_vals
outdf = outdf.sort_values(by = ['node'])

out = {
  "node": outdf['node'].tolist(),
  "ESRI": outdf['ESRI'].tolist(),
  "FSRI": outdf['FSRI'].tolist(),
  "DR":   outdf['DR'].tolist()
}
outpath = Path(args.outdir) / f"metrics_convergence_{nd}.json"
outpath.write_text(json.dumps(out, indent=2))
