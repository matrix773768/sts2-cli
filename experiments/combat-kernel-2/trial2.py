from host2 import *
def check(tag,label,arms,n,start='0',audit='1'):
    offset=int(start);arms=arms.split(',');micro=int(audit)
    p=prepare(tag,label,checks=arms,count=int(n),startID=offset,micro=micro,roots=fh(K/'cuts.gz'))
    boot(p);pool,_=panel();rows=read(K/'cuts.gz')
    log=[];work=Counter();ts=Counter();steps=Counter()
    for j,c in enumerate(rows[offset:offset+int(n)],offset):
        x=c['r'];b=loadfight(x,pool[x['world_key']])
        path=K/'anchors/cuts'/f"{c['i']}-{c['n']}.gz";assert fh(path)==c['rc']
        base0=read(path)
        for name in arms:
            mode=0 if name=='RC'and len(arms)>1 and micro==1 else micro
            cfg=dict(bb.config(name,micro=mode),tx_force=c['line'])
            q=p/'proof'/f'{j}-{name}.gz'
            if not q.exists():emit(q,cut(b,cfg))
            v=read(q);a=head(v)
            if not strict(base0,v):
                emit(p/'divergence.json',dict(j=j,arm=name,ticket=fh(q),expected=fh(path),pair=pair_eq(v,base0)))
                raise AssertionError((j,name))
            if mode:assert a['nplan']['micro']['checks']==a['stats']['steps']
            d=bb.note(v);work[name]+=d['native'];ts[name]+=d['proposal'];steps[name]+=d['cpu']
            log.append([j,name,fh(q)])
        if j%16==0:print(now(),tag,j,work,flush=True)
    print('verified',len(log),work,ts,steps)
    emit(p/'pass.json',dict(references=log,work=work,proposal=ts,cpu=steps))
if __name__=='__main__':check(*sys.argv[1:])
