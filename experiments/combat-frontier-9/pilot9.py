from host9 import *
def turns(frames):
    x={}
    for f in frames:
        b=f.get('board')
        if b and not b['terminal'] and b.get('enemies'):x.setdefault(b['turn'],b)
    return list(x.values())
def collect():
    h.setup()
    data=[]
    with closing(h.port.Paired())as ob:
        for r,b in subset('lab'):
            d=get(U/'labObs/Plan'/(r['id']+'.gz'))['doc']['result']['world']
            t=d['tape']
            frames=ob(**h.pv.hdr(b),actions=t,init=True)
            assert frames[-1]['settled']==d['settled'][0]['hp']
            data.append([r,turns(frames)])
    log(W/'dev.gz',data)
def read():
    seen=Counter()
    for r,z in get(W/'dev.gz'):
        for i,e in enumerate(z[0]['enemies']):
            k=e['kind'].split('"')[1]
            if seen[k]>=1:continue
            seen[k]+=1
            print(k,[(b['round'],t['intent'],t['attack'],t['block'],dict(t['powers']).get('Strength',0)) for b in z[:10] if len(b['enemies'])>i and (t:=b['enemies'][i])['hp']>0 and t['kind']==e['kind']])
if __name__=='__main__':
    if sys.argv[1]=='collect':collect()
    read()
