import pandas as pd

FIRMS_FILE = "firm_data.csv"
IPT_FILE   = "ipt-opt-rows-expanded.csv"
OUT_FILE   = "in_strength_by_sector.csv"

rev_col = "Revenues from sales and services"
raw_col = "Raw, consum. mat. and goods for resale"
srv_col = "Services"
eq_col  = "TOTAL SHAREHOLDERS' FUNDS"

df2 = pd.read_csv(FIRMS_FILE, dtype = {"NACE2" : str})

df2[rev_col] = pd.to_numeric(df2[rev_col], errors='coerce').fillna(0)
df2[raw_col] = pd.to_numeric(df2[raw_col], errors='coerce').fillna(0)
df2[srv_col] = pd.to_numeric(df2[srv_col], errors='coerce').fillna(0)

out_strength = df2[rev_col].to_numpy()
in_strength  = (df2[raw_col] + df2[srv_col]).to_numpy()
p_list       = df2["NACE2"].astype(str).tolist()
N2           = len(out_strength)

print(f"loaded {N2} firms with valid cols.")

ipt_df = pd.read_csv(IPT_FILE, index_col=0)
ipt_df.index   = ipt_df.index.astype(str)
ipt_df.columns = ipt_df.columns.astype(str)

#ADDED THIS PART 
ipt_df = ipt_df.drop(columns = 'total')
ipt_df = ipt_df.drop('total')

print(f"loaded IPT matrix with shape {ipt_df.shape}.")

in_strength_by_sector = {pi: {} for pi in ipt_df.columns}

firms = []
for j in range(N2):
    p_j    = p_list[j]    #NACE2 sector        
    s_j_in = in_strength[j]  #in-strength of firm
    if p_j not in ipt_df.index:
        print(f"Sector {p_j} not in list")
        continue
    else:
        firms.append(df2.firm_id[j]) #keep track of firm id!
    col_pj = ipt_df.loc[p_j].astype(float)
    denom  = col_pj.sum()
    for p_i in ipt_df.columns:
        if denom == 0:
            s_pi_to_j = 0.0
        else:
            s_pi_to_pj = col_pj.get(p_i, 0.0)
            s_pi_to_j  = s_j_in * s_pi_to_pj / denom
        in_strength_by_sector[p_i][j] = s_pi_to_j

df_out = pd.DataFrame({p_i: pd.Series(in_strength_by_sector[p_i], dtype = 'float64')
                       for p_i in ipt_df.columns})

df_out.index = pd.Series(firms)
df_out.index.name = "j"

df_out.to_csv(OUT_FILE, float_format="%.12g")
