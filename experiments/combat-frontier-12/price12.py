"""Signed selections, independent settlement, prefix and target audit, two native readers."""
from lab12 import *
import isolate12
import tickets12
from source11 import h,entry,Probe
from swap_f6 import paired
from contextlib import ExitStack
def run(label,part,stride):
    j=('fixed','dense').index(label)
    assert read(W/'choices.json')['files'][j]==digest(W/f'tasks/{label}.json')
    tickets12.run(label,5+j,part,stride)
def check(label,part='0',stride='1'):
    guard()
    h.setup()
    db=read(old.H/'index.json')
    subjects=read(W/f'tasks/{label}.json')
    t=time.monotonic();total=Counter()
    with closing(Probe())as pro,closing(h.port.Paired()) as obs:
        for i,r in enumerate(subjects):
            if i%int(stride)!=int(part):continue
            dst=W/f"proof/{label}/{r['root']}.gz"
            if dst.exists():continue
            a=read(W/f"trials/{label}/{r['root']}.gz")
            assert a['r']==r
            b=entry(db[r['id']]);prefix=r['prefix'];step=len(prefix)
            actions=r['words']
            cols=r['cols'];rows=[]
            keys=set()
            stream={'fixed':5,'dense':6,'opportunity':3,'shift':2}[label]
            for u in a['rows']:
                key=u['key'];at=u['a'];world=u['u']
                assert key==1210000000000000+stream*10**11+i*100003+world
                assert (at,world) not in keys and 0<=world<cols
                keys.add((at,world))
                seq=u['tape'];pre=prefix+actions[at]
                assert seq[:len(pre)]==pre
                f=paired(obs,b,seq,step,key)
                z=pro(b,seq,step,key,solve=False)
                assert z['end']==f[-1]['settled']==u['hp']and (z['end']>0)==u['win']
                assert [x[1]for x in z['trail']]==[j['paid']for j in f[1:]]
                assert [x[0]for x in z['trail']]==[j['detail'][a]for j,a in zip(f,seq)]
                if label=='opportunity':assert sig(f[step]['board'])==r['root']
                paid=[sum(max(0,x-y)for x,y in j['paid'])for j in f[step+1:]]
                rows.append(dict(world=world,key=key,a=at,hp=u['hp'],win=u['win'],steps=len(seq)-step,
                    proof=sig([z['trail'],f[-1]]),payment=sum(paid),front=sum(paid[:len(actions[at])]),
                    board=sig(f[step]['board']),seconds=u['s']))
            assert len(keys)==cols*len(actions)
            assert len({v['board']for v in rows})==1
            save(dst,dict(r=r,rows=rows))
            total.update(tapes=len(rows),roots=1)
            if total['roots']%8==1:print(label,total,time.monotonic()-t,flush=True);guard(False)
    print(total,time.monotonic()-t,flush=True)
def fan(task,label,n='2'):
    guard()
    with ExitStack()as ctx:
        ps=[]
        for i in range(int(n)):
            log=ctx.enter_context((W/'cost'/f'{task}_{label}_{i}_{time.time_ns()}.log').open('xb'))
            ps.append(subprocess.Popen([sys.executable,'-B','-u',__file__,task,label,str(i),n],stdout=log,stderr=-2))
        print([p.pid for p in ps],flush=True)
        codes=[p.wait()for p in ps];assert not any(codes),codes
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
