"""Describe screening enrichment and effective survival denominators."""
import numpy as np
from common import *
from evaluate import read_panel
def main():
    rs,h,half,screen,fail=read_panel("confirm")
    p=h[:,0]/h.sum(1);alive=h[:,1:].sum(1)
    def summarize(ix):
        return dict(roots=len(ix),families=len({rs[i]["family"] for i in ix}),observed_death=p[ix].mean(),
            mid=int(((p[ix]>=.2)&(p[ix]<.8)).sum()),zero_survivor=int((alive[ix]==0).sum()),
            insufficient=int((alive[ix]<10).sum()),eligible=int((alive[ix]>=10).sum()))
    out={}
    for domain in ("all","A","B","C"):
        for group in ("all","broad","stress"):
            ix=[i for i,r in enumerate(rs) if domain in ("all",r["domain"]) and group in ("all",r["stratum"])]
            out[domain+"/"+group]=summarize(ix)
    save(E/"panel-summary.json",out)
if __name__=="__main__":main()
