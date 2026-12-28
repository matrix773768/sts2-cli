"""Native divergence localization at last conclusive frame of an interrupted trial."""
from south2 import *
def one(w,r,u,v):
    q=v['steps'][-1];s=tuple(q['s']);a=q['a'];nf=q['frame'];b=nf['board']
    g=admit(r['frame']|v['facts'])
    print('prior',g.names, [(c['kind'],c['damage'],c['cost_modifiers'])for c in v['steps'][-2]['frame']['board']['hand']],s[:7],s[20:30],s[136:141])
    print('goal',[(c['kind'],c['damage'],c['cost_modifiers'])for c in b['hand']],b['hp'],b['energy'],b['block'],[(e['hp'],e['powers'])for e in b['enemies']],b['powers'])
    paid,n,m,d,opts=u.step(g,s,a)
    print('move',a,paid,n,m,d,len(opts))
    for weight,y in opts[:2]:
        print('delta',[(j,x,z)for j,(x,z)in enumerate(zip(s,y))if x!=z])
        try:w.project8(g,y,b)
        except Exception:print(traceback.format_exc()[-790:])
def probe(keys='49_6-Leaf,60_6-Tree',tag='v50',dst='south'):
    w=setup_late();fam=fresh(AREA)
    with observe(tag)as u:
        for x in keys.split(','):
            print(x)
            one(w,fam[x.split('-')[0]],u,get(dst+'/'+x+'.gz'))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
