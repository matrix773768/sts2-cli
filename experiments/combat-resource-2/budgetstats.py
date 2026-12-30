
"""Measure actual and forced paired effects separately. All utility differences in U."""
from lockbudget import *
from collections import defaultdict
def contrast(b,a):
    return dict(du=b['u']-a['u'],dh=b['h']-a['h'],dw=b['win']-a['win'],drink=b['pot']-a['pot'],
        rescue=int(b['win']>a['win']),drop=int(b['win']<a['win']),both=int(a['win']and b['win']),
        loss=b['paid']-a['paid']if b['win']and a['win']else None)
def metric(data,field):
    vals=[x for x in data if x.get(field)!=None]
    if not vals:return None
    a=ci(units(vals,field));a.update(count=len(vals),worst=min(x[field]for x in vals),best=max(x[field]for x in vals))
    return a
def compare(data):
    return {k:metric(data,k)for k in ['du','dh','dw','drink','rescue','drop','loss']}
def average_rows(data):
    return {k:mean(a)if (a:=[r[k]for r in data if r[k]!=None])else None for k in data[0]}
def type_of(i,t,ok):
    if i is None:return 'none'
    if not t:return 'tie'
    return ('help'if t>0 else'hurt')+('_yes'if ok else '_no')
def roots(label='cold'):
    f=locked();scored=get('scored.gz');reread=get('read/'+label+'/score.gz')['rows']
    sty=f['styles'];reports=[];cols=[];comp=[];casebook=[]
    for g in scored['cases']:
        x=g['head'];r=g['r'];n=x.get('resource',{});name=g['id'];donor=r['i']
        data=reread[name];assert len(data)==f['columns']
        grouped={'A':[]}
        for k,z in enumerate(data):
            for j,result in z.items():
                a=z['A'];effect=contrast(result,a)
                por=None if a['por']==None or result['por']==None else U(result['por'])-U(a['por'])
                cols.append(dict(id=name,donor=donor,k=k,branch=j,hp=result['h'],won=result['win'],U=result['u'],paid=result['paid'],
                    pot=result['pot'],PORhp=result['por'],PORdiff=por,**effect,pre=result['before'],energy=result['energy'],
                    ref=result.get('refenergy'),spent=result['charged'],prefix=' '.join(result['prefix']),following=' '.join(result['next']),
                    ms=round(result['whole']/1e6,3)))
            grouped['A'].append(a)
        rawset=collect(g,'scored',f['columns'])
        for m in sty:
            j=g['index'].get(m);ok=m in g['ok'];row=describe(g,m,rawset)
            vals=[z[j if j else 'A']for z in data];grouped[m]=vals if ok else grouped['A']
            effects=[contrast(z,a)for z,a in zip(vals,grouped['A'])]
            forced=average_rows(effects)
            if j:
                assert forced['du']==row['t']
                assert rawset[j]['t']==[v['du']for v in effects]
                if row['p']is not None:assert row['p']==mean(U(z['por'])-U(a['por'])for z,a in zip(vals,grouped['A']))
                p=n['pool'][int(j)]
                if n['source']is not None:
                    q=n['pool'][n['source']]
                    row.update(shared_A=int(q['path'][0]==n['aa'][0]),same_event=int(q['event']==p['event']and q['target']==p['target']))
                    row['observed']=sum(b['energy']is not None and b['refenergy']is not None and b['energy']>b['refenergy']for b in vals)
                    row['used']=sum(b['energy']is not None and b['refenergy']is not None and b['energy']>b['refenergy']and b['charged']>b['refenergy']for b in vals)
                row['deltaPOR']=row['p']-row['discovery']if row['p']is not None else None
                row['deltaT']=row['t']-row['p']if row['p']is not None else None
                row['forced_hp']=forced['dh'];row['forced_wins']=forced['dw']
                row['post_changed']=sum(b['board']!=a['board']for b,a in zip(vals,grouped['A']))
                row['offered']=n['methods'][m]['short'].__len__()
            row['category']=type_of(j,row.get('t'),ok)
            row['trials']=len(data)
            reports.append(row)
        for a,b in [(m,'A')for m in sty]+[(sty[0],m)for m in sty[1:]]:
            items=[contrast(p,q)for p,q in zip(grouped[a],grouped[b])]
            comp.append(dict(id=name,donor=donor,method=a,base=b,**average_rows(items)))
            if b=='A':assert comp[-1]['du']==reports[-len(sty)+sty.index(a)]['real']
    pairs={}
    for a,b in sorted({(x['method'],x['base'])for x in comp}):
        subset=[x for x in comp if x['method']==a and x['base']==b]
        pairs[a+'-'+b]=compare(subset)
    out={}
    for m in sty:
        whole=[x for x in reports if x['method']==m];off=[x for x in whole if x['j']is not None]
        inside=[x for x in off if not x['covered']]
        out[m]=dict(categories=Counter(x['category']for x in whole),estimates={k:metric(whole,k)for k in
          ('discovery','confirm','p','t','deltaPOR','deltaT','real')},uncovered=metric(inside,'t'),
          strict=Counter(x['category']for x in inside),orig=sum(x['old']for x in off),same=sum(x['samelead']for x in off),
          nondelete=sum(x.get('deletion')==0 for x in off),whole=len(whole),offers=len(off),admit=sum(x['ok']for x in off))
    dump('ROOTS.csv',reports);dump('COLUMNS.csv',cols);dump('POLICY.csv',comp)
    info(save('roots.json',dict(arms=out,paired=pairs,rows=len(reports),columns=len(cols))))
def timing(label,rows,cfg):
    records=[]
    for i,r in enumerate(rows):
        a,b=[get(runpath(label,r['id'],inv))for inv in [False,True]]
        assert a['order']==order(i,cfg)==b['order'][::-1]
        for m in cfg:
            x=a['runs'][m];z=x['result']
            record=dict(id=r['id'],donor=r['i'],cell=r['cell'],method=m,hp=z['settled'],win=int(z['won']),u=U(z['settled']),
                paid=z['paid'],pot=z['drink'],order=a['order'].index(m),backend=z.get('backend','native'))
            for field,v in [('wall',[x['ns'],b['runs'][m]['ns']]),('cpu',[z['cpu'],b['runs'][m]['cpu']])]:
                for t,j in enumerate(v):record[field+str(t)]=j/1e6
                record[field]=mean(v)/1e6
            records.append(record)
        group={z['method']:z for z in records if z['id']==r['id']}
        for z in group.values():
            for field in ('wall','wall0','wall1'):
                z['P_'+field]=z[field]/group['P'][field]
            z['du']=z['u']-group['T']['u'];z['dh']=z['hp']-group['T']['hp']
    return records
def fights(label='cold'):
    f=locked();rows=f['native'];cfg=f['arms'];data=get(f'read/{label}/native.gz')['rows']
    tests=timing('full',rows,cfg);hard={r['id']for r in f['rows']}
    perf={};effects=[];trajectories=[];by={(x['id'],x['method']):x for x in tests}
    for r in rows:
        name=r['id'];d=data[name]
        for m,z in d.items():
            x=by[name,m]
            x.update(offers=z['offers'],accepts=len(z['changes']),primary=int(name in hard))
            assert z['h']==x['hp']and x['pot']==z['pot']and x['win']==z['win']and z['paid']==x['paid']
            assert z['u']==x['u']==x['hp']+46*x['win']
            for i,t in enumerate(z['changes']):
                trajectories.append(dict(id=name,method=m,number=i,step=t['at'],A=t['before'],B=t['chosen'],**t['actual']))
            if name in hard:
                for k in ['T','W','ordinary','X','P']:
                    if m==k:continue
                    effects.append(dict(id=name,donor=r['i'],method=m,base=k,**contrast(z,d[k])))
    for m in cfg:
        use=[x for x in tests if x['method']==m and x['primary']]
        perf[m]=dict(**{k:costs([x[k]for x in use])for k in ['wall','wall0','wall1','cpu','P_wall']},
          wins=sum(x['win']for x in use),hp=mean(x['hp']for x in use),potion=sum(x['pot']for x in use),
          bought=sum(x['accepts']for x in use),offers=sum(x['offers']for x in use),
          single=max(max(x['P_wall0'],x['P_wall1'])for x in use),
          worstP=max(use,key=lambda x:x['P_wall'])['id'])
    diffs={m+'-'+k:compare([x for x in effects if x['method']==m and x['base']==k])for m,k in sorted({(x['method'],x['base'])for x in effects})}
    dump('PACE.csv',timing('pace',*settings('pace')))
    dump('NATIVE.csv',tests);dump('EFFECTS.csv',effects)
    if trajectories:dump('CHANGES.csv',trajectories)
    info(save('fights.json',dict(perf=perf,paired=diffs,n=len(tests),changes=len(trajectories))))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
