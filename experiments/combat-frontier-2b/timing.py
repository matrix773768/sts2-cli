"""Near versus distant attack identity, old temporal executable on the new configurations."""
from bench import *
import sea,clock2
ROOT=W/'timing'
modes=clock2.choices
def register():
    p=A/'temporal.exe'
    assert digest(p)==read(OLD/'LOCK-CLOCK2.json')['sha256']['combat-frontier-2/temporal.exe']
    stamp('LOCK-WINDOW',dict(methods=modes,cells=sea.extra,scope='D21 vs K21, supplementary attribution ONLY. Reproduce D21 on every initial pair.'),
          [DOC/'TIMING.md',OLD/'LOCK-CLOCK2.json',OLD/'CLOCK2.md',A/'seapunk/flow.csv',P/'clock2.py',p])
def tables(lane=0,total=1):
    safe();ROOT.mkdir(exist_ok=True)
    cfg=read(DOC/'LOCK-WINDOW.json')
    assert cfg['plan']['methods']==modes
    assert digest(A/'temporal.exe')==cfg['hashes']['combat-frontier-2/temporal.exe']
    hp=validate()['hp']
    full=types.FunctionType(sea.fullhp.__code__,dict(vars(sea),Z=ROOT,execute=EXEC,hp=lambda:hp))
    source=rows(A/'seapunk/flow.csv')
    prev={(int(x['a']),x['hp']):x for x in source if x['engine']=='duo2'and x['method']=='D21'}
    all_rows=[]
    for j,a in enumerate(sea.extra):
        if j%total!=lane:continue
        for k in (0,4,8):
            if now()>=HAND:return
            z=full(a,'temporal',modes,k)
            assert all(float(x['tail'])==0 for x in z)
            for x in z:
                if x['method']=='D21':
                    y=prev[a,x['hp']]
                    for col in ('J','states','bid','initial','turns','segments'):assert x[col]==y[col],(a,x['hp'],col,x[col],y[col])
            all_rows.extend(z)
    if total!=1 or not all_rows:return
    assert len(all_rows)==21*12*6
    save(DOC/'WINDOW-ROOT.csv',all_rows)
    src={(int(x['a']),x['hp'],x['method']):float(x['J'])for x in all_rows}
    src.update({(int(x['a']),x['hp'],x['method']):float(x['J'])for x in source if x['engine']=='duo2'and x['method']=='M21'})
    detail=[]
    for a in sea.extra:
        value=lambda m:mean(src[a,h,m+'21'] for h in hp)
        delta={m:value(m)-value('D')for m in 'KLSIJM'}
        delta['near_far']=delta['S']-delta['K']-delta['L']
        delta['two_one']=delta['M']-delta['I']-delta['J']
        detail.append(dict(a=a,**delta))
    save(DOC/'WINDOW-CELLS.csv',detail)
    import account
    spec=account.groups()
    out=[]
    for group in ('new21','withR','noR','withP','noP','withF','noF'):
        for k in delta:
            vals=sorted((u[k],u['a'])for u in detail if u['a']in spec[group])
            xs=[x for x,a in vals]
            out.append(dict(group=group,field=k,cells=len(vals),avg=mean(xs),drop=mean(xs[:-1]),positive=sum(x>1.e-9 for x in xs),
                negative=sum(x< -1.e-9 for x in xs),plus=mean(max(x,0.)for x in xs),minus=mean(max(-x,0.)for x in xs),
                lowest=xs[0],low_a=vals[0][1],highest=xs[-1],high_a=vals[-1][1]))
    save(DOC/'WINDOW-SUMMARY.csv',out)
    for r in out[:8]:print(r['field'],r['positive'],round(r['avg'],5),round(r['drop'],5))
if __name__=='__main__':
    if 'register'in sys.argv:register()
    else:tables(*map(int,sys.argv[1:]))
