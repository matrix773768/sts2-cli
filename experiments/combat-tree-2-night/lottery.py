"""Blindly play Jackpot once on controlled fresh Eel openings and inventory public outcomes."""
from bay import *
def pilots(n,start=18900):
    keys=disjoint(n,start)
    for prev in ('relay-end','duet','wash'):
        assert set(keys).isdisjoint(r['seed']for r in get(prev+'/lock.json')['items'])
    return [dict(seed=k,init=True,control=dict(enc='TERROR_EEL_ELITE',remove=[0]*7,add=[['Jackpot',0]]))for k in keys]
def lottery(n='256',dst='lottery'):
    ready53();w=register()
    seq=pilots(int(n))
    keep(dst+'/lock.json',dict(items=seq,source=pin(HOME/'lottery.py'),policy='forced Jackpot, no information before play'))
    hist=Counter();prints={}
    with closing(gates8.Probe('g3'))as pr:
        for i,req in enumerate(seq):
            file=dst+'/'+str(i)+'.gz'
            if not (OUT/file).exists():
                guard()
                f,=pr(**req)
                j=next(i for i,c in enumerate(f['board']['hand'])if c['kind']=='Jackpot')
                a=next(i for i,s in enumerate(f['detail'])if s.startswith('PlayCard')and int(re.findall(r'\d+',s)[0])==j)
                nf,=pr(actions=[a])
                save(file,dict(initial=f,after=nf,index=a))
            v=get(file);b=v['after']['board']
            assert len(b['hand'])==7 and b['enemies'][0]['hp']==125
            for c in b['hand'][4:]:
                assert c['base_cost']==c['level']==0
                name=c['kind'];hist[name]+=1
                if name not in prints:prints[name]=c
                assert c==prints[name]
    print(hist,flush=True)
    save(dst+'/prints.json',prints)
    for k,c in sorted(prints.items()):print(k,w.math5.val(c))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
