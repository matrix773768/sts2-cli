"""Finite-HP matched laboratory battles. Scores apply to every frozen assignment."""
from a1verify import *
from app_report import np,B,ci
from duotest import hold,allpairs
from fresh import nb
from statistics import mean
comparisons=[('D21','T'),('D21','P'),('D21','M21'),('T','P')]
methods=('P','T','D21','M21')
def historic(i,a):
    p=W/f'duoreal-{i}-{a}.gz';meta=read(p.with_suffix('.check'))
    assert digest(p)==meta['sha']
    u=orjson.loads(gzip.open(p).read());assert meta['n']==len(u)
    out=[]
    t={x['master']:x['t']for x in readworld((i,a))}
    for g in u:
        s=g['master'];x=t[s]
        rec=dict(i=i,a=a,z=-1,n=g['seed'],master=s,root=g['root'],t_ns=x['e58_ns']+x['gate_ns'])
        for arm in g['rows']:
            m=arm['m'];assert m in methods
            for k in ('win','hp','loss'):rec[m+'_'+k]=arm[k]
            rec[m+'_segments']=len(arm['log']);rec[m+'_steps']=len(arm['tape'])
        out.append(rec)
    return out
def recent(i,a,pl,end):
    out=[]
    for z in range(end):
        p,d=names(z,i,a)
        meta=read(d)
        assert meta['sha']==digest(p)and meta['inputs']==[digest(tag(c,z,i,a))for c in 'TDP']
        for (s,n),r in zip(tickets(pl,i,a,z),rows(p),strict=True):
            y={k:float(t)if k=='p_sec'else int(t)if k!='root'else t for k,t in r.items()}
            assert (s,n)==(y['master'],y['n'])and (z,i,a)==(y['z'],y['i'],y['a'])
            out.append(y)
    assert len(out)==span*end
    return out
def percent(v):
    l,h=ci(v[1:]);return float(v[0]),l,h
def combine(historical=True,end=nb):
    ready();pl=load()
    todo=grid4 if historical else allpairs
    stem='OP4-LIVE'if historical else 'A1'
    if not historical and end!=nb:assert end in (1,3,6,9) and now()>'2026-12-30T23:50:00'
    info={};vectors={};clusters={};slots={};cells=[]
    for i in (7,8):
        ids=None
        for h,a in todo:
            if i!=h:continue
            u=historic(i,a) if historical else recent(i,a,pl,end)
            seq=sorted(u,key=lambda x:x['master'])
            index=[t['master']for t in seq]
            if ids==None:
                ids=index;n=len(ids);clusters[i]=ids
                assert n==len(set(ids))
                rng=np.random.default_rng((617461 if not historical else 581734)+i)
                b=rng.multinomial(n,np.ones(n)/n,size=B)/n
                b=np.concatenate((np.full((1,n),1/n),b))
            assert index==ids
            info[i,a]=seq
            for m in methods:
                vec=lambda k:np.array([t[m+'_'+k]for t in seq])
                life=vec('hp');win=vec('win');loss=vec('loss')
                assert np.all(win==(life>0))and np.all(70*win-loss*win==life)
                assert np.all(loss[win==0]==64)
                vectors[i,a,m]=np.stack([b@col for col in [life,win,loss]])
                slots[i,a,m]=np.stack([life,win,loss])
                rec=dict(i=i,a=a,transfer=int((i,a)in hold),arm=m,n=n,hp=float(np.mean(life)),won=sum(win),paid=float(np.mean(loss)),
                    steps=sum(vec('steps')),segments=sum(vec('segments')),meanT_ms=mean(t['t_ns']for t in seq)/1e6,
                    P_ms=mean(t['p_sec']for t in seq)*1e3 if not historical else '')
                cells.append(rec)
    assert len({r['n']for u in info.values()for r in u})==sum(map(len,info.values()))
    assert not set(clusters[7])&set(clusters[8])
    save(D/f'{stem}-CELLS.csv',cells)
    summary=[];cell_deltas=[];extremes=[]
    for m,r in comparisons:
        for i,a in todo:
            d,net,loss=vectors[i,a,m]-vectors[i,a,r]
            rec=dict(i=i,a=a,test=m,control=r,n=len(info[i,a]),transfer=int((i,a)in hold))
            for k,x in [('delta',d),('win_rate',net),('paid_delta',loss)]:rec[k],rec[k+'_lo'],rec[k+'_hi']=percent(x)
            raw=slots[i,a,m]-slots[i,a,r]
            rec.update(rescue=int(sum(raw[1]>0)),lost=int(sum(raw[1]<0)),better=int(sum(raw[0]>0)),worse=int(sum(raw[0]<0)),
                best=int(max(raw[0])),worst=int(min(raw[0])))
            cell_deltas.append(rec)
        for grp,sub in [('all',todo),('7',[k for k in todo if k[0]==7]),('8',[k for k in todo if k[0]==8]),('transfer',[k for k in todo if k in hold]),('repeat',grid4)]:
            if historical and grp in ('repeat','transfer'):continue
            tv=np.mean([vectors[i,a,m]for i,a in sub],axis=0)
            rv=np.mean([vectors[i,a,r]for i,a in sub],axis=0)
            x=np.concatenate([slots[i,a,m]for i,a in sub],axis=1)
            y=np.concatenate([slots[i,a,r]for i,a in sub],axis=1)
            z=x-y
            rec=dict(group=grp,test=m,control=r,cells=len(sub),paired=z.shape[1],hp_test=tv[0,0],hp_ref=rv[0,0],
                flat_mean=float(np.mean(z[0])),wins_test=sum(x[1]),wins_ref=sum(y[1]),net=sum(z[1]),saved=sum(z[1]>0),lost=sum(z[1]<0),
                better=sum(z[0]>0),worse=sum(z[0]<0),ties=sum(z[0]==0),best=max(z[0]),worst=min(z[0]))
            for k,v in zip(('delta','winrate','paid_delta'),tv-rv):
                rec[k],rec[k+'_lo'],rec[k+'_hi']=percent(v)
            c=sorted((vectors[i,a,m][0,0]-vectors[i,a,r][0,0],i,a)for i,a in sub)
            rec['drop_cell']=mean(float(v[0])for v in c[:-1])
            rec['weak_cell']=f'{c[0][1]}.{c[0][2]}'
            rec['strong_cell']=f'{c[-1][1]}.{c[-1][2]}'
            # Delete the original master jointly across all decks on that enemy.
            remove=[]
            for i in sorted(set(i for i,a in sub)):
                v=np.sum([slots[i,a,m][0]-slots[i,a,r][0]for h,a in sub if h==i],axis=0)
                remove.append((mean(map(float,v))-max(v))/(len(v)-1)/len(sub))
            rec['drop_master']=rec['delta']+min(remove)
            summary.append(rec)
            if grp=='all'or (m=='D21'and r=='T'):
                print(grp,m,r,rec['paired'],*(round(float(rec[t]),6)for t in ['delta','delta_lo','delta_hi','drop_cell','drop_master','net','saved','lost','worst']))
            if grp=='all':
                flat=[t for k in sub for t in info[k]]
                for key,who in [(int(np.argmax(z[0])),'best'),(int(np.argmin(z[0])),'worst')]:
                    extremes.append(dict(arm=m,other=r,extreme=who,**flat[key]))
    save(D/f'{stem}-COMPARE.csv',cell_deltas)
    save(D/f'{stem}-TOTAL.csv',summary)
    save(D/f'{stem}-CASES.csv',extremes)
if __name__=='__main__':combine('new'not in sys.argv,int(sys.argv[2])if len(sys.argv)>2 else nb)
