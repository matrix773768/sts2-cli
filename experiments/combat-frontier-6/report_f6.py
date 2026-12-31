"""Separate cost and efficacy. Repeated runs never add donors."""
from lab_f6 import *
import random
def costs(x):
    w=x['world'];ls=w['search_log'];us=[l.get('f6',{})for l in ls]
    def inc(k):return sum(int(q.get(k,0))for q in us)
    def sumstats(k):return sum(l['stats'][k]for l in ls)
    evidence=[r for q in us for a in q.get('price',{}).get('evidence',[])for r in a]
    p=w['por'];heads=p['cHead']
    log=x['result']
    t=log['native_profile']
    return dict(roots=len(ls),edges=sumstats('steps'),complete=sum(l['count']for l in ls),budget=sumstats('budget_frontiers'),
        changed=sum(bool(q.get('pick'))for q in us),menuRPC=sum('offer'in q for q in us),scoreRPC=sum('price'in q for q in us),
        conditions=len(evidence),trialTransitions=sum(r.get('spent',0)for r in evidence),late=sum(r.get('c')!=None and r.get('terminal')!=None for r in evidence),
        copies=len(evidence),extraC=sum(q.get('price',{}).get('cCount',0)for q in us),menu_ms=inc('menu_ns')/1e6,
        trial_ms=inc('sample_ns')/1e6,price_ms=inc('price_ns')/1e6,legacyC=sum(v for k,v in heads.items()if k.endswith('/batch')),
        legacyRPC=sum(v for k,v in heads.items()if k.endswith('/calls')),
        binding_ms=t['binding_ns']/1e6,physics_ms=t['physics_ns']/1e6,oldSamples_ms=t['sample_ns']/1e6,
        snapshot_ms=t['snapshot_ns']/1e6,wire_ms=(t['query_serial_ns']+t['query_write_ns']+t['key_pipe_ns'])/1e6,
        graphClone_ms=sum(v[1][1]for v in p['roots'])/1e6,
        wall=x['wall'])
def quant(seq,p):
    s=sorted(seq);x=(len(s)-1)*p;i=int(x);return s[i]+(x-i)*(s[min(i+1,len(s)-1)]-s[i])
def pair(values,group,key,base='C'):
    by=defaultdict(list)
    for r in values:by[r['donor']].append(r)
    gen=random.Random(683721)
    diffs=[[len(v),sum(r[key+'hp']-r[base+'hp'] for r in v),sum(r[key+'win']-r[base+'win']for r in v)]for v in by.values()]
    hp=[];win=[]
    for _ in range(10000):
        n,h,w=map(sum,zip(*gen.choices(diffs,k=len(diffs))))
        hp.append(h/n);win.append(w/n)
    a=[r[key+'hp']-r[base+'hp']for r in values]
    b=[r[key+'win']-r[base+'win']for r in values]
    return dict(group=group,arm=key,vs=base,n=len(values),donors=len(by),
        wins=sum(r[key+'win']for r in values),rescues=b.count(1),lost=b.count(-1),lowWin=quant(win,.025),highWin=quant(win,.975),
        mean=st.mean(r[key+'hp']for r in values),delta=st.mean(a),low=quant(hp,.025),high=quant(hp,.975),
        plus=sum(x>0 for x in a),minus=sum(x<0 for x in a),worst=min(a),worstId=values[a.index(min(a))]['id'],best=max(a),bestId=values[a.index(max(a))]['id'],
        drink=sum(r[key+'drink']for r in values),discard=sum(r[key+'discard']for r in values))
def main(write,tree):
    modes='CANLW'+('T'if tree else '')
    group=get(D/'FROZEN.json')['plan'];scores=[];tim=[];changes=[]
    for ix,r in enumerate(group['ids']):
        id=r['id'];out=dict(id=id,cell=r['cell'],donor=r['donor'],first=int(ix<group['first']),hard=int(r['cell'][1:]in ('Elite','Boss')))
        for m in modes:
            z=get(W/'test'/m/(id+'.gz'))
            if m=='T':
                a=z['control'];hp,won,used,lost=[a[k]for k in ('settled','won','drink','discard')]
                out['Tbackend']=a['backend'];out['Tseconds']=a['whole']/1e9
            else:
                w=z['result']['world'];summary=w['settled'][0];hp=summary['hp'];won=summary['win']
                acts=[s for _,_,s in summary['actions']]
                used=sum(v.startswith('DrinkPotion')for v in acts);lost=sum(v.startswith('DiscardPotion')for v in acts)
                for folder in ('test','cold'):
                    f=W/folder/m/(id+'.gz')
                    if f.exists():tim.append(dict(id=id,cell=r['cell'],arm=m,passName=folder,**costs(get(f)['result'])))
                if m=='N':
                    for l in w['search_log']:
                        d=l['f6'];k=d.get('pick',0)
                        if k:
                            p=d['price'];o=d['offer'];j=l['step'];s=d['commit']
                            changes.append(dict(id=id,j=j,kind=o['kinds'][k],fromPath='.'.join(map(str,o['words'][0])),toPath='.'.join(map(str,s)),
                              quote=p['values'][0],selected=p['values'][k],act=' | '.join(acts[j:j+len(s)]),nextStep=j+len(s)))
            for k,v in zip(('hp','win','drink','discard'),(hp,int(won),used,lost)):out[m+k]=v
        scores.append(out)
    rows=[]
    for g in ['all','hard','regular','core']+CELLS:
        q=[r for r in scores if g=='all'or g=='hard'and r['hard']or g=='regular'and not r['hard']or g=='core'and r['first']or g==r['cell']]
        for a,b in [(m,'C')for m in modes]+([('N','A'),('N','W'),('N','L')]+([('N','T')]if tree else [])if g not in CELLS else []):
            v=pair(q,g,a,b)
            rows.append(v)
            if g in ('all','hard','regular')and b=='C':
                print(g,a,v['wins'],v['rescues'],v['lost'],*(round(v[k],3)for k in ('mean','delta','low','high')),v['worst'],v['drink'])
    bench=[]
    for scope in ('test','cold','both'):
        for m in 'CANLW':
            t=[v for v in tim if v['arm']==m and scope in ('both',v['passName'])]
            c=[v for v in tim if v['arm']=='C'and scope in ('both',v['passName'])]
            if not t:continue
            ratios=[a['wall']/b['wall']for a,b in zip(t,c,strict=True)]
            a,b=[sum(v['wall']for v in seq)for seq in (t,c)]
            bench.append(dict(scope=scope,mode=m,count=len(t),wall=a,ratio=a/b,median=st.median(ratios),p95=quant(ratios,.95),
                maximum=max(ratios),worst=t[ratios.index(max(ratios))]['id'],above20=sum(r>20 for r in ratios)))
            print(scope,m,round(a,2),round(a/b,3),round(max(ratios),2))
    print('edits',Counter(r['kind']for r in changes))
    if write:
        assert len(tim)==550 and tree
        table('MATCH',scores);table('TIMING',tim);table('BENCH',bench);table('EFFECT',rows);table('CHANGES',changes)
if __name__=='__main__':main('write'in sys.argv,'tree'in sys.argv)
