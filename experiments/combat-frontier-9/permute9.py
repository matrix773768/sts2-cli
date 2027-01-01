"""Fresh hidden environments. Same current choice and invoice, actual new outcomes allowed."""
from arena_f9 import *
from swap_f6 import paired
def main():
    verify('FINAL')
    pilots=panel('pilot')
    todo=[]
    for r,b in pilots:
        w=get(W/'warm2/Both'/(r['id']+'.gz'))['result']['world']
        steps=[v for v in w['search_log']if 'join8'in v['f6'].get('result7',{})]
        assert steps
        for it in (steps[0],next((u for u in steps if u['turn']>=3),steps[-1])):
            todo.append((r['id'],b,w['tape'][:it['step']]))
    book={r['id']:b for r,b in subset('reserve')}
    for i in (21,22,38,73):
        o=get(W/f'paired/{i}.gz')['plan']['o']
        todo.append((o['id'],book[o['id']],o['prefix']))
    h.setup();out=[]
    with ExitStack()as ctx:
        ob=ctx.enter_context(closing(h.port.Paired()))
        e=connect(ctx)
        import arena_f9 as a
        for n,(label,b,pre)in enumerate(todo):
            groups=[];future=[];heads=[]
            for k in range(3):
                if k<2:a.CLIENT.memo.clear()
                j.SERVICE.memo.clear()
                seed=905001450000000+n*100003+k*8731
                w=e.run(b,cfg('Both'),dict(audit_force=pre,resalt_at=len(pre),resalt_key=seed))['world']
                first=w['search_log'][0]
                assert first['step']==len(pre) and w['tape'][:len(pre)]==pre
                tape=w['tape'];f=paired(ob,b,tape,len(pre),seed)
                assert f[-1]['settled']==w['settled'][0]['hp']
                clean=truth7.stable(first)
                info=clean['f6'].get('result7',{}).get('join8',{})
                for v in info.get('columns',[]):
                    for r in v.values():r.pop('hit',None)
                groups.append(h.sig(clean))
                future.append(h.sig([x.get('board')for x in f[len(pre)+1:]]))
                heads.append(h.sig(f[len(pre)]['board']))
                log(W/'hidden'/f'{n}-{k}.gz',dict(seed=seed,tape=tape,first=first,root=f[len(pre)],last=f[-1]))
                guard()
            assert len(set(groups))==len(set(heads))==1
            out.append(dict(n=n,id=label,step=len(pre),key=groups[0],priced=int(bool(info.get('differences'))),
                     compare=int(bool(info)),future=len(set(future))))
            print(n,label,len(pre),out[-1]['priced'],len(set(future)),flush=True)
        assert not e.identity()['denied']
        log(H/'permutation.json',dict(clock=guard(),identity=e.identity()))
    table('HIDDEN',out)
if __name__=='__main__':main()
