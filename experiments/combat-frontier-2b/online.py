"""Frozen follow-up. Keep the two diagnostic cohorts separate."""
from residual import *
from complete import path,sl
from fresh import pack,unpack
import duolive as duo
V='V_4_3_15_3';H='H_0_3_15_3';MC='R_4_3_15_3';BASELINE='D21'
LABELS=[BASELINE,V,H,MC]
BATCH=COHORT+CELLS
def register():
    safe()
    assert (Z/'policy.rs').read_bytes()==text().encode()
    assert set(BATCH)==set(sl.extra)and len(BATCH)==21
    extra=[Z/'policy.rs',Z/'online.exe',DOC/'IDENTITY.csv',DOC/'EXTRA.md',DOC/'CLOSED-LOOP.md',
           DOC/'LOCK-CENTRE-EXTRA.json',DOC/'LOCK-CENTRE-DEV.json',A/'seapunk/flow.csv',A/'seapunk/plan.json',
           DOC/'CENTRE-EXTRA-TOTAL.csv',DOC/'CENTRE-DEV-TOTAL.csv']+list((Z/'pilot').glob('*.run'))
    stamp('LOCK-FOLLOW',dict(primary=V,methods=LABELS,benchmark='D21, H, R4',groups=[COHORT,CELLS],
        streams=8,worlds=360,goal='mathematical R, actual gains evaluated separately',rule='EXTRA.md'),extra)
def verify():
    pl=validate()
    lock=read(DOC/'LOCK-FOLLOW.json')
    assert lock['plan']['groups']==[COHORT,CELLS]and lock['plan']['methods']==LABELS
    for p in (Z/'online.exe',Z/'policy.rs'):
        assert lock['hashes'][p.relative_to(R.parent).as_posix()]==digest(p)
    return pl
def drive(sub,arms,cells,lane=0,total=1):
    public=verify()
    folder=Z/sub;folder.mkdir(exist_ok=True)
    run=types.FunctionType(sea.fullhp.__code__,dict(vars(sea),Z=folder,execute=invoke(),hp=lambda:public['hp']))
    original={(int(u['a']),u['hp']):u for u in rows(A/'seapunk/flow.csv') if u['method']=='D21'and u['engine']=='duo2'}
    for ix,a in enumerate(cells):
        if ix%total!=lane:continue
        for k in (0,4,8):
            if now()>=HAND:return
            while ram()<7.e9:safe(False);time.sleep(50)
            active=run(a,'online',','.join(arms),k)
            assert len(active)==4*len(arms)
            for v in active:
                assert float(v['tail'])==0
                if v['method']=='D21':
                    t=original[a,v['hp']]
                    assert all(v[key]==t[key]for key in ('J','states','segments','turns','initial','bid','first','second','tie')),(v,t)
def compare(sub,arms,cells,save_name):
    folder=Z/sub
    assert all((folder/f'online-{a}-{k}.run').exists()for a in cells for k in (0,4,8))
    public=verify()
    run=types.FunctionType(sea.fullhp.__code__,dict(vars(sea),Z=folder,execute=invoke(),hp=lambda:public['hp']))
    ref=truth();out=[];parts=[]
    orig={(int(v['a']),v['hp']):float(v['J'])for v in rows(A/'seapunk/flow.csv')if v['engine']=='duo2'and v['method']=='D21'}
    exact={(int(v['a']),v['hp']):float(F(v['value']))for v in rows(OLD/'SEA-ROOTS.csv')}
    for a in cells:
        x=[v for k in (0,4,8)for v in run(a,'online',','.join(arms),k)]
        for v in x:
            hp=v['hp'];gap=float(v['J'])-exact[a,hp]
            assert gap>=-1.e-8 and not float(v['tail'])
            v.update(R=gap,gain=orig[a,hp]-float(v['J']))
        parts+=x
        for m in arms:
            y=[v for v in x if v['method']==m]
            assert [v['hp']for v in y]==public['hp']
            row=dict(a=a,deck=draw(a),m=m,V=ref[a],
                     **{field:mean(float(v[field])for v in y)for field in
                        ('J','R','gain','turns','initial','first','second','states','segments','scans','refines','decisions')})
            assert abs(row['J']-row['R']-row['V'])<1.e-8
            out.append(row)
    save(DOC/(save_name+'-ROOT.csv'),parts)
    save(DOC/(save_name+'-CELLS.csv'),out)
    summary=[]
    for group,grid in [('extra',COHORT),('dev',CELLS),('all',BATCH)]:
        if not set(grid)<=set(cells):continue
        for m in arms:
            s=[r for r in out if r['a']in grid and r['m']==m]
            d=sorted((r['gain'],r['a'])for r in s)
            assert len(d)==len(grid)
            summary.append(dict(group=group,m=m,n=len(d),R=mean(r['R']for r in s),max_R=max(r['R']for r in s),
                gain=mean(v for v,_ in d),positive=sum(v>1e-8 for v,_ in d),negative=sum(v< -1e-8 for v,_ in d),
                worst=d[0][0],low=d[0][1],best=d[-1][0],high=d[-1][1],drop=mean(v for v,_ in d[:-1])))
    save(DOC/(save_name+'-SUMMARY.csv'),summary)
    for v in summary:print(v['group'],v['m'],v['R'],v['gain'],v['negative'],v['drop'])
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='lock':register()
    if cmd=='score':drive('allflow',LABELS,BATCH,*map(int,sys.argv[2:]))
    if cmd=='report':compare('allflow',LABELS,BATCH,'REPLAN')
