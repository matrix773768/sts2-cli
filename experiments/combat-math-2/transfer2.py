"""Authorized public openings and previously unassembled controlled combinations."""
from battles import *
from gate1 import inspect_opening
def inventory(part):
    # Recompute guard on every row and refuse missing or ambiguous dependencies.
    guard=guarded(part);oldset=read(M/'samples.json')[part];selected=set(oldset)
    table=[];extra={}
    for x in frames(part):
        r=x['r'];k=r['entry_key'];guard(r)
        old=inspect_opening(x['f']);current=screen(x['f'],True)
        kinds={c['kind']for c in x['f']['deck']}
        # Limit the repaired interaction to a single pending source with no other listener.
        if {'NeowsFury','RageCard'}<=kinds and ('FeelNoPainCard'in kinds or 'OrnamentalFan'in dict(x['f']['board']['relics'])):
            current=old
        meta=dict(entry=k,world_key=r['world_key'],rank=r['rank'],enc=r['enc'],part=part,room=r['room'],
              old=old,new=current,selected=k in selected)
        table.append(meta)
        if k in selected:extra[k]=x
    assert len(extra)==len(oldset)
    return table,extra
def scan():
    rows=[]
    for part in ('build','probe'):
        sub,_=inventory(part);rows.extend(sub)
        print(part,len(sub),Counter((s['old']['admit'],s['new']['admit'])for s in sub))
    assert len(rows)==8192 and len({r['world_key']for r in rows})==2401
    selected={r['entry']:r for r in rows if r['selected']}
    order=[selected[k]for part in ('build','probe')for k in read(M/'samples.json')[part]]
    assert len(order)==len({r['world_key']for r in order})==768
    assert Counter(r['room']for r in order)==dict(Weak=384,Normal=384)
    print('chosen',Counter((r['part'],r['old']['admit'],r['new']['admit'])for r in order))
    save('inventory.gz',rows);save('selected.gz',order)
def selection():
    f=unlock();assert hashfile(Z2/'selected.gz')==f['transfer_sha256']
    return read(Z2/'selected.gz')
def panel_job(part,j,n):
    f=unlock();guard=guarded(part)
    rows=[r for r in selection()if r['part']==part][j::n]
    pts=inputs(part,[r['rank']for r in rows if r['new']['admit']])
    lab=Bound(guard);us=services(f['winner_from_dev']['tags']);out=[]
    try:
        for idx,r in enumerate(rows):
            item=dict(meta=r,runs={});out.append(item)
            if not r['new']['admit']:continue
            x=pts[r['rank']];guard(x['r']);lab.bind(x)
            assert r['entry']==x['r']['entry_key'] and r['world_key']==x['r']['world_key']
            keys=['w','c','plus'];shift=(idx+j)%3
            for k in keys[shift:]+keys[:shift]:
                u=us[k]
                v=play2(lab,u,x['request'],k,f['cpu_calibration_and_depth_schedule'])
                if 'error'in v:print('panel',r['rank'],k,v['error'][-260:],flush=True)
                else:assert v['init']==sha(raw(x['f']['board']))
                item['runs'][k]=v
    finally:
        for u in set(us.values()):u.close()
        lab.close()
    save(f'transfer/{part}-{j}.gz',out)
    report(out)
def ref_job(part,j,n):
    import reference
    guard0=guarded(part)
    # Preserve the frozen physical P setup. Supply only locked rows in our
    # namespace, and replace the host scratch *before* any initializer.
    rows=[r for r in selection()if r['part']==part and r['new']['admit']]
    fn=inspect.getsource(reference.worker)
    fn=fn.replace('c=attach()','c=attach();c.K=c.DL=M').replace("if scope=='main':assert pinned(frozen())","assert scope=='ref'")
    fn=fn.replace('todo=cases(tag,part,scope)[j::n]','todo=locked_rows[j::n]')
    env=dict(vars(reference),M=Z2,put1=save,safe1=safe,locked_rows=rows)
    exec(fn,env);env['worker']('transfer',part,'ref',j,n)
def combo_job(j,n):
    from qa1 import diagnose
    f=unlock();combos=f['cross'];seeds=domain('transfer')
    lab=Probe('g3');other=Probe('g3');us=services(f['winner_from_dev']['tags'])
    rows=[]
    try:
        for ix in range(j,128,n):
            family,y=divmod(ix,32);add=combos[family];s=seeds[ix];i=ORDER[y%4]
            inp=case(s,i,add)
            fr,=lab(**inp);meta=screen(fr,True)
            item=dict(idx=ix,i=i,s=s,group=family,inp=inp,eligibility=meta,runs={});rows.append(item)
            if not meta['admit']:continue
            for key in (['w','c']if y%2 else ['c','w']):
                v=play2(lab,us[key],inp,key,[])
                if 'error'in v:print('new combo',ix,key,v['error'][-350:],flush=True)
                item['runs'][key]=v
            if y<4:
                try:item['fan']=diagnose(lab,other,us['c'],inp,add,True,random.Random(211+ix))
                except Exception:item['conflict']=traceback.format_exc()[-1200:]
    finally:
        for u in set(us.values()):u.close()
        lab.close();other.close()
    save(f'cross/{j}.gz',rows);report(rows)
def driver(cmd,n):
    if cmd=='combo':
        jobs=[('unit',j,n)for j in range(n)]
        paths=[Z2/f'cross/{j}.gz'for j in range(n)]
    else:
        jobs=[(cmd+'job',part,j,n)for part in ('build','probe')for j in range(n)]
        paths=[Z2/('transfer/'+(f'{p}-{j}.gz'if cmd=='panel'else f'{p}-ref-P/{j}.gz'))for _,p,j,_ in jobs]
    t=multi('transfer2.py',jobs)
    manifest({'combo':'cross','panel':'transfer','ref':'reference'}[cmd],paths,elapsed=t)
    print(cmd,t,now(),flush=True)
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='scan':scan()
    elif cmd=='unit':combo_job(*map(int,a))
    elif cmd in ('refjob','paneljob'):(ref_job if cmd=='refjob'else panel_job)(a[0],*map(int,a[1:]))
    else:driver(cmd,int(a[0]))
