"""Diagnose direct ranking and, separately, the very same promise after conservative checks."""
from transport import *
from centre import locations,load_q
from record_count import unroll
from duolive import op
from statistics import mean
def analyze(a):
    rec={}
    for n in [12,360]:
        for j,words,tab in unroll(TD/f'{a}-{n}.gz'):
            assert j not in rec
            rec[j]=(words,tab)
    states,idx=cases(a);cache=locations(a,'D21')
    assert len(idx)==len(rec)and digest(cache)==read(cache.with_suffix('.ok'))['sha']
    ctrl=np.load(cache,mmap_mode='r')
    start=0;metrics=[];events=[];special={};errors=[]
    names=['T','best','D21','full']+COLS[:11]
    allm=[x+'_'+y for y in ['nom','plain48','centred48','exact']for x in names]
    book=collections.defaultdict(lambda:np.zeros((len(allm),9)))
    for j,seed,(_,_,part,_)in load_q(a):
        z,s,depth,V,opt,menu=states[j];ref,valid,pr,visits=idx[j]
        words,data=rec.pop(j)
        assert valid==[v[0]for v in part]and words==[ref]+[v for v in valid if v!=ref]
        ix=[valid.index(v)for v in words]
        tab=np.array(data);end=start+len(ix)
        pred=np.array([u[2]for u in part])[ix];exact=np.array([u[3]for u in part])[ix]
        true=np.array([float(menu[v][1]-V)for v in words])
        raw=np.array([u[4]for u in part],dtype=float)[ix,18:]
        cv=raw-ctrl[start:end,18:,2][ix];start=end
        def pick(x):return int(np.argmax(x<x.min()+1.e-8))
        choose=np.array([0,pick(true),pick(pred),pick(exact)]+[pick(q)for q in tab[:,:11].T])
        assert len(choose)==len(names)
        def guard(v):
            d=v[:1]-v[choose]
            ok=d.mean(axis=1)>.45+.48*d.std(axis=1,ddof=1)/48**.5
            return np.where(ok,choose,0)
        picks=np.concatenate([choose,guard(raw),guard(cv),np.where(exact[choose]<exact[0]-1e-8,choose,0)])
        r=true[picks];change=true[0]-r
        items=np.stack([r,change,np.maximum(change,0),np.maximum(-change,0),
            picks!=0,(r<true[0]-1.e-8),(r>true[0]+1.e-8),r*(z<2),r*all(s[0][1:3])],axis=1)
        for master,_ in visits:book[master]+=items
        if len(words)>1:
            deltas=tab[1:,:11]-tab[0,:11]
            truth0=(true[1:]-true[0])[:,None]
            noise=deltas-truth0
            alt=deltas[:,2]-deltas[:,10]
            errors.append([len(visits),int(all(s[0][1:3])),len(words)-1,tab[1:,11].sum(),tab[1:,12].sum(),
                          *(abs(noise)).sum(axis=0),*np.square(noise).sum(axis=0),abs(alt).sum(),float(choose[6]!=choose[-1])])
        for tag in ('split','static','pool','shared'):
            k=choose[names.index(tag)]
            d=true[k]-true[choose[2]]
            for sign,label in [(1,'loss'),(-1,'fix')]:
                if sign*d>special.get((label,tag),{}).get('magnitude',1.e-8):
                    u=choose[2];q=names.index(tag)-4
                    special[label,tag]=dict(a=a,mode=tag,case=label,magnitude=sign*d,j=j,s=visits[0][0],turn=z+1,
                        hand=op.hand(s[1]),bag=op.hand(s[2]),board=s[0],D=op.show(op.word(words[u])),other=op.show(op.word(words[k])),
                        D_price=pred[u],alt_price=pred[k],D_chart=tab[u,q],alt_chart=tab[k,q],D_R=true[u],alt_R=true[k])
    assert not rec and start==len(ctrl)and len(book)==360
    for i,m in enumerate(allm):
        items=np.array([v[i]for v in book.values()]).mean(0)
        metrics.append(dict(a=a,mode=m,**dict(zip('R net correct harm switched better worse early double'.split(),items))))
    error=[]
    for key,where in [('all',None),('double',1),('single',0)]:
        x=np.array([v for v in errors if where==None or v[1]==where])
        u=x[:,0]@x;n=u[2]
        for k,m in enumerate(COLS[:11]):
            error.append(dict(a=a,group=key,m=m,n=n,coverage=u[3]/n,slots=u[4]/n,
                mae=u[5+k]/n,rmse=(u[16+k]/n)**.5,different_survey=u[-1]/x[:,0].sum(),gap_survey=u[-2]/n))
    print(a,round(metrics[6]['R'],4),len(errors),flush=True)
    return metrics,book,list(special.values()),error
def summarize():
    meta=[];details=[];errs=[];all0=[];seeds=validate()['seeds']
    for a in CELLS:
        cells,book,exc,err=analyze(a)
        meta+=cells;details+=exc;errs+=err
        all0.append(np.stack([book[s]for s in seeds]))
    save(DOC/'BRING-DECK.csv',meta);save(DOC/'BRING-EXAMPLES.csv',details);save(DOC/'BRING-ERROR.csv',errs)
    data0=np.array(all0)
    w=np.random.default_rng(246251).multinomial(360,np.ones(360)/360,9999)/360
    out=[]
    for group,mat in [('all',data0),('R',data0[::2]),('P',data0[1::2])]:
        for i,v in enumerate(cells):
            items=mat[:,:,i,:].mean((0,1))
            x=mat[:,:,i,0];delta=x-mat[:,:,2,0]
            lo,hi=np.quantile(w@delta.mean(axis=0),[.025,.975])
            out.append(dict(group=group,mode=v['mode'],**dict(zip('R net correct harm switched better worse early double'.split(),items)),
                minus_D=delta.mean(),low=lo,high=hi,drop=np.sort(delta.mean(axis=1))[:-1].mean(),positive=int((delta.mean(axis=1)>0).sum())))
    save(DOC/'BRING-TOTAL.csv',out)
    print([(u['mode'],round(u['R'],4))for u in out[:15]])
if __name__=='__main__':summarize()
