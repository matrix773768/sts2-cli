"""Measure what was kept, what was compressed and which forced comparisons help."""
from gate import *
from record_count import unroll
def analyze():
    totals=collections.defaultdict(collections.Counter);details={};stats=[];n=len(BATCH)*360
    root={(int(r['a']),r['m']):r for r in rows(DOC/'STAGED-CELLS.csv')}
    for a in BATCH:
        safe()
        q=unroll(GATE/f'visits-{a}.gz')
        for r in q:
            w=len(r['seeds']);v,p,b,f,c=r['score'];u,x,y,z=r['bound']
            mode=r['key'];t=r['z'];repl=v-b
            ans=dict(n=1,count=w,trigger=w*r['trigger'],edit=w*(r['N']!=r['P']),
                orig=w*v,screen=w*p,N=w*b,forced=w*f,coarse=w*c,
                net=w*repl,correct=w*max(repl,0),harm=w*max(-repl,0),
                coherence=w*(v-p),deep=w*(p-b),dh=w*max(0,b-p),df=w*max(0,p-b),
                new=w*(f<b-1e-8),risk=w*(b<f-1e-8),released=w*(b-f),
                rescued=w*max(0,b-f),lost=w*max(0,f-b),
                effort=w*r['raw'],middle=w*r['kept'],to_pair=w*(r['kept']>=2),
                eliminate=w*u,band=w*(x-u),cap=w*(y-x),rank=w*(z-y),choice=w*(b-z))
            subsets=['all','gate-'+mode,'early'if t<=2 else 'mid'if t<=5 else 'late','cell-'+str(a),
                'reveal'if r['draw']else 'other','two'if r['phase']else 'one','after'if r['active']else 'fresh',
                'hasR'if op.deck(a)[7]else 'noR','hasP'if op.deck(a)[6]else 'noP','turn-'+str(t)]
            if r['kept']>=2:subsets+=['gap-large'if r['close']>1.5 else 'gap-mid'if r['close']>.5 else 'gap-small']
            for m in subsets:totals[m].update(ans)
            for flag,loss in [('net',repl),('deep',p-b),('band',x-u),('cap',y-x),('miss',b-f),('risk',f-b),('cost',b),('damage',-repl)]:
                key=(mode,flag)
                if loss>details.get(key,{}).get('size',1.e-8):
                    st=r['st']
                    details[key]=dict(mode=mode,why=flag,a=a,j=r['j'],seed=r['seeds'][0],visits=w,t=t,hp=st[0][1:3],v=st[0][3:],
                       h=op.hand(st[1]),bag=op.hand(st[2]),e=st[3],block=st[4],size=loss,
                       **{k:op.show(op.word(r[k]))for k in ['A','C','P','N','F','ideal']},qA=v,qC=c,qP=p,qN=b,qF=f,
                       lower=u,band=x,four=y,two=z,gap=r['close'],coarse_gap=r['cgap'])
        v=root[a,'A21'];p=root[a,'P32'];b=root[a,'N32'];stat=totals['cell-'+str(a)]
        stats.append(dict(a=a,deck=draw(a),A=float(v['R']),P=float(p['R']),N=float(b['R']),
            phase2=float(v['R'])-float(p['R']),phase3=float(p['R'])-float(b['R']),net=float(v['R'])-float(b['R']),
            gate=stat['trigger']/stat['count'],local=stat['net']/360,extra=stat['released']/360))
    out=[]
    for m,row in totals.items():
        assert abs(row['N']-sum(row[k]for k in ['eliminate','band','cap','rank','choice']))<1e-8
        denom=360 if m.startswith('cell-')else n
        out.append(dict(group=m,unique=row['n'],visits=row['count'],trigger=row['trigger'],changed=row['edit'],
            freq=row['trigger']/row['count'],forced_better=row['new'],forced_worse=row['risk'],
            **{k:v/denom for k,v in row.items()if k not in ['n','count','trigger','edit','new','risk']}))
    save(DOC/'GATE-READ.csv',out);save(DOC/'GATE-DETAIL.csv',list(details.values()));save(DOC/'GATE-CELL.csv',stats)
    print(next(r for r in out if r['group']=='all'))
if __name__=='__main__':analyze()
