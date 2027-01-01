"""Short games and repeated conditions. Group only identical C with independent keys."""
from generate import *
def short(group,part,parts):
    src=[(r,entry(r))for r in records(group) if r['cell']not in CELLS and not (OLDW/f"collect/{r['id']}.gz").exists()][part::parts]
    with closing(Probe())as pr,closing(n.start())as e:
        for i,(r,b)in enumerate(src):
            dest=W/'native/S'/group/(r['id']+'.gz')
            if dest.exists():continue
            x=e.run(b,j.cfg('Plan'));w=x['world'];y=pr(b,w['tape'])
            assert y['end']==w['settled'][0]['hp']
            row=dict(a=0,u=0,tape=w['tape'],s=x['wall'],**y)
            store(dest,dict(id=r['id'],donor=r['donor'],root=r['id'],rows=[row]))
            if i%20==0:print(i,group,flush=True)
def repeat(group,numb):
    seq=[]
    for r in records(group):
        if r['cell'] not in CELLS:continue
        if group=='fixed':
            x=read(OLDW/f"collect/{r['id']}.gz")
            tape=x['tape']
            # EndTurn binding is checked in the label process.
            with closing(Probe()) as p:tr=p(entry(r),tape,solve=False)['trail']
        else:
            a=read(W/'native/N'/group/(r['id']+'.gz'))['rows'][0]
            tape=a['tape'];tr=a['trail']
        candidates=[k for k,m in enumerate(tr)if m[0]=='EndTurn']
        if not candidates:continue
        for f,t in enumerate(candidates):
            seq.append((r,tape[:t],[[tape[t]]],r['id']+'_'+str(t)))
        if group=='train' and len(seq)>numb*2:break
    return sorted(seq,key=lambda v:sig(v[3]))[:numb]
if __name__=='__main__':
    mode,g,a,b=sys.argv[1:]
    if mode=='S':short(g,int(a),int(b))
    else:
        seq=read(H/('rep_'+g+'.gz'))
        produce('V'+g,seq,8,{'train':2,'fixed':3}[g],int(a),int(b))
