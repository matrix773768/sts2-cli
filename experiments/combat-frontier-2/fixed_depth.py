"""Renew the independent horizon at every observation, even on vanishingly rare loops."""
from worst import *
def build():
    ready()
    src=(W/'engine.rs').read_text('utf8')
    start=src.index('fn sweep(')
    end=src.index('fn measure(',start)
    block=src[start:end]
    assert block.count('depth - j + 1')==3
    block=block.replace('depth - j + 1','depth')
    src=src[:start]+block+src[end:]
    path=W/'renew.rs';assert not path.exists()
    main=(E/'run.rs').read_text('utf8')
    (W/'renewed.rs').write_text(src,'utf8')
    main=main.replace('/engine.rs','/renewed.rs')
    for k in ('plan.rs','fast.rs'):
        main=main.replace(f'include!("{k}");',f'include!("{(E/k).as_posix()}");')
    path.write_text(main,'utf8')
    from instrument import build as compile_exe
    compile_exe('renew',path)
def price(i,a,n):
    p=namepath(f'renew{n}','eval',i,a)
    raw=execute('renew','eval',i,a,n,12,0,'F21',p)
    rec=read(p.with_suffix('.run'))
    stats=[x for x in csv.reader(raw.splitlines())if x[0]=='VALUE']
    err=max(abs(float(r[5])-float(F(p['lower'])))for p,r in zip(roots(i,a),stats,strict=True))
    print((i,a,n),round(rec['elapsed'],1),round(rec['peak']/1e6),err,flush=True)
def check():
    for i,a in sorted(grid,key=lambda x:(x[0]!=4,-x[1])):
        while ram()<9e9:
            ready()
            time.sleep(18)
        price(i,a,24 if i==4 else 26)
        if i==4:price(i,a,27)
def summarize():
    fields='enemy hp phase force weak shield vuln spent hand bag e block turn p selected opt paid output quote Q V menu mode'.split()
    final=[]
    for i,a in grid:
        for d in ([24,27] if i==4 else [26]):
            p=namepath(f'renew{d}','eval',i,a)
            assert digest(p)==read(p.with_suffix('.run'))['sha']
            t=iter(roots(i,a));start=next(t)
            for typ,*x in csv.reader(p.read_text('utf8').splitlines()):
                if typ in ('WORST','WEIGHT'):
                    record=dict(zip(fields,x,strict=True))
                    gap=float(record['Q'])-float(record['V'])
                    final.append(dict(i=i,a=a,root=start['root'],horizon=d,kind=typ,**record,gap=gap,weighted=gap*float(record['p'])))
                if typ=='VALUE':
                    assert abs(float(x[5])-float(x[4])-float(x[7]))<1e-8 and abs(float(x[4])-float(F(start['lower'])))<1e-8
                    start=next(t,None)
    save(D/'RENEW.csv',final)
    print(max(final,key=lambda x:x['gap']),max(final,key=lambda x:x['weighted']))
if __name__=='__main__':
    if not (W/'renew.exe').exists():build()
    check();summarize()
