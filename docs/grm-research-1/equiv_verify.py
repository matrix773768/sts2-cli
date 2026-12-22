"""Blind to the demonstration transformer. Re-evaluate all edited tapes and all dev submissions."""
from lab import *
from common import visible,pool_rows,check
from audit_exam import replay
Q=D/'equiv'
def verify():
    check()
    cfg=js('equiv-lock.json');proof=js('equiv-account.json')
    assert all(fh(k)==v for k,v in cfg['files'].items())
    assert proof['identity']==fh('equiv-lock.json')and proof['summary']==fh('tables/equiv-summary.csv')
    recs=readtab('equiv-summary');dev=pool_rows(visible('development'));train=visible('training')
    mask=[k.startswith(('early|','late|'))for k,j,q,w,y in dev]
    tests=commands=0;summary=[]
    for key,note in proof['parts'].items():
        seed,percent=key.split('-')
        f=Q/key/'teacher.gz'
        assert note['examples']==fh(f)
        demo=unpack(f);changed=0
        for edited,(stage,q,w,y,original)in zip(demo,train,strict=True):
            assert len(edited)==len(original)
            assert replay(edited,w)[:2]==(y,0)
            assert edited.count(1)==original.count(1)
            changed+=int(edited!=original);commands+=1
        paired={}
        for condition,digest in note['groups'].items():
            cap,method=condition.split('-')
            run=Q/key/(condition+'.gz')
            assert fh(run)==digest
            z=unpack(run)
            row=next(r for r in recs if [r[x] for x in ['seed','percent','per_class','method']]==[seed,percent,cap,method])
            if cap=='0':assert changed==int(row['changed'])
            ok=[];bad=[];sig={}
            for (name,i,q,w,y),code,record in zip(dev,z['codes'],z['scores'],strict=True):
                result=replay(code,w)
                assert list(result)==record
                j=tuple(q),w[3]if code[0]==1 else None
                assert sig.setdefault(j,code)==code
                ok.append(result[:2]==(y,0));bad.append(result[1]!=0);tests+=1
            assert not any(u is not None and (p,None)in sig for p,u in sig)
            paired[condition]=np.asarray(ok,int)[mask]
            assert sum(ok)==int(row['all_ok'])and paired[condition].sum()==int(row['ok'])
            assert np.array(bad)[mask].sum()==int(row['invalid'])
        for cap in ['32','0']:
            for other in ['tree','leaves']:
                v=paired[cap+'-roles']-paired[cap+'-'+other]
                summary.append(dict(seed=seed,percent=percent,per_class=cap,other=other,total=len(v),gain=(v>0).sum(),loss=(v<0).sum(),effect=v.mean()))
        safety()
    assert len(recs)==90
    print(put('equiv-verified.json',dict(account=fh('equiv-account.json'),presentations=commands,predictions=tests,contrasts=table('equiv-contrasts',summary))))
if __name__=='__main__':
    with job('equiv-verify'):verify()
