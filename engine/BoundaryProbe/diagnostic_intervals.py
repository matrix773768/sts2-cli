"""Paired changes in ranking and calibration, retaining each natural source world as a cluster."""
from panels import *
from statistics_value import clustered
def run():
    conf=read(OUT/"formal-seal.json");a=conf["alpha"]
    windows=[];bias=[];absolute=[];wins=[];uncorrected=[];pure=[]
    for path in sorted((LOG/"formal-battle/B").glob("*.gz")):
        for r in load(path)["rows"]:
            for m in r["menus"]:
                i=m["chosen"]
                if not m["deploy"] or m["terminal"][i]:continue
                raw=m["raw"][i];probe=m["probe"][i];fixed=(1-a)*raw+a*probe
                hp=r["hp"];windows.append(r["world"]);bias.append(fixed-raw)
                absolute.append(abs(fixed-hp)-abs(raw-hp));wins.append(int(fixed<=0 and hp>0)-int(raw<=0 and hp>0))
                uncorrected.append(raw-hp);pure.append(probe-hp)
    ranks=read(OUT/"forced-rank-diagnostic.json");groups=[];hits=[];gap=[];menus=[];regret=[]
    def correct(actual,forecast):return float(actual*forecast>0)+.5*(forecast==0)
    for menu in ranks["rows"]:
        w=menu["world"];opts=menu["options"];menus.append(w)
        raw_pick=max(opts,key=lambda x:x["raw"]);fix_pick=max(opts,key=lambda x:x["corrected"])
        regret.append(raw_pick["hp"]-fix_pick["hp"])
        for x,y in itertools.combinations(opts,2):
            z=x["hp"]-y["hp"]
            if not z:continue
            groups.append(w)
            old=x["raw"]-y["raw"];new=x["corrected"]-y["corrected"]
            hits.append(correct(z,new)-correct(z,old));gap.append(abs(new-z)-abs(old-z))
    write(OUT/"diagnostic-paired-intervals.json",dict(
        realized_B=dict(corrected_minus_raw_bias=clustered(windows,bias),corrected_minus_raw_absolute_error=clustered(windows,absolute),
            raw_bias=clustered(windows,uncorrected),probe_bias=clustered(windows,pure),false_nonpositive_rate_change=clustered(windows,wins)),
        development_branches=dict(direction_change=clustered(groups,hits),gap_absolute_error_change=clustered(groups,gap),regret_change=clustered(menus,regret))))
if __name__=="__main__":run()

