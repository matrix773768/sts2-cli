"""Capture a minimal observed prefix. Never retry for credit."""
from real1 import *
def find(part,rank,arm):
    item=inputs(part,[rank])[rank];inp=item['request'];p=Bound(authorized(part)[2]);p.bind(item)
    new=arm=='new'
    m=Auto()if new else math5.Machine('m40b')
    policy=send if new else port.wider
    f=check.history(p(**inp)[0],inp)
    g=(Game if new else math5.Game)(f);s=g.init;g.maxhp=f['board']['max_hp']
    tape=[];saved=[];record=dict(part=part,rank=rank,arm=arm,entry=item['r']['entry_key'],tape=tape,history=saved)
    try:
        for j in range(180):
            d=dict(before=f,state=list(map(str,s)));saved.append(d)
            acts=check.compare(g,s,m,f)
            a,quote=policy(g,s,m,sorted(acts),len(tape))
            d.update(action=a,label=g.label(a),menu=acts)
            idx=acts[a];nf,=p(actions=[idx]);tape.append(idx);d['after']=nf
            y,paid,w,den=check.audit_edge(g,s,a,m,f['board']['hp'],nf)
            f,s=nf,y
            if s is None:break
    except Exception:
        record['exception']=traceback.format_exc()[:1200]
        if 'after'in d:
            cost,draw,turn,den,branches=m.step(g,s,a)
            d.update(predicted=[cost,draw,turn,den,[[w,list(map(str,z))]for w,z in branches]])
            if 'board'in nf:
                try:check.project(g,branches[0][1],nf['board'])
                except Exception:record['first_check']=traceback.format_exc()[-600:]
        print(rank,len(tape),d.get('label'),record.get('first_check','')[-370:],flush=True)
        if 'predicted'in d and 'board'in nf:
            b=nf['board'];z=branches[0][1][3:]
            print('native',b['energy'],b['block'],b['powers'],str(b['choice'])[:60],'math',z[18],z[19],z[35],z[24],flush=True)
    finally:p.close();m.close()
    assert 'exception'in record
    put1(f'qa/conflict-{part}-{rank}-{arm}.gz',record)
if __name__=='__main__':find(*sys.argv[1:])
