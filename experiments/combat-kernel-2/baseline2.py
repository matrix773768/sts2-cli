from host2 import *
def control(tag,label):
    p=prepare(tag,label,pilot=fh(K/'pilot.gz'),anchor=fh(OLD/'qualify/pass.json'))
    boot(p);pool,_=panel();out={};times=[]
    # Dedicated cross-build qualification only. Do not use these donors for development.
    for i,r in enumerate(read(OLD/'pilot.gz')[:8]):
        b=loadfight(r,pool[r['world_key']])
        for arm in ('P','RC'):
            name=f"{i}-{'P'if arm=='P'else'N'}.gz"
            ref=read(OLD/'qualify'/name)
            a=cut(b,bb.config(arm))
            assert pair_eq(ref,a),name
            if label!='legacy':assert strict(read(K/'legacy'/name),a)
            out[name]=emit(p/name,a)
            if arm=='RC':times.append(bb.note(a)['proposal'])
    print('compatibility',len(out),times,flush=True)
    if label=='legacy':
        data=[]
        for i,r in enumerate(read(K/'pilot.gz')):
            ensure(8e9);b=loadfight(r,pool[r['world_key']])
            f=p/'full'/f'{i}.gz'
            if not f.exists():emit(f,battle(b,dict(bb.config('P',True),nframes=True)))
            z=read(f);assert z['verified']and z['verification']=='FULL'
            w=z['world'];logs=w['search_log']
            late=logs[len(logs)//2]['step']if len(logs)>1 else 0
            for n in sorted({0,late}):
                line=w['tape'][:n];a=p/'cuts'/f'{i}-{n}.gz'
                if not a.exists():emit(a,cut(b,dict(bb.config('RC'),tx_force=line)))
                row=read(a);obs=head(row)['submission']['public'];assert obs==w['night'][n]
                data.append(dict(i=i,n=n,line=line,p=fh(f),rc=fh(a),visible=sig(obs),r=r))
        out['manifest']=emit(K/'cuts.gz',data)
        print('frozen cuts',len(data),flush=True)
    emit(p/'pass.json',out)
if __name__=='__main__':control(*sys.argv[1:])
