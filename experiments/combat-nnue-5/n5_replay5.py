"""Independent physical replay in the unchanged G3 binary and old v35p control.
The reader never calls the new planner, its tap, or the result aggregator.
"""
from env5 import *
def inspect():
    guard()
    sys.path.insert(1,str(HOME.parent/'combat-solve-8'))
    import gates8
    old=Z/'v35p/full.exe'
    assert digest(old)==get(Z/'closed.json')['private']['v35p/full.exe'][1]
    lab=gates8.Probe('g3');c=Counter();order=hashlib.sha256()
    try:
        for role in ['transfer','review']:
            plan=get(role+'/selection.gz')
            for k,r in enumerate(plan['real']):
                e=get(f'{role}/real/{k}.gz');act=r['act']
                if 'error'in e:
                    assert e['error']=='rule';c[f'blocked{act}']+=1;continue
                pre=(get(f"prefix/{r['i']}.gz")['actions']+get(f"arrival/arrive/{r['i']}.gz")['ext'])[:r['off']]
                assert pre==e['q']['actions'] and r['world']==e['q']['seed']
                for name,res in e['runs'][0].items():
                    if 'error'in res:c['failed']+=1;continue
                    seq=[a for a,b in res['steps']]
                    path=lab(seed=r['world'],prefix=pre,init=True,actions=seq)
                    assert len(path)==1+len(seq) and path[0]['board']==e['entry']['board']
                    assert path[0]['enc'][0]==r['enc'] and path[0]['board']['hp']==r['hp']
                    assert path[-1]['settled']==res['hp'] and (res['hp']<=0)==res['death']
                    assert [x for q in path[1:]for x in q['paid']]==res['events']
                    assert sum(v['detail'][a].startswith('DrinkPotion') for v,a in zip(path,seq))==res['pots']
                    for v,(a,b)in zip(path[1:],res['steps'],strict=True):
                        assert a==v['index'] and b==sum(max(0,x-y)for x,y in v['paid'])
                    assert sum(b for a,b in res['steps'])==res['loss']
                    order.update(raw([name,seq,path[-1],res['events']]))
                    c[f'fights{act}']+=1;c['steps']+=len(seq);c['death']+=int(res['death'])
                for group in e['runs']:
                    for name,res in group.items():
                        if 'error'in res:continue
                        for at,best,prices in res['trace']:
                            def score(t):
                                return t[1]+t[2]+128*t[3]
                            assert abs(min(map(score,prices))-score(prices[best]))<.0001
                            assert res['steps'][at][0]==prices[best][0]
                            for a,b,u,d,z in prices:
                                assert 0<=d<=1 and u>=0 and b>=0
                                if z in ('win','dead'):assert u==0 and int(z=='dead')==d
                                c[z]+=1
            print(role,c,flush=True)
            commands=[];expected=[]
            for i,r in enumerate(plan['normal']+plan['weak']):
                if i%8:continue
                e=get(f'{role}/plays/{i}-0.gz');x=e['runs']['E']
                cmd=['grove',*r['code'],*r['state'],40,3,7,4,58000,0,60000,0,e['ticket'],0]
                commands.append((' '.join(map(str,cmd))+'\n').encode())
                expected.append(x['B'][0][:3])
            p=subprocess.run([old,G1],input=b''.join(commands),stdout=-1,stderr=-1,check=True)
            records=[list(map(int,a.split()[1:]))for a in p.stdout.splitlines()if a.startswith(b'B ')]
            assert records==expected
            c['v35p']+=len(records)
    finally:lab.close()
    result=dict(physical=c,sha=order.hexdigest())
    save('review-replay.json',result)
    print(result)
if __name__=='__main__':inspect()
