"""Donor-clustered paired analysis of independently audited slots."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit10 import *
import numpy as np
def aggregate(rows,arm,seed,reps=9999):
    total=len(rows)
    keys=sorted(set((r['group'],r['donor'])for r in rows))
    ix={k:j for j,k in enumerate(keys)}
    a=np.zeros((len(ix),3),float)
    arr=[];capture=0;loss=0
    for r in rows:
        diff=np.array([r['T_'+k]-r[arm+'_'+k]for k in ('won','hp')],float)
        capture+=int(diff[0]>0);loss+=int(diff[0]<0)
        a[ix[r['group'],r['donor']]]+=np.r_[diff,1.]
        arr.append(diff)
    rng=np.random.default_rng(seed)
    n=len(ix);q=[]
    for j in range(0,reps,96):
        b=a[rng.integers(0,n,(min(96,reps-j),n))].sum(axis=1)
        q.append(b[:,:2]/b[:,2:])
    lo,hi=np.quantile(np.vstack(q),[.025,.975],axis=0)
    w,h=np.mean(arr,axis=0)
    common=dict(n=total,clusters=len(ix),full=sum(r['full']for r in rows),
        old=arm,coverage=100*sum(r['full']for r in rows)/total,
        math=sum(r['backend']=='v30'for r in rows),
        wins=sum(r['T_won']for r in rows),base_wins=sum(r[arm+'_won']for r in rows),
        saved=capture,lost=loss,net=capture-loss,win_pp=w*100,win_low=lo[0]*100,win_high=hi[0]*100,
        hp=mean(r['T_hp']for r in rows),base_hp=mean(r[arm+'_hp']for r in rows),gain=h,hp_low=lo[1],hp_high=hi[1],
        plus=sum(d[1]>0 for d in arr),minus=sum(d[1]<0 for d in arr),mae=mean(abs(x[1])for x in arr),
        paid=mean(r['T_paid']for r in rows if r['full']),base_paid=mean(r[arm+'_paid']for r in rows),
        drink=mean(r['T_drink']for r in rows if r['full']),base_drink=mean(r[arm+'_drink']for r in rows),
        ms=mean(r['T_ms']for r in rows if r['full']),base_ms=mean(r[arm+'_ms']for r in rows))
    return {k:round(float(v),6) if type(v)not in (str,int) else v for k,v in common.items()}
def row(it,name,z):
    assert z['group']==name and z['freeze']==LOCK and z['identity']==it['entry_sha256']
    assert all(z[k]==it[k]for k in ['slot','cell','donor'])
    t=z['arms']['T']; ok=t['status']=='FULL'
    r=dict(group=name,slot=z['slot'],cell=z['cell'],donor=z['donor'],enc=z['enc'],entry=z['entry'],full=int(ok),
       backend=t.get('backend','incomplete'),anchor=int(z['arms'].get('G',{}).get('status')=='FULL'),review=digest(OUT/f"audit/{name}/{it['slot']}.gz"))
    for a in 'PTG':
        u=z['arms'].get(a,{})
        if u.get('status')=='FULL':
            r.update({a+'_'+k:v for k,v in dict(hp=u['settled'],won=int(u['won']),paid=u['paid'],drink=u['drink'],discard=u['discard'],
            ms=round(u['whole']/1e6,4),actions=u['actions'],tape_sha=u['tape_sha'],receipt=u['receipt']).items()})
        elif a=='T':
            r.update(T_hp=0,T_won=0,T_paid='',T_drink='',T_discard='',T_ms='',T_actions='',T_tape_sha='',T_receipt=u['receipt'])
        else:
            assert a=='G'
            r.update(G_hp='',G_won='',G_paid='',G_drink='',G_discard='',G_ms='',G_actions='',G_tape_sha='',G_receipt='')
    for k in ('roots','mathroots','mathmenus','matched_menus','grids','challenge','swaps','edges','clipped','trials','lethal','forced','single','proposals','attempts'):
        r[k]=z['counts'].get(k,0)
    return r
def results():
    out=[]
    for name,it in entries('both'):
        s=it['slot']
        z=get(f'audit/{name}/{s}.gz')
        for a,u in z['arms'].items():
            assert panelrow(it,name,a)[1]==u['receipt']
        out.append(row(it,name,z))
    assert len(out)==4352 and sum(x['anchor'] for x in out)==316
    return out
def export(file,content):
    b=csvbytes(content) if isinstance(content,list) else content.encode('utf-8') if type(content)==str else raw(content)
    dest=DOC/file
    assert dest.parent==DOC
    if not dest.exists():write(dest,b)
    assert dest.read_bytes()==b
def run():
    pre();locked()
    rows=results()
    stats=[];detail=[]
    for name in ('legacy','fresh','combined'):
        d=[x for x in rows if x['group']==name or name=='combined']
        for c in ['all']+list(CELLS):
            sub=[r for r in d if c=='all' or r['cell']==c]
            z=aggregate(sub,'P',248163+len(stats))
            stats.append(dict(panel=name,cell=c,**z))
            if c=='all':info(name,z)
        if name=='combined':continue
        for e in sorted(set(x['enc']for x in d)):
            sr=[x for x in d if x['enc']==e]
            detail.append(dict(panel=name,enc=e,n=len(sr),wins=sum(x['T_won']for x in sr),base=sum(x['P_won']for x in sr),
                net=sum(x['T_won']-x['P_won']for x in sr),hp=round(mean(x['T_hp']-x['P_hp']for x in sr),5)))
    g=[r for r in rows if r['anchor']]
    stats.append(dict(panel='anchor',cell='all',**aggregate(g,'G',48189)))
    assert all(r['T_tape_sha']==r['G_tape_sha'] and r['G_hp']==r['T_hp']for r in g)
    for file,data in [('FIGHTS.csv',rows),('PAIRS.csv',stats),('ENCOUNTERS.csv',detail)]:export(file,data)
    export('CHECKS.json',dict(freeze=LOCK,assignment=PLAN,anchors=len(g),matched_menus=sum(x['matched_menus']for x in g),
        complete=sum(r['full'] for r in rows),attempted=len(rows),v30=sum(x['backend']=='v30' for x in rows),
        per_grid={k:sum(r[k]for r in rows)for k in ('roots','grids','challenge','swaps','clipped','trials','edges','mathroots','mathmenus')},
        passed=dict(coverage=all(x['coverage']>99. for x in stats),anchor=stats[-1]['mae']<=.1,
         joint=all(x['win_low']>0 and x['hp_low']>0 for x in stats if x['old']=='P'and x['cell']=='all'))))
if __name__=='__main__':run()
