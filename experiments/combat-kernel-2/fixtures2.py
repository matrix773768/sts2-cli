"""External published PLAN-1 and TRACE-1 sentinels only, after selecting code. No DEEP retained labels."""
from host2 import *
def fixtures():
    from compactread import lazy
    import hunter
    pool,rows=panel()
    old=read(T/'fixed/f2/matrix.gz')
    assert fh(T/'fixed/f2/matrix.gz')==read(T/'fixed/f2/verified.json')['results']
    for rank,steps in [(69,[11]),(91,[0,6])]:
        r,=[v for v in rows if int(v['rank'])==rank]
        m=r['world_key']
        rec,=[v for v in old if v['arm']=='W'and v['rank']==rank]
        assert rec['master']==m and rec['entry']==r['entry_key']and rec['origin_run']=='f1'
        file=T/'fixed/f1/receipts'/m[:2]/(m+'.gz');assert fh(file)==rec['file']
        ticket,=[y['ticket']for y in lazy(file)['items']if y['info']['key']==rec['key']]
        tape=ticket['world']['tape'];assert sig(tape)==rec['tape']
        b=loadfight(r,pool[m])
        for step in steps:
            assert any(z['step']==step for z in ticket['world']['search_log'])
            yield f'plan{rank}at{step}',b,tape[:step],None,rec['file']
    row=read(T/'roots/pre7/roster.gz')[0]
    item=read(T/'roots/pre7/items/0000/0.gz')
    assert item['locator']==row['binding']
    m=row['master'];r,=[v for v in rows if v['world_key']==m and int(v['j'])==row['j']]
    b=loadfight(r,pool[m])
    assert r['enc']==row['enc']==item['enc']
    yield 'pre7at0',b,item['force'],item['pub'],row['binding']
    b,line,visible,proof,_=hunter.cp()
    yield 'traceHunter',b,line,visible,proof
def check(tag,label):
    p=prepare(tag,label,code=fh(Path(__file__)),scope='external published exemplars only');boot(p);out=[]
    for name,b,line,visible,proof in fixtures():
        base0=None;summary={}
        for arm in ('RC','V','H'):
            f=p/f'{name}-{arm}.gz'
            if not f.exists():emit(f,cut(b,dict(bb.config(arm,micro=int(arm!='RC')),tx_force=line)))
            a=read(f);v=head(a)
            if base0 is None:base0=a
            assert strict(a,base0)
            if visible is not None:assert v['submission']['public']==visible
            summary[arm]=fh(f)
        cases=[]
        for o in v['options']:
            end=o['end'];states=[(e['hp'],e['intent'])for e in end.get('enemies',[])]
            cases.append([o['actions'],end['hp'],states])
        result=dict(name=name,n=len(cases),proof=proof,steps=v['stats']['steps'],receipt=summary,paths=cases)
        if name=='traceHunter':
            import hunter
            result['six']={l:next((x[1]for x in cases if x[0]==hunter.path(l)),None)for l in hunter.cases()}
            assert all(h==64 for h in result['six'].values())
        out.append(result)
        print(name,len(cases),v['stats']['steps'],set(i[1]for i in cases if not i[2]),sorted(set(str(o[1])for x in cases for o in x[2])),flush=True)
    emit(p/'pass.json',out)
if __name__=='__main__':check(*sys.argv[1:])
