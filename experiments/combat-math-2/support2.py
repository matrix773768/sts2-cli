"""Auxiliary reader and post-lock diagnostics, restricted to previous/dev examples."""
from machine2 import *
import trial
from pair import Candidate
names='nodes edges leaves chance_hits chance decision_slots leaf_slots unique branches menus options menu_ns moves move_ns lethal leaf_hits leaf_ns leaf_calls decision_hits batch skipped ordinary direct cuts repeat_t1 repeat_deeper repeat_spent decision_capacity leaf_capacity simple repeat_choice dispatch_ns'.split()
def revisit():
    lab=Probe('g3');trace=Unit('t0');ct=Unit('ct');w=Unit('w');q=Candidate('q1');out=[]
    try:
        for r in read(M/'stress/16.gz'):
            f,=lab(**req(r['s'],r['i'],r['cell']))
            assert r['root']==sha(raw(f))
            row=dict(master=r['s'],enc=r['i'],cell=r['cell'],runs={})
            for name,u in [('t0',trace),('ct',ct)]:
                x=quote(u,f);x['stats']=u.last()
                assert signature(x['answer'])==signature(r['runs']['w8'])
                if name=='t0':assert x['stats'][7]==r['runs']['ws']['proof']
                row['runs'][name]=x
            out.append(row)
        save('qa/old-profile.gz',dict(depth=2,limit=1400000,cap=90000,rows=out,differences=[]))
        s=domain('dev')[0];n=seed(s,0,4);f=lab.start(n)
        compact=q.quote(trial.opening(0,4,f),4,1,2,2000000,True)
        g=Game(f);st=g.init;chain=[];before=f
        for _ in range(8):
            ans=w.solve(g,st,1,mode=3,limit=1400000,cap=90000)
            a=ans['act'];idx=check.compare(g,st,w,before)[a]
            after,=lab(actions=[idx]);target=before['menu'][idx]
            st,paid,wt,d=check.audit_edge(g,st,a,w,before['board']['hp'],after)
            chain.append(dict(action=target,physical=idx,q=ans,paid=paid,weight=wt,den=d))
            before=after
            if target=='E':break
        print('bridge',compact,[x['action']for x in chain],chain[0]['q']['lo'])
        save('qa/leaf-pair.gz',dict(n=n,frame=f,compact=compact,wide=chain))
    finally:
        for u in (q,lab,w,trace,ct):u.close()
def aggregate():
    logs=[];totals=[]
    for p in sorted((Z2/'pilot').glob('*.gz'))+[Z2/'qa/old-profile.gz']:
        d=read(p);assert not d['differences']
        for tag in d['rows'][0]['runs']:
            for cell in range(4):
                group=[]
                for r in d['rows']:
                    if r['cell']!=cell:continue
                    x=r['runs'][tag];a=x['answer']
                    stats=dict(zip(names,x['stats'],strict=True))if 'stats'in x else {}
                    vals={k:stats.get(k,0) for k in names}
                    for k,y in [('nodes','nodes'),('edges','edges'),('leaves','leaves'),('chance_hits','lookups'),('chance','memo')]:
                        if y in a:vals[k]=a[y]
                    v=dict(series=p.stem,arm=tag,cell=CELLS[cell],t=d['depth'],limit=d['limit'],master=r['master'],enc=r['enc'],
                        stop=a.get('stop','ok'),wall=x['wall'],cpu=x['cpu'],peak=x['peak'],inner=a.get('solve_ns',0),
                        width_retry=int(a.get('retry_width',False)),**vals)
                    if v['stop']=='nodes':v['nodes']=d['limit']+1
                    if tag in ('t0','ct'):
                        assert vals['nodes']==vals['unique']+vals['repeat_t1']+vals['repeat_deeper']
                    logs.append(v);group.append(v)
                total={k:group[0][k]for k in ['series','arm','cell','t','limit']}
                total.update(n=len(group),ok=sum(x['stop']=='ok'for x in group),peak=max(x['peak']for x in group))
                for k in ['wall','cpu','inner','width_retry',*names]:total[k]=sum(x[k]for x in group)
                totals.append(total)
    sheet2(D2/'PILOT.csv',totals);sheet2(D2/'DEV-ROOTS.csv',logs)
    for v in totals:
        if v['series']=='old-profile'or v['series'].startswith('deep')and v['cell']==CELLS[-1]:print(*[v[k]for k in ('series','arm','cell','ok','wall','cpu','nodes','unique','repeat_t1','leaf_hits','leaf_calls','skipped')])
    for k in ['a','b1','c','k0','solo']:
        z=[u for u in logs if u['series']=='match1' and u['arm']==k]
        base=[u for u in logs if u['series']=='match1'and u['arm']=='w']
        print(k,'dev slower than w',sum(x['wall']>y['wall']for x,y in zip(z,base)),'max',max((x['wall']/y['wall'],x['master'],x['cell'])for x,y in zip(z,base)))
if __name__=='__main__':
    unlock()
    if not (Z2/'qa/old-profile.gz').exists():revisit()
    aggregate()
