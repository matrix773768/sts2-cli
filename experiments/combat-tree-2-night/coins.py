"""Isolated development replay of first observed failures in capsules."""
from capsule import *
def failures():
    return {v['key']:v for path in (OUT/'coinsDEV').glob('*.gz') if not (v:=get(path))['ok'] and v.get('initial')}
def diag(x='22305'):
    r=failures()[x];s=r['initial']['state']
    os.environ['RUST_BACKTRACE']='1'
    with service('v18')as h,observe('v18')as u:
        g=ordinary(get('newdom/'+x+'.gz')['frame']|r['facts'])
        for c in r['calls']:
            q=quote2(h,r['initial'],Setup(**r['cfg']),32,s)
            for row in r['steps'][c['index']:c['index']+c['d']['length']]:
                assert list(s)==row['s']
                s=wired(g,s,row,u)
        print(x,s[:16])
        quote2(h,r['initial'],Setup(**r['cfg']),32,s)
def wired(g,s,row,u):
    z=env().edge8(g,s,row['a'],u,s[123],row['frame'])
    return z[0]
def status():
    wall=[];dc=Counter()
    for f in (OUT/'coinsDEV').glob('*.gz'):
        v=get(f);dc['ok'if v['ok']else v['error'].split()[0]]+=1
        if v['ok']:
            dc['win']+=v.get('won',False)
            dc['reveal']+=any('law'in j for j in v['steps'])
    print(dc)
    for k,v in failures().items():print(k,v['error'][:80])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
