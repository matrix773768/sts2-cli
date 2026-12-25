from host2 import *
def run(tag,label,phase):
    ids=[75,119]if phase=='more'else [0,2,8,24,75,95,119]
    p=prepare(tag,label,phase=phase,ids=ids,code=fh(Path(__file__)))
    boot(p);pool,_=panel();out=[]
    for i in ids:
        c=read(K/'cuts.gz')[i];b=loadfight(c['r'],pool[c['r']['world_key']])
        ref=read(K/'anchors/cuts'/f"{c['i']}-{c['n']}.gz")
        for arm,f,m in ([('RC',0,3)] if phase=='more' else [('H',0,4),('H',24,1)]+([('H',2048,1),('H',4096,1)]if i in (0,8)else [])):
            y=p/'proof'/f'{i}-{arm}-{f}.gz'
            if not y.exists():emit(y,cut(b,dict(bb.config(arm,micro=m,extra=f),tx_force=c['line'])))
            v=read(y);z=head(v);q=z['nplan']
            assert pair_eq(v,ref)
            if f!=24:assert strict(v,ref)
            assert q['micro']['checks']==z['stats']['steps']
            if f>=2048:assert q['hv']['counts'][6]>0
            out.append(dict(i=i,a=arm,k=f,n=q['micro']['checks'],stress=q['micro'].get('stress'),hv=q.get('hv'),proof=fh(y)))
            print(i,arm,f,q['micro'].get('stress'),flush=True)
    emit(p/'pass.json',out)
if __name__=='__main__':run(*sys.argv[1:])
