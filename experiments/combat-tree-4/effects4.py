"""Descriptive cross-tabs, paired first-ticket switches and manifest checks. No model selection."""
from match4 import *
import numpy as np
def run():
    x=lock()
    d=get('selection.json')['rows'][0]['stats'];out=[]
    for a in ['M',*ARMS]:
        g,h=[d[a+str(s)]for s in SEEDS]
        out.append(dict(model=a,paid51=g['paid'],paid173=h['paid'],paid=(g['paid']+h['paid'])/2,ms=(g['wall']+h['wall'])/2,cpu=(g['cpu']+h['cpu'])/2,
            steps=get(f'weights/a{a}51/meta.json')['steps']if a!='M'else 0,train_s=sum(get(f'weights/a{a}{z}/meta.json')['elapsed']for z in SEEDS)if a!='M'else 0))
    table('DEV.csv',out)
    effects=[];checks=Counter();cold={}
    for lab in ('test','weak'):
        groups=defaultdict(list);observed={};colds=set()
        for i,r in enumerate(group(lab)):
            z=get(f'{lab}-pre/{i}.gz')['z'];tickets=[get(f'{lab}/{4*i+k}.gz')for k in range(4)]
            for row in tickets:
                colds.add(row['start'])
                for a,v in row['games'].items():
                    for t in v['T']:
                        state=(i,a,t[25])
                        rec=t[1:11]
                        if state in observed:
                            assert rec==observed[state];checks['same_state']+=1
                        observed[state]=rec
                        checks['decisions']+=1;checks[f'miss{t[9]}']+=1
                        checks['rollbacks']+=t[24]
                    assert v['B'][0][1]
                checks['legacy_different']+=int(tape(row['games']['G'])!=tape(row['games']['Glegacy']))
            for k,seed in enumerate(SEEDS):
                d=z['normal'][k]
                before=key(z['d']['z'])!=key(d['d']['z']);after=key(z['h']['z'])!=key(d['q']['z'])
                a='S'+str(seed)
                cells={'always_same':not before and not after,'resolved':before and not after,'persist':before and after,'created':not before and after,'all':True}
                for stage,yes in cells.items():
                    if not yes:continue
                    games=[r0['games']for r0 in tickets]
                    p={b:mean(v[b]['B'][0][0]for v in games)for b in games[0]}
                    g=p['E58']-p[a];s=str(seed)
                    h=games[0]['E58']['B'][0][0];u=games[0][a]['B'][0][0]
                    if after:
                        v=tickets[0]['grid'][a]
                        es,se=[v[b]['B'][0][0]for b in ('es','se')]
                    else:es=u;se=h
                    groups[stage].append(dict(E_S=g,M_S=p['M50'+s]-p[a],F_S=p['Ftree'+s]-p[a],G_D=p['G']-p['D'+s],M_D=p['M0'+s]-p['D'+s],
                        first=(h-se+es-u)*.5,suffix=(h-es+se-u)*.5,severe=int(g< -5)))
        for k,v in groups.items():
            effects.append(dict(group=lab,category=k,n=len(v),**{a:mean(t[a]for t in v)for a in v[0]},positive=sum(t['E_S']>0 for t in v),negative=sum(t['E_S']<0 for t in v)))
        cold[lab]=sorted(colds)
    print(effects[:5],checks,cold)
    table('EFFECTS.csv',effects)
    save('checks/observation.json',dict(count=checks,cold=cold))
    for i,r in enumerate(group('native')):
        z=get(f'native/{i}.gz')['games']
        assert all(z[a]['clock']['wall']/z['P']['clock']['wall']<=20 for a in ['S51','S173'])
    assets=[]
    for root in [B,H]:
        ix=get(root/'closed.json')['private']
        names=['native/live1/nnue5.exe','cold/cpu1/cold.exe','math/net3/serve.exe','weights/a51/model.bin','weights/a173/model.bin','origin.json','native-registry.gz']if root==B else ['native/n1/host.exe','roster.gz','case1/key-45.gz']+[f'case1/45-{i}.gz'for i in range(16)]
        for f in names:
            assert digest(root/f)==ix[f][1]
            assets.append([str((root/f).relative_to(LOG)),ix[f][1]])
    save('checks/readers.json',assets)
if __name__=='__main__':run()
