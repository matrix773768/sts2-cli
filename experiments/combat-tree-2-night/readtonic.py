"""The diagnostic arms omit D1. Use only observed references in the aggregator."""
from tonic import *
import csv
def report():
    nativecost.LABELS['J']='Choice'
    plan=get(TR+'/lock.json');records=[]
    assert pin(HOME/'tonic.py')==get('tonic-plan.json')['source']
    for i,q in enumerate(plan['sample'][1:],1):
        x=get(f'{TR}/{i}.gz')
        assert x['key']==q['key']
        arm=plan['arms'];start=i%len(arm)
        assert x['order']==arm[start:]+arm[:start]
        records.extend(nativecost.extract(dict(key=q['rank'],room=q['room'],donor=q['donor'],enemy=q['enemy'],order=x['order']),x['results'],x.get('repeat')))
    # An interrupted report may already have written the per-battle records.
    def append_once(name,data):
        p=DOC/name
        if not p.exists():return table(name,data)
        saved=list(csv.DictReader(p.open(encoding='utf-8-sig')))
        assert saved==[{k:str(r[k])for k in r}for r in data]
    nativecost.table=append_once
    nativecost.describe(records,['P','r','E58'],'TONIC')
if __name__=='__main__':report()
