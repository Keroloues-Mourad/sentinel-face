import pandas as pd
d=pd.read_csv("nist_sp800_22_results.csv")
d["src"]=d["source"].str.slice(0,2)
order=['Frequency (Monobit)','Block Frequency','Runs','Longest Run of Ones','Binary Matrix Rank','Discrete Fourier Transform','Non-overlapping Template','Overlapping Template','Universal (Maurer)','Linear Complexity','Serial','Approximate Entropy','Cumulative Sums','Random Excursions','Random Excursions Variant']
print("rows",len(d),"total p",int(d['p-values'].sum()),"fails",int((d.Verdict=='FAIL').sum()))
for s in ['S1','S2','S3','S4']:
    sub=d[d.src==s]
    print(s,"minp",sub['min p'].min(),"minunif",sub['Uniformity p'].min(),"verdicts",sub['Verdict'].value_counts().to_dict())
print()
for t in order:
    row=[t]
    for s in ['S1','S2','S3','S4']:
        v=d[(d.src==s)&(d.Test==t)]['Pass rate'].iloc[0]
        row.append(f"{v*100:.1f}")
    print(" | ".join(row))
