"""A separately compiled diagnostic observer for unresolved simulated suffixes.
The delivered timed code, original timings and all outcomes remain immutable."""
from timed8 import locked as selection8
from roll8 import *
from build8 import cargo
from cohort8 import verify
from collections import Counter,defaultdict
from cold8 import material
LABEL='explain35'
def instrument(source):
    def patch(old,new,count=1):
        nonlocal source
        assert source.count(old)==count,(old,source.count(old))
        source=source.replace(old,new)
    patch('struct Work {','struct Work {\n    hit64: u64, absent: u64, refine_empty: u64,')
    patch('f = self.tail(v)?;', 'f = self.tail(v).or_else(|| {self.p.w.absent+=1;None})?;',2)
    patch('f = self.improve(v)?;', 'f = self.improve(v).or_else(|| {self.p.w.refine_empty+=1;None})?;')
    edge='        None\n    }\n}\n#[derive(Default)]\nstruct Record'
    patch(edge,'        self.p.w.hit64+=1;\n'+edge)
    assert source.endswith('    Ok(out)\n}\n')
    return source[:-len('    Ok(out)\n}\n')]+'    out.push_str(&format!(" {} {} {}", w.hit64, w.absent, w.refine_empty));\n    Ok(out)\n}\n'
def build():
    preflight()
    c=verify();assert c['arm']=='r'
    meta=read(Z/f"build/{c['tag']}/meta.json")
    assert meta['source']==libs()
    dest=Z/'diagnostic'/LABEL/'driver';orig=H/'driver'
    for rel,prior in meta['driver'].items():
        p=H/rel
        assert hashfile(p)==prior
        b=p.read_bytes()
        if p.name=='Cargo.toml':
            path=os.path.relpath(LIB,dest).replace('\\','/')
            b=b.replace(b'../../../engine/combat-math-engine',path.encode())
        if p.name=='roll.rs':b=instrument(b.decode()).encode()
        save(dest/p.relative_to(orig),b)
    target=dest.parent/'target'
    assert not target.exists()
    cargo(dest,'build',LABEL,target)
    path=target/'release/combat-research.exe'
    binary=save('build/'+LABEL+'/service.exe',path.read_bytes())
    assert binary==hashfile(path)and binary!=meta['binary']
    save('build/'+LABEL+'/meta.json',dict(binary=binary,parent=meta['binary'],seal=hashfile(Z/'freeze.json'),
          observer=hashfile(H/'opencheck8.py'),modified=hashfile(dest/'src/roll.rs')))
    print(binary,timestamp(),flush=True)
class Wrapper:
    def __init__(self,u):self.u=u
    def call(self,g,cmd,s,*args):
        assert cmd=='dispatch'
        vals=self.u.call(g,cmd,s,*args)
        self.failures=list(map(int,vals[-3:]))
        return vals[:-3]
def check():
    bind8()
    data=[];tally=Counter();start=NS()
    with worker8(LABEL)as worker:
        diag=Wrapper(worker)
        for label in ('transfer','balance'):
            tag,a,rows,ordered=selection8(label)
            assert a=='r'
            match=read(Z/f'study/valid-{label}.gz')
            todo={}
            for r in match['items']:
                if not r['done']:continue
                pos=r['j']
                doc=read(Z/f'paired/{label}/{pos}.gz')
                z=doc['results'][a]
                assert doc['key']==r['key']
                which=[i for i,q in enumerate(z['quotes']) if q['open']or q['inner_open']]
                if which:todo[r['rank']]=(pos,z,set(which))
            obs=Counter()
            for r,f in frames():
                if r['rank']not in todo:continue
                pos,z,want=todo.pop(r['rank']);g=Game8(restored(r,f));s=g.init
                assert key(r)==rows[pos]['key']
                # Retrieve the sequence again from G3 only when a later decision is affected.
                seq=None
                if max(want):
                    x=actual([r])[r['entry']]
                    p=Probe('g3')
                    try:
                        seq=p(**x['request'],actions=z['tape'])
                        check_history=seq[0]
                        assert check_history['board']==f['board']
                    finally:p.close()
                at=0
                for i,q in enumerate(z['quotes']):
                    if i in want:
                        trial,_=quote(g,s,diag,a,i)
                        assert material(q)==material(trial)
                        long,no,refine=diag.failures;chosen=q['choices'][q['best']]['failed']
                        assert long+no+refine==q['open']+q['inner_open']
                        obs.update(hit64=long,no_tail=no,no_improved=refine,outer=q['open'],inner=q['inner_open'],chosen=chosen)
                        data.append(dict(set=label,j=pos,rank=r['rank'],decision=i,open=q['open'],inner=q['inner_open'],selected=chosen,
                                      hit64=long,no_tail=no,no_improved=refine,original=sha(raw(material(q)))))
                    if i==max(want):break
                    for act in q['path']:
                        s,c,w,d=edge8(g,s,act,worker,seq[at]['board']['hp'],seq[at+1])
                        assert c==z['bills'][at]and s is not None
                        at+=1
            assert not todo
            assert obs['outer']==match['counts']['open']and obs['inner']==match['counts']['inner_open']
            tally.update(obs)
            print(label,obs,len(data),round((NS()-start)/1e9,2),timestamp(),flush=True)
    save('study/limits35.gz',dict(total=tally,rows=data))
    csv8(D/'LIMITS.csv',data)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:check()
