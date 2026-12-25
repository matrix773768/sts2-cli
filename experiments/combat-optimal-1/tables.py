from bounds import *
import numpy as np
import statistics as st
from collections import defaultdict
OUT=K/'results'
def fmt(x):return round(float(x),8)
def show(seq):return ' '.join(seq)
def describe(vals):
    a=np.asarray(vals,dtype=float)
    return [fmt(x)for x in np.quantile(a,[.025,.975])]
def boot(a,groups):
    rng=np.random.default_rng(251225)
    rep=np.zeros((5000,a.shape[1]))
    for g in sorted(set(groups)):
        body=a[np.array(groups)==g]
        rep+=body[rng.integers(len(body),size=(5000,len(body)))].sum(axis=1)
    return rep/len(a)
def panels():
    index={s:(k,h)for s,k,h,_ in read(K/'design/paired.json')}
    obs=defaultdict(dict);cells=defaultdict(list)
    folder=OUT/'pairs';diag=read(folder/'diagnosis.gz')
    for r,d in zip(read(folder/'run.gz'),diag,strict=True):
        a=r['arm'];s=r['seed'];k,h=index[s]
        assert d['seed']==s and d['arm']==a and r['status']=='BattleVictory'
        assert d['l']==d['u']
        obs[s][a]=dict(r,d=d,reg=float(F(d['l'])),cell=k,hand=h)
    for s in index:
        p,w=obs[s]['P'],obs[s]['W'];cells[p['cell'],p['hand']].append((p['loss'],w['loss']))
    return obs,cells
def tables(cells,Dmax):
    openings=[];depth=[];rr=[];vs=[]
    for i in range(8):
        if i<7:
            file=OUT/f'proof/{i}.gz';proof=read(file);cid=hashfile(file)
            for row in proof['rows']:
                s=row['stats']
                depth.append(dict(root=row['id'],t=row['t'],L=row['l'],U=row['u'],mass_lower_policy=row['m'],cache_scope='encounter_cumulative_depth',states=s[7],moves=s[0],deals=s[2],edges=s[6],hits=s[1],prune=s[5],core_ns=s[-1],peak=row['peak']))
        sums=[F(0),F(0)];weight=F(0)
        for g,p in roots(i):
            k=ident(g);weight+=p
            if i<7:
                t=proof['t'];first=proof['first'][k]
            else:
                first='NA';t=Dmax;bundle=[]
                for td in range(4,Dmax+1):
                    f=OUT/f'slim/{td}'/('-'.join(map(str,reduced(g)))+'.gz')
                    obj=read(f);s=obj['row'];assert s[2]==0;bundle.append(obj)
                    depth.append(dict(root=k,t=td,L=str(F(s[0],RND)),U=str(F(s[1],RND)),mass_lower_policy='NA',cache_scope='canonical_shard_cumulative',states=s[-1],moves=s[8],deals=s[5],edges=s[6],hits=s[4],prune=s[11],core_ns=s[3],peak='NA'))
                cid=hashfile(f)
            low=high=gapmass=F(0)
            for h,b,w in draws(BASE)[0]:
                strh=hands(h);key=k+'/'+strh;pr=F(w,462)
                if i<7:
                    v=proof['opening'][key];lo=hi=F(v['value'])
                    selected=show(v['pick']);paid=v['cost'];future=lo-paid
                    ties=' | '.join(show(a)for a,_,_,u in v['options']if u==v['value'])
                    untied=sum(l==v['value']and u!=l for a,_,l,u in v['options'])
                else:
                    lo=F(max(o['h'][strh][0]for o in bundle),RND)
                    hi=F(min(o['h'][strh][1]for o in bundle),RND)
                    selected=ties=paid=future=untied='NA'
                assert lo<=hi
                low+=pr*lo;high+=pr*hi;gapmass+=pr*(lo!=hi)
                sam=cells[k,strh]
                openings.append(dict(root=k,hand=strh,p=pr,L=lo,U=hi,first=selected,immediate=paid,future=future,proven=ties,tie_unknown=untied,n_pairs=len(sam),P=fmt(st.mean(y[0]for y in sam))if sam else 'NA',W=fmt(st.mean(y[1]for y in sam))if sam else 'NA'))
            if i<7:assert [str(low),str(high),'0']==proof['summary'][k]
            sums[0]+=p*low;sums[1]+=p*high
            rr.append(dict(enc=IDS[i],root=k,weight=p,status='EXACT'if i<7 else 'BOUNDED',L=low,U=high,lo=fmt(low),hi=fmt(high),t=t,first=first,unresolved_hand_mass=gapmass,proof=cid,rules='native_entry_stratified',execution='witness_full_math+native_sample'if i<7 else 'native_random+analytic_tail'))
        vs.append(sums);assert weight==1
    return dict(ROOTS=rr,DEPTH=depth,OPENING=openings),vs
def gaps(o,values):
    out=[];diagnostics=[];replicates=[];sample=[]
    for i in range(8):
        v=[a for s,a in o.items()if s%8==i]
        data=np.array([[r['P']['loss'],r['W']['loss'],r['P']['reg'],r['W']['reg']]for r in v])
        rep=boot(data,[r['P']['cell']if i!=7 else '*'for r in v])
        replicates.append(rep);sample.append(data.mean(axis=0))
        for a in ['P','W']:
            ls=[b for r in v for b in r[a]['d']['log']]
            bad=[b for b in ls if b['tag']=='miss']
            def cat(name):return [b for b in bad if b['pool']==name]
            def mass(name):return fmt(sum(F(b['lo'])for b in cat(name))/len(v))if i<7 else 'NA'
            diagnostics.append(dict(enc=IDS[i],arm=a,turns=len(ls),optimal=sum(b['tag']=='optimal'for b in ls),suboptimal=len(bad),with_opt=len(cat('optimal')),pool_miss=len(cat('miss')),no_pool=len(cat('none')),commit_mismatch=sum(b['commit']==False for b in ls),loss_with_opt=mass('optimal'),loss_pool_miss=mass('miss'),loss_no_pool=mass('none'),same_score=sum(bool(b['selected']and b['scoreOptMax']is not None and b['selected'][2]==b['scoreOptMax'])for b in cat('optimal')),same_tape=sum(y['P']['tape']==y['W']['tape']for y in v),same_loss=sum(y['P']['loss']==y['W']['loss']for y in v)))
    for i in range(10):
        n=(7 if i==8 else 8)if i>=8 else 1
        rg=list(range(n))if i>=8 else[i]
        enc=IDS[i]if i<8 else f'macro{n}'
        lo,hi=[sum(values[k][j]for k in rg)/n for j in range(2)]
        rep=np.mean([replicates[k]for k in rg],axis=0);y=np.mean([sample[k]for k in rg],axis=0)
        cnt=sum(s%8 in rg for s in o)
        for j,a in enumerate(['P','W']):
            base=y[j];left,right=describe(rep[:,j])
            err=describe(rep[:,1]-rep[:,0])
            ok=i not in (7,9)
            reg=describe(rep[:,j+2]);diff=describe(rep[:,j]-rep[:,j+2]-float(lo))
            out.append(dict(enc=enc,arm=a,pairs=cnt,L=str(lo),U=str(hi),lower=fmt(lo),upper=fmt(hi),mean=fmt(base),CI_lo=left,CI_hi=right,gap_low=fmt(base-hi),gap_high=fmt(base-lo),ratio_low=fmt(float(lo)/base)if base else 'NA',ratio_high=fmt(float(hi)/base)if base else 'NA',adv=fmt(y[j+2])if ok else 'NA',advL=reg[0]if ok else 'NA',advH=reg[1]if ok else 'NA',residual_L=diff[0]if ok else 'NA',residual_H=diff[1]if ok else 'NA',WminusP=fmt(y[1]-y[0]),diffL=err[0],diffH=err[1]))
    return dict(GAP=out,CHOICES=diagnostics)
def speed():
    rows=[];f=OUT/'bench';items=read(f/'online.gz')
    def stat(test,a,z,wall='wall',cpu='cpu'):
        def calc(k):
            x=[v[k]/v.get('n',1)/1e6 for v in z]
            return [fmt(y)for y in (sum(x),st.median(x),np.quantile(x,.95))]
        tw,mw,pw=calc(wall);tc,mc,pc=calc(cpu)
        rows.append(dict(test=test,arm=a,batches=len(z),n_each=z[0].get('n',1),wall_total_ms=tw,wall_p50=mw,wall_p95=pw,cpu_total_ms=tc,cpu_p50=mc,cpu_p95=pc,worker_peak=max(v.get('peak',0)for v in z),host_peak=max(v.get('hostPeak',0)for v in z)))
    for a in ['native','primitive']:
        for n in [1,4]:
            stat('micro'+str(n),a,[v for v in read(f/'micro.json')if v['arm']==a and v['num']==n and v['rep']],'inner')
    for a in ['ref','plan','off','dp']:stat('Fuzzy58_t8',a,[v for v in read(f/'root.json')if v['arm']==a and v['rep']])
    for i in range(8):
        k='all'if i==7 else IDS[i]
        for a in ['P','W','math']:
            z=[v for v in items if v['arm']==a and (i==7 or v['seed']%8==i)]
            stat('online_'+k,a,z)
            if a=='math':
                stat('audit_included_'+k,a,[v['broad']for v in z])
                stat('observed_first_'+k,a,[v['parts'][0]for v in z])
                stat('later_'+k,a,[b for v in z for b in v['parts'][1:]])
    for i in range(7):
        d=read(OUT/f'proof/{i}.gz')
        for a,part in [('predeal',[v for v in d['rows']if v['t']==d['t']]),('unpruned',[d['off']]),('graph',[d['build']]),('reader',[read(OUT/f'reader/{i}.json')])]:
            stat(a,IDS[i],part)
    return rows
def evaluate(t=8):
    o,c=panels();tabs,vs=tables(c,t);tabs.update(gaps(o,vs));tabs['PERF']=speed()
    return tabs
if __name__=='__main__':
    tabs=evaluate(int(sys.argv[1]))
    for k,v in tabs.items():
        if len(sys.argv)>2:table(k,v)
        print(k,len(v))
    for v in tabs['GAP'][::2]:print(v['enc'],v['lower'],v['upper'],v['mean'],v['WminusP'],v['adv'],v['residual_L'],v['residual_H'])
