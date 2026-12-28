"""Paired tables. Never count a ticket or training seed as an extra world."""
from repair3 import *
import numpy as np, statistics as st,math
from functools import lru_cache
from itertools import groupby
@lru_cache(None)
def resample(n):
    return np.random.default_rng(20261228).integers(n,size=(10000,n),dtype='int16')
def agg(pairs):
    if not pairs:return dict(n=0)
    xs=np.array(pairs,dtype=float)
    n=len(xs);hi=int(np.argmax(abs(xs)));y=xs[resample(n)].mean(axis=1)
    lo,upper=np.sort(y)[[249,9749]]
    return dict(n=n,mean=float(xs.mean()),low=float(lo),high=float(upper),minus=int(sum(xs<0)),tie=int(sum(xs==0)),plus=int(sum(xs>0)),
                trimmed=float((xs.sum()-xs[hi])/(n-1))if n>1 else None,max_abs=hi,minimum=float(min(xs)),maximum=float(max(xs)))
def lines():
    data=get('roster.gz')['data']
    for group in release.GROUPS:
        for i,r in enumerate(data[group]):
            f=get(stored(group,i))
            for j in range(4):
                v=merged(group,i,j)
                assert v['entry']==r['entry']
                key=dict(group=group,index=i,ticket=j,world=r['master'],entry=r['entry'],enemy=r['enc'],used5=int(r['used5']))
                yield key,v,f
def hp(v):return v['settled']
def total(v):return v['loss']
def ms(v):return v['clock']['wall']/1e6
def cpu(v):return v['clock']['cpu']/1e6
def drink(v):return v['drink']
def winner(v):return int(not v['death'])
def whole(v):
    return all(d.get('complete',False)for d in v.get('decisions',[])) and bool(v.get('decisions'))
def find(v,k):
    key=v['alias'][k]if len(k)==2 else k
    return v['results'][key]if key in v['results']else v['suffix'][key]
def clustered(rows,metric):
    vs=defaultdict(lambda:defaultdict(list))
    for k,item in rows:
        m=metric(item)
        if m is not None:vs[k['world']][k['entry']].append(m)
    return {w:st.fmean(st.fmean(q)for q in entries.values())for w,entries in vs.items()}
def stats(stash,worlds,label,old,new,rows):
    records=[]
    for k,v,_ in rows:
        a,b=find(v,old),find(v,new)
        assert not a.get('error')and not b.get('error')
        rec=dict(hp=hp(b)-hp(a),paid=total(a)-total(b)if winner(a)*winner(b)else None,win=winner(b)-winner(a),drug=drink(b)-drink(a))
        records.append((k,rec))
    table0={q:clustered(records,lambda t:t[q])for q in rec}
    common=sum(x['paid']is not None for k,x in records)
    worst=min(records,key=lambda x:x[1]['hp'])
    q=dict(panel=label,old=old,new=new,conditions=len(records),common=common,saves=sum(x['win']>0 for _,x in records),lost=sum(x['win']<0 for _,x in records),
          worst=worst[1]['hp'],location=f"{worst[0]['group']}-{worst[0]['index']}-{worst[0]['ticket']}")
    for name,vs in table0.items():
        m=agg(list(vs.values()))
        if vs:
            m['max_abs']=list(vs)[m['max_abs']]
            m['bottom']=min(vs,key=vs.get)
        q.update({name+'_'+k:v for k,v in m.items()})
    stash.append(q)
    for w in table0['hp']:worlds.append(dict(panel=label,old=old,new=new,world=w,**{k:d.get(w)for k,d in table0.items()}))
def perf(tag,rows,a):
    e=[v['results']['E']for k,v,_ in rows]
    z=[v['results'][a]for k,v,_ in rows]
    p=[v['results']['P']for k,v,_ in rows]
    ids=[f"{k['group']}-{k['index']}-{k['ticket']}" for k,_,_ in rows]
    ratio=[ms(u)/ms(v)for u,v in zip(z,p,strict=True)]
    out=dict(panel=tag,arm=a,n=len(z),wins=sum(map(winner,z)),settled=st.fmean(map(hp,z)),paid=st.fmean(map(total,z)),drug=st.fmean(map(drink,z)),bottles=sum(map(drink,z)))
    for func in (ms,cpu):
        t=list(map(func,z));m=max(t)
        out.update({func.__name__+'_'+k:y for k,y in dict(mean=st.fmean(t),p50=st.median(t),p95=float(np.quantile(t,.95)),max=m,slow=ids[t.index(m)]).items()})
    return dict(out,ratioE=sum(map(ms,z))/sum(map(ms,e)),maxP=max(ratio),maxP_id=ids[ratio.index(max(ratio))],over=sum(t>20 for t in ratio))
def coverage(tag,rows,a):
    z=[v['results'][a]for k,v,_ in rows]
    roots=[q for u in z for q in u['decisions']];ok=[q for q in roots if q['complete']]
    broken=[q for q in roots if not q['complete']]
    cnt=Counter()
    for q in ok:cnt.update(q['count'])
    return dict(panel=tag,arm=a,games=len(z),whole=sum(map(whole,z)),roots=len(roots),closed=len(ok),used=sum(q['rows']>0 for q in ok),
        purely_terminal=sum(q['rows']==0 for q in ok),retained=sum(q['n']for q in ok),attempted=sum(q['n']for q in roots),unknown=sum(q['n']for q in broken),
        C=cnt['C'],terminal=cnt['terminal'],quotes=sum(q['rows']for q in ok),negative=sum(q['negative']for q in ok),
        c_mass=sum(sum(m[0]for m in q['mass'])/q['n']for q in ok)/len(ok),
        chance=sum(any(s in q['count']for s in ('draw','intent','integer'))for q in ok),
        draw=sum('draw'in q['count']for q in ok),draw_attempt=sum('draw'in q['count']for q in roots),
        select=cnt['reselect'],reselect_roots=sum('reselect'in q['count']for q in ok),
        attempts=sum(q['count'].get('steps',0)for q in roots),
        projected_ms=sum(q.get('gen',0)for q in ok)/1e6,quote_ms=sum(q.get('quote',0)for q in ok)/1e6,
        retries_ms=sum(q['ns']+q['fallback']for q in broken)/1e6,
        fallbacks=len(broken),why=dict(Counter(q['reason'].split(':')[0]for q in broken)))
def index(allrows):
    small=[];discrep=[];fixed=[];moves=[];ch=[];mass=[];sensitive=[]
    for k,v,f in allrows:
        if k['ticket']==0:
            for arm in ['E','M']:
                vals=f['alloc'+arm]
                left=min(vals,key=lambda z:z[4])[0]
                right=f[arm]['ix'];extra=min(vals,key=lambda z:z[7])[0]
                for z in vals:
                    fixed.append(dict(**k,arm=arm,ix=z[0],path=' '.join(map(str,unpackword(z[1],z[2]))),paid=z[3],prior=z[4]/1e9,post=z[5]/1e9,
                        crossPrior=z[6]/1e9,crossPost=z[7]/1e9,open=z[8],first=z[9],cost=z[10],added=z[11],D2=z[12]/1e12,D3=z[13]/1e12,
                        prior_best=int(z[0]==left),final=int(z[0]==right),reprice_best=int(z[0]==extra)))
            z=f['B']
            b=f['book']
            item=dict(**k,n=len(b),E=f['E']['ix'],M=f['M']['ix'],m=f['m']['ix'],A=int(f['A']['complete']),B=int(z['complete']),H=int(f['H']['complete'])if 'H'in f else None,
                      C=z['ix'][0]if z['complete']else None,U=z['ix'][1]if z['complete']else None,u=z['ix'][2]if z['complete']else None,
                      same=int(len(b)==f['E']['n']==f['M']['n']),extrasE=f['E']['n']-len(b),extrasM=f['M']['n']-len(b))
            item.update({a+'path':' '.join(map(str,d))for a,d in f['paths'].items()})
            sensitive.append(item)
        for a,y in v['results'].items():
            small.append(dict(**k,arm=a,hp=hp(y),paid=total(y),drug=drink(y),win=winner(y),wall=ms(y),cpu=cpu(y),ratio=ms(y)/ms(v['results']['P']),
                decisions=len(y.get('decisions',[])),pure=int(whole(y)),steps=len(y['tape'])))
            if a in ['B','A','H','U']:
                for i,q in enumerate(y['decisions']):
                    row=dict(**k,arm=a,round=q['turn'],ix=i,at=q['at'],played=' '.join(map(str,q['path'])),n=q['n'],closed=int(q['complete']),
                        reason=q.get('reason',''),life=q['life'],chosen=q.get('chosen'),trial=q['count'].get('steps',0),ms=q['pick']/1e6,negative=q.get('negative'),**q['count'])
                    moves.append(row)
                    if q['complete']:
                        for j,((x,d),opt)in enumerate(zip(q['mass'],q['menu'],strict=True)):
                            mass.append([k['group'],k['index'],k['ticket'],a,i,j,opt['path'],x,d,0,0,*[v0[j]for v0 in q['score']],int(j==q['chosen'])])
                    else:
                        for j in range(q['n']):mass.append([k['group'],k['index'],k['ticket'],a,i,j,None,0,0,0,1,None,None,None,0])
        b,e=[v['results'][a]for a in 'BE']
        q0=e['decisions'][0];z=b['decisions'][0];di=-1
        for j,(q,l)in enumerate(zip(b['decisions'],e['decisions'])):
            if q['path']!=l['path']:di=j;break
        m=dict(**k,first=int(q0['path']!=z['path']),div=di,via='same'if di==-1 else 'C'if q['complete']else'M50',
            at=None if di==-1 else q['at'],turn=None if di==-1 else q['turn'],gain=hp(b)-hp(e),saved=total(e)-total(b),drinks=drink(b)-drink(e),pure=int(whole(b)))
        for key in v['alias']:m[key]=hp(find(v,key))
        if di==-1:assert b['tape']==e['tape']
        ch.append(m)
        if not winner(b)*winner(e) or m['gain']!=m['saved']:
            discrep.append(dict(**m,Ehp=hp(e),Bhp=hp(b),start=b['entry'],Epaid=total(e),Bpaid=total(b),
                Erec=hp(e)-b['entry']+total(e),Brec=hp(b)-b['entry']+total(b),Ewin=winner(e),Bwin=winner(b)))
    for name,rows in [('GAMES',small),('ROOTS',moves),('SWITCH',ch),('RECOVERY',discrep),('FROZEN',sensitive),('ALLOCATION',fixed)]:
        table(name+'.csv',rows)
    save(DOC/'MASS.json.gz',dict(columns='group i ticket arm decision candidate path C terminal approximate uncommitted J-B negU51 negU173 chosen'.split(),data=mass))
def reports():
    check();allrows=list(lines());assert len(allrows)==448
    primary=[t for t in allrows if t[0]['group']!='weak']
    weak=[t for t in allrows if t[0]['group']=='weak']
    out=[];worlds=[];cost=[];covers=[]
    def show(label,rows,arms,tests):
        for a in arms:
            cost.append(perf(label,rows,a))
            if a in 'BAUH':covers.append(coverage(label,rows,a))
        for a,b in tests:stats(out,worlds,label,a,b,rows)
    for label,rows in [('Normal',primary),('transfer',primary[:256]),('review',primary[256:]),('Weak',weak),
            ('not-selected5',[z for z in primary if not z[0]['used5']]),('selected5',[z for z in primary if z[0]['used5']])]:
        show(label,rows,'PEBM',['EB','MB','PB','EM'])
    original=primary[::4]
    show('original',original,'PEBMArU',['EB','MB','PB','rB','rE','AB','MA','UB','MU','EA','EU'])
    show('weak0',weak[::4],'EBAUr',['EB','AB','UB','rB'])
    show('high',original[64:],'PBHEMmUAr',['EH','BH','EB','mM','UB','AH'])
    for label,rows in [('first',primary),('changed',[z for z in primary if z[2]['paths']['B']!=z[2]['paths']['E']]),
            ('closed',[z for z in primary if z[2]['B']['complete']]),('allPure',[z for z in primary if whole(z[1]['results']['B'])])]:
        for a,b in [('EE','BE'),('EE','EB'),('EE','BB'),('BE','BB'),('EB','BB'),('UE','BE'),('EE','ME'),('AE','BE')]:
            stats(out,worlds,label,a,b,rows)
    for a,b in [('EE','HE'),('BE','HE'),('VE','HE')]:stats(out,worlds,'high-first',a,b,original[64:])
    for name,ls in [('PAIRS',out),('WORLD',worlds),('COST',cost),('COVERAGE',covers)]:table(name+'.csv',ls)
    index(allrows)
    print('written',len(out),len(worlds),len(cost))
if __name__=='__main__':reports()
