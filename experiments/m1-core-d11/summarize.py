"""Flat tables for evaluation domains and compute-matched learning comparisons."""
import csv
import numpy as np
from common import *
from budget import receipts
def main():
    conf=read(E/"confirmation.gz")
    chosen=read(E/"selected.json")
    rec=[r for r in receipts() if not r["pilot"]]
    with (E/"learning.csv").open("x",newline="") as f:
        w=csv.writer(f);w.writerow(["mode","width","nominal_prefix","seed","epochs","parameters","presentations","steps","training_seconds","batch128_inference_us_per_root","train_nll","dev_nll","A_broad_nll","B_encounter_macro_nll","C_species_macro_nll"])
        for r in sorted(rec,key=lambda x:x["key"]):
            m=conf["models"][r["key"]]["metrics"]
            bvals=[v["nll"] for k,v in m.items() if k.startswith("enc/") and k.split("/")[1] in B and k.endswith("/broad")]
            w.writerow([r[k] for k in ("mode","width","n","seed","epochs","parameters","presentations","steps","seconds","inference_us")]+r["curves"][-1]+[m["A/broad"]["nll"],np.mean(bvals),m["macro/C/broad"]["nll"]])
    primary={}
    for mode in ("id","both","mechanism"):
        ms=[conf["models"][f"{mode}-128-100000-{s}-8"]["metrics"] for s in [19,43]]
        for k in ("A/broad","B/broad","C/broad","A/stress","B/stress","C/stress","macro/C/broad","macro/B/broad","risk/mid","source/synergy"):
            primary.setdefault(k,{})[mode]={metric:float(np.mean(values)) if (values:=[m[k][metric] for m in ms if m[k][metric] is not None]) else None for metric in ms[0][k]}
    per_enemy={}
    for enc in C:
        row={}
        for mode in ("id","both","mechanism"):
            row[mode]=np.mean([conf["models"][f"{mode}-128-100000-{s}-8"]["metrics"]["enc/"+enc+"/broad"]["nll"] for s in [19,43]])
        per_enemy[enc]=row
    c=conf["contrasts"]["both-id"]
    gates=dict(A=c["A/broad"]["nll"][2]<.02,B=c["B/broad"]["nll"][2]<0,C=c["C/broad"]["nll"][2]<0,
               old=conf["d1_overlap"]["paired"]["nll"][2]<0)
    save(E/"summary.json",dict(primary=primary,per_C_enemy_broad_nll=per_enemy,paired=c,selected=chosen,promotion_gates=gates,promote=all(gates.values())))
if __name__=="__main__":main()
