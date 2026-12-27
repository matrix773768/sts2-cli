"""Logical menu work on the locked solo stratum. No telemetry in speed tests."""
from main_tree import *
ARMS_M=['G1','D1','W0','W15','C640','E2']
K='role state passes inventory cache nodes edges hits cut boundary first first_edges wins stored unique distinct eligible queue keep'.split()
def command(h,r,a,salt):
    if a in ('E2','G1'):return send(h,'battle',r,oldarm(a),12,24,salt)
    if a in ('W0','W15'):return partial(h,r,a,salt,cmd='forest')
    return send(h,'forest',r,*exact_args(a),0,salt,0)
def equal(z,b,a,shared):
    assert z['B'][0]==[b['paid'],b['won'],b['last']]
    for x,y in zip(z['D'],b['steps'],strict=True):
        if a in ['G1','E2']:
            u,v=unpack(x),unpack(y)
            bad={'gen','filter','score','neural'}|({'edges','total','trunc','alltrunc','hits'} if shared else set())
            assert all(u[k]==v[k] for k in u if k not in bad),(u,v)
        else:
            assert x[:10]==y[:10] and x[18:len(y)]==y[18:] and (shared or x[16:18]==y[16:18]),(x,y)
@contextmanager
def pair(prefix):
    with service(prefix+'Tree') as tr,service(prefix+'Old') as old:yield {a:old if a in ('G1','E2') else tr for a in ARMS_M}
def profile(label):
    cfg=checkplan()
    folder=OUT/label;folder.mkdir(exist_ok=True)
    rows=roster() if label=='menus' else pilot()[:1]
    def work(k):
        with pair('probe') as hosts:
            for i,r in list(enumerate(rows))[k::7]:
                rank=r['rank']
                before=group(r,0) if label=='menus' else None
                salt=number('complete-outer',r['key'],0) if before else number('scout-tree',r['key'])
                for a in ARMS_M:
                    f=f'{label}/{rank}-{a}.gz'
                    if (OUT/f).exists():continue
                    z=command(hosts[a],r,a,salt)
                    old=before[a] if before else get(('pilot/' if a in ['G1','E2'] else 'scout/')+rank+'-'+a+'.gz') if a not in ['W0','W15'] else None
                    if old:equal(z,old,a,False)
                    assert z['K'] and all(len(v)==len(K) and v[2]*v[10]==v[5] and v[2]*v[11]==v[6] for v in z['K'])
                    if label!='menus':print(a,len(z['K']),z['K'][:1],flush=True)
                    save(f,z)
                if i%3==0:print('menus',i,rank,flush=True)
    with ThreadPoolExecutor(7) as run:list(run.map(work,range(min(7,len(rows)))))
def test():
    with pair('share') as hosts:
        for r in pilot()[:5]:
            for a in ARMS_M:
                salt=number('scout-tree',r['key'])
                z=command(hosts[a],r,a,salt)
                if a not in ['W0','W15']:
                    old=get(('pilot/' if a in ['G1','E2'] else 'scout/')+r['rank']+'-'+a+'.gz')
                    equal(z,old,a,True)
                if a not in ('G1','E2'):
                    v=partial(hosts[a],r,a) if a.startswith('W') else branch(hosts[a],r,a)
                    if a=='C640':continue
                    m=get(('ncheck/' if a.startswith('W') else 'survey/')+r['rank']+'-'+a+'.gz')
                    assert v['F']==m['F'] and v['O']==m['O']
            print('unchanged',r['rank'])
if __name__=='__main__':
    for action in sys.argv[1:]:test() if action=='test' else profile(action)
