"""Paired, post-hoc one-step comparison on the SAME public decision distribution.
Never send weights or labels to the actor. Upper suffix is fixed to the win oracle.
"""
import matron_eval as m
from matron_eval import *
from matron_report import fields,path
from dataclasses import replace
from statistics import fmean
def define():
    c,v=expand('Press');r,_=expand('Rotate');leaf,_=expand('Leaf')
    return dict(Leaf=leaf,Short=replace(c,fuel=6000),Medium=replace(c,fuel=18000),
        Rotate=r,Press=c,Long=replace(c,fuel=108000,depth=7)),v['initial']
def sample():
    rows=sorted((v for v in get('mat-four/Leaf/loss.gz')if v['turn']==4),key=lambda v:v['k'])
    assert len(rows)==2607 and all(r['k']==j for j,r in enumerate(rows))
    line=fields([get('mat-pass/Leaf/f4.json')],'F')[0]
    assert sum(r['reach']*r['best']for r in rows)==line[7]
    assert sum(r['reach']*r['actual']for r in rows)==line[8]
    # Different pre-shuffle histories can lead to exactly the same public
    # decision. Aggregate incoming mass only after checking all labels.
    dig={}
    for r in rows:
        s=r['s']
        if s not in dig:
            dig[s]=dict(r);continue
        y=dig[s]
        assert all(y[k]==v for k,v in r.items() if k not in ('k','reach','loss'))
        y['reach']+=r['reach'];y['loss']+=r['loss']
        if r['k']==1886:y['k']=1886
    assert len(dig)==1455
    return list(dig.values())
def order(h,cfg,init,s):
    y=quote2(h,init,cfg,0,tuple(map(int,s.split())))
    q=decode(y);r=dist2(y)
    ids=[encoded(v[2].to_bytes(v[3],'little'))for v in y['F']]
    assert q['m']==len(ids)and ids[q['j']]==encoded(pick(dict(d=q)))
    return dict(j=q['j'],quote=q['quote'],ids=ids,prices=[v[-1]for v in y['F']],work=q['extra_fuel'],
        moves=q['edges'],d2=r['reach2'],d3=r['reach3'],d4=r['reach4'],sampled=q['sampled'])
def plan(dst='mat-shared'):
    grid,init=define()
    keep(dst+'/plan.json',dict(cfg={k:asdict(c)for k,c in grid.items()},init=sha(raw(init)),
      code=pin(HOME/'matron_four.py'),host=pin(executable('v50')),original=pin(OUT/'mat-four/Leaf/loss.gz'),
      usage='Post-hoc, T4 at 59_7. All winnable hands after 3 turns of Leaf. Compare across the same distribution, retain all zero-win outcomes at zero. Fixed optimal wins from T5. No deployment timing.'))
def run(dst='mat-shared',workers='1',every='0',arms='Leaf,Short,Medium,Rotate,Press,Long'):
    grid,init=define();pairs=sample()
    n=int(workers);step=int(every)
    if not step:plan(dst)
    def part(i):
        with service('v50')as h:
            for a in arms.split(','):
                sets=list(range(i,(len(pairs)+99)//100,n))
                for k in sets:
                    records=pairs[k*100:k*100+100]
                    if step:records=records[::step]
                    f=OUT/dst/f'{a}/{k}.gz'
                    if not step and f.exists():continue
                    guard();batch=[]
                    for r in records:
                        x=order(h,grid[a],init,r['s'])
                        assert not x['sampled'] and x['ids'][:len(r['ids'])]==r['ids'],(a,k,x['ids'],r['ids'])
                        if a=='Leaf':assert x['j']==r['idx']and x['quote']==r['original'][1]
                        batch.append(x)
                    if not step:save(f,batch)
                print(a,i,'done',flush=True)
    with ThreadPoolExecutor(n)as p:list(p.map(part,range(n)))
def analyse(dst='mat-shared',mode='show'):
    plan(dst);grid,init=define();rows=sample()
    d,w,r=fields(get('ml5/oracle22.gz')['rows'],'FINAL')[0]
    full=sum(x['reach']*x['best']for x in rows);data=[];details=[]
    union=[list(z['ids'])for z in rows]
    for a in grid:
        q=[i for k in range((len(rows)+99)//100)for i in get(f'{dst}/{a}/{k}.gz')]
        for arr,y in zip(union,q,strict=True):
            for key in y['ids']:
                if key not in arr:arr.append(key)
    labels={}
    exe=OUT/'ml8/proof.exe';assert pin(exe)==get('ml8/proof.json')['exe']
    with subprocess.Popen([exe,'22','ask'],stdin=-1,stdout=-1)as p:
        try:
            p.stdin.write(root());p.stdin.flush()
            for buf in p.stdout:
                if buf.startswith(b'PRICE'):break
            for z,ids in zip(rows,union):
                p.stdin.write((' '.join(map(str,[4,z['s'],*ids]))+'\n').encode());p.stdin.flush()
                line=p.stdout.readline().split()
                assert line[0]==b'LABEL'
                denom,bw,br,*vs=map(int,line[1:])
                assert denom==z['den']and bw==z['best']and br==z['r']and vs[:len(z['scores'])]==z['scores']
                labels[z['s']]={j:(x,y)for j,x,y in zip(ids,vs[::2],vs[1::2],strict=True)}
            p.stdin.write(b'quit\n');p.stdin.flush()
            assert p.stdout.readline().startswith(b'V false ') and not p.wait()
        finally:
            if p.poll()is None:p.kill()
    print('union',sum(map(len,union)))
    for a in grid:
        items=[i for k in range((len(rows)+99)//100)for i in get(f'{dst}/{a}/{k}.gz')]
        exact=allbest=missing=total=health=good=bad=up=down=tie=0
        other=0
        for z,q in zip(rows,items,strict=True):
            assert q['ids'][:len(z['ids'])]==z['ids'] and q['quote']==q['prices'][q['j']]==min(q['prices'])
            table2=labels[z['s']]
            best=max(table2[k][0]for k in q['ids']);h=z['reach'];ix=q['j']
            x,y=table2[q['ids'][ix]]
            exact+=x==z['best'];allbest+=best==z['best'];missing+=h*(z['best']-best)
            total+=x*h;health+=y*h
            good+=x>z['actual'];bad+=x<z['actual']
            up+=h*max(x-z['actual'],0);down+=h*max(z['actual']-x,0);tie+=q['j']!=z['idx'] and x==z['actual']
            other+=q['j']!=z['idx']
            if z['k']==1886 or z['loss']>0.001*w:
                details.append(dict(k=z['k'],arm=a,reach=h*z['den']/d,hp=z['s'].split()[123],foe=z['s'].split()[3],
                    entry=q['j'],path=path(q['ids'][ix]),price=q['quote']/1e9,oracle=path(z['optimal']),
                    win=x/z['den'],best=z['best']/z['den'],d2=q['d2'],d3=q['d3']))
        v=dict(arm=a,n=len(items),offers=sum(len(q['ids'])for q in items),taken_extra=sum(q['j']>=len(z['ids'])for q,z in zip(items,rows)),exact=exact,can=allbest,miss_w=missing,w=total,r=health,d=d,
           win=total/d,optimal_share=total/full,expected_paid=60-health/d,expected_score=188-(128*total+health)/d,
           changes=other,better=good,worse=bad,equal_flip=tie,up=up/full,down=down/full,
           **{k:fmean(y[k]for y in items)for k in ['work','moves','d2','d3','d4']})
        data.append(v);print(a,exact,allbest,total/d,total/full,good,bad,up/full,down/full)
    if mode=='table':
        table('MATRON-SHARED.csv',data);table('MATRON-DECISIONS.csv',details)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
